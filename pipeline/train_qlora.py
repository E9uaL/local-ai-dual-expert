#!/usr/bin/env python3
"""Minimal, rock-solid 4-bit QLoRA SFT trainer tailored for 8GB VRAM / 10GB WSL2 RAM.

Trains strictly on curated ChatML JSONL (dataset_v1.jsonl), logs peak VRAM/RAM/loss/time,
saves the lightweight LoRA adapter, and optionally merges weights into a standalone folder
ready for Ollama import (`ollama create localai-pe-v1 -f Modelfile --quantize q4_K_M`).
"""

from __future__ import annotations

import argparse
import gc
import json
import resource
import time
from pathlib import Path

import torch
from peft import LoraConfig, get_peft_model, prepare_model_for_kbit_training
from torch.utils.data import Dataset
from transformers import (
    AutoModelForCausalLM,
    AutoTokenizer,
    BitsAndBytesConfig,
    DataCollatorForSeq2Seq,
    Trainer,
    TrainingArguments,
)


class ChatSFTDataset(Dataset):
    def __init__(self, jsonl_path: Path, tokenizer, max_len: int = 1024, repeat: int = 1):
        self.samples: list[dict] = []
        rows = [json.loads(line) for line in jsonl_path.read_text(encoding="utf-8").splitlines() if line.strip()]
        for _ in range(max(1, repeat)):
            for row in rows:
                msgs = row["messages"]
                # Render full conversation and prompt-only prefix to mask non-assistant tokens
                full_text = tokenizer.apply_chat_template(msgs, tokenize=False, add_generation_prompt=False)
                prompt_text = tokenizer.apply_chat_template(msgs[:-1], tokenize=False, add_generation_prompt=True)
                full_ids = tokenizer(full_text, add_special_tokens=False, truncation=True, max_length=max_len)["input_ids"]
                prompt_ids = tokenizer(prompt_text, add_special_tokens=False, truncation=True, max_length=max_len)["input_ids"]
                labels = [-100] * min(len(prompt_ids), len(full_ids)) + full_ids[min(len(prompt_ids), len(full_ids)):]
                # Guard: ensure at least some supervised tokens exist
                if all(x == -100 for x in labels):
                    labels = list(full_ids)
                self.samples.append(
                    {
                        "input_ids": full_ids,
                        "attention_mask": [1] * len(full_ids),
                        "labels": labels,
                    }
                )

    def __len__(self) -> int:
        return len(self.samples)

    def __getitem__(self, idx: int) -> dict:
        return self.samples[idx]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base-model", required=True, help="Local HF model directory.")
    parser.add_argument("--dataset", required=True, help="Path to dataset_v1.jsonl.")
    parser.add_argument("--output-dir", required=True, help="Directory for adapter, merged model, and report.")
    parser.add_argument("--epochs", type=int, default=4)
    parser.add_argument("--repeat", type=int, default=3, help="Repeat tiny seed dataset for pipeline verification.")
    parser.add_argument("--max-len", type=int, default=1024)
    parser.add_argument("--lr", type=float, default=2e-4)
    parser.add_argument("--lora-r", type=int, default=16)
    parser.add_argument("--merge", action="store_true", help="Merge LoRA adapter back into BF16 base weights.")
    args = parser.parse_args()

    out_dir = Path(args.output_dir)
    adapter_dir = out_dir / "adapter"
    merged_dir = out_dir / "merged"
    ckpt_dir = out_dir / "ckpts"
    out_dir.mkdir(parents=True, exist_ok=True)

    t0 = time.perf_counter()
    torch.cuda.reset_peak_memory_stats()

    tokenizer = AutoTokenizer.from_pretrained(args.base_model)
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token

    bnb_cfg = BitsAndBytesConfig(
        load_in_4bit=True,
        bnb_4bit_quant_type="nf4",
        bnb_4bit_use_double_quant=True,
        bnb_4bit_compute_dtype=torch.bfloat16,
    )
    model = AutoModelForCausalLM.from_pretrained(
        args.base_model,
        quantization_config=bnb_cfg,
        device_map={"": 0},
        dtype=torch.bfloat16,
    )
    model.config.use_cache = False
    model = prepare_model_for_kbit_training(model, use_gradient_checkpointing=True)

    lora_cfg = LoraConfig(
        r=args.lora_r,
        lora_alpha=args.lora_r * 2,
        lora_dropout=0.05,
        bias="none",
        task_type="CAUSAL_LM",
        target_modules=["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"],
    )
    model = get_peft_model(model, lora_cfg)
    trainable, total = model.get_nb_trainable_parameters()
    print(f"[LORA] trainable={trainable:,} / total={total:,} ({trainable/total*100:.2f}%)", flush=True)

    ds = ChatSFTDataset(Path(args.dataset), tokenizer, max_len=args.max_len, repeat=args.repeat)
    print(f"[DATA] samples={len(ds)} (repeat={args.repeat}, max_len={args.max_len})", flush=True)

    train_args = TrainingArguments(
        output_dir=str(ckpt_dir),
        num_train_epochs=args.epochs,
        per_device_train_batch_size=1,
        gradient_accumulation_steps=4,
        learning_rate=args.lr,
        lr_scheduler_type="cosine",
        warmup_steps=1,
        bf16=True,
        logging_steps=1,
        save_strategy="no",
        optim="paged_adamw_8bit",
        gradient_checkpointing=True,
        report_to="none",
        remove_unused_columns=False,
        seed=42,
    )

    trainer = Trainer(
        model=model,
        args=train_args,
        train_dataset=ds,
        data_collator=DataCollatorForSeq2Seq(tokenizer=tokenizer, padding=True, label_pad_token_id=-100),
    )
    train_res = trainer.train()
    log_history = list(trainer.state.log_history)
    peak_vram_mb = torch.cuda.max_memory_allocated() / (1024**2)
    peak_rss_mb = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0
    train_wall_s = time.perf_counter() - t0

    model.save_pretrained(str(adapter_dir))
    tokenizer.save_pretrained(str(adapter_dir))
    print(
        f"[TRAIN DONE] loss={train_res.training_loss:.4f} peak_vram={peak_vram_mb:.0f}MiB "
        f"peak_rss={peak_rss_mb:.0f}MiB wall={train_wall_s:.1f}s",
        flush=True,
    )

    # Free 4-bit GPU model before optional BF16 CPU merge to stay well inside 10GB RAM!
    del trainer, model
    gc.collect()
    torch.cuda.empty_cache()

    if args.merge:
        from peft import PeftModel

        t_m = time.perf_counter()
        base_cpu = AutoModelForCausalLM.from_pretrained(
            args.base_model,
            dtype=torch.bfloat16,
            device_map="cpu",
            low_cpu_mem_usage=True,
        )
        peft_cpu = PeftModel.from_pretrained(base_cpu, str(adapter_dir))
        merged = peft_cpu.merge_and_unload()
        merged_dir.mkdir(parents=True, exist_ok=True)
        merged.save_pretrained(str(merged_dir), safe_serialization=True)
        tokenizer.save_pretrained(str(merged_dir))
        print(f"[MERGE DONE] saved={merged_dir} wall={time.perf_counter() - t_m:.1f}s", flush=True)
        del merged, peft_cpu, base_cpu
        gc.collect()

    report = {
        "base_model": args.base_model,
        "dataset": args.dataset,
        "n_samples": len(ds),
        "epochs": args.epochs,
        "lora_r": args.lora_r,
        "trainable_params": trainable,
        "total_params": total,
        "final_loss": round(float(train_res.training_loss), 4),
        "peak_vram_mib": round(peak_vram_mb, 1),
        "peak_rss_mib": round(peak_rss_mb, 1),
        "train_wall_s": round(train_wall_s, 1),
        "merged": bool(args.merge),
        "loss_history": [
            {"step": h.get("step"), "loss": round(float(h["loss"]), 4)}
            for h in log_history
            if "loss" in h
        ],
    }
    (out_dir / "train_report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
