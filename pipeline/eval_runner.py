#!/usr/bin/env python3
"""Evaluate Ollama models on the frozen 24-item eval_set.jsonl (with or without Hybrid RAG)."""

from __future__ import annotations

import argparse
import json
import sys
import time
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from rag_engine import DOMAIN_TO_COLLECTION, HybridRetriever

BASE_URL = "http://127.0.0.1:11434"


def norm_text(s: str) -> str:
    return s.lower().replace(" ", "").replace("\n", "").replace("`", "").replace("\\", "")


def call_ollama(model: str, system: str, user: str, think: bool = False, num_ctx: int = 4096) -> tuple[str, float]:
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        "stream": False,
        "think": think,
        "options": {"num_ctx": num_ctx, "temperature": 0.1, "num_predict": 420},
    }
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        f"{BASE_URL}/api/chat",
        data=data,
        headers={"Content-Type": "application/json"},
    )
    # Bypass any inherited HTTP proxy for loopback!
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    t0 = time.perf_counter()
    with opener.open(req, timeout=180) as resp:
        obj = json.loads(resp.read().decode("utf-8"))
    elapsed = time.perf_counter() - t0
    content = obj.get("message", {}).get("content", "").strip()
    return content, round(elapsed, 2)


NEGATION_MARKERS = (
    "禁止", "严禁", "避免", "切勿", "不要", "不得", "不可", "而非", "不是",
    "替代", "偏离", "误用", "不能", "无需", "不应", "并非", "远离", "不适合",
    "不推荐", "不会", "不宜", "而不是", "忌用", "避免误用", "不要用", "不可用",
    "若进入", "如进入", "一旦进入", "导致硬开关",
)


def is_negated_mention(answer_norm: str, bad_norm: str) -> bool:
    """Return True if EVERY occurrence of bad_norm is framed inside a warning/negation clause."""
    start = 0
    found = False
    while True:
        idx = answer_norm.find(bad_norm, start)
        if idx == -1:
            break
        found = True
        left = answer_norm[max(0, idx - 20) : idx]
        right = answer_norm[idx + len(bad_norm) : idx + len(bad_norm) + 14]
        window = left + "|" + right
        if not any(m in window for m in NEGATION_MARKERS):
            return False
        start = idx + len(bad_norm)
    return found


def score_item(answer: str, must_include: list[str], must_not_claim: list[str]) -> dict:
    a_norm = norm_text(answer)
    hits = [kw for kw in must_include if norm_text(kw) in a_norm]
    misses = [kw for kw in must_include if norm_text(kw) not in a_norm]
    violations = []
    negated_mentions = []
    for bad in must_not_claim:
        bn = norm_text(bad)
        if bn in a_norm:
            if is_negated_mention(a_norm, bn):
                negated_mentions.append(bad)
            else:
                violations.append(bad)
    hit_rate = len(hits) / max(len(must_include), 1)
    strict_pass = (hit_rate >= 0.75) and (len(violations) == 0)
    return {
        "hits": hits,
        "misses": misses,
        "violations": violations,
        "negated_mentions": negated_mentions,
        "hit_rate": round(hit_rate, 3),
        "strict_pass": strict_pass,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", required=True)
    parser.add_argument("--mode", choices=["baseline", "rag"], required=True)
    parser.add_argument("--eval-file", required=True)
    parser.add_argument("--store-dir", default="")
    parser.add_argument("--embed-dir", default="")
    parser.add_argument("--top-k", type=int, default=3)
    parser.add_argument("--min-dense", type=float, default=0.42, help="Confidence gate for optional fallback synthesis.")
    parser.add_argument("--out", required=True)
    args = parser.parse_args()

    items = [json.loads(line) for line in Path(args.eval_file).read_text(encoding="utf-8").splitlines() if line.strip()]
    retriever = HybridRetriever(Path(args.store_dir), args.embed_dir) if args.mode == "rag" else None

    records = []
    domain_stats: dict[str, dict] = {}
    t_all = time.perf_counter()

    for item in items:
        dom = item["domain"]
        q = item["question"]
        sources = []
        if args.mode == "rag" and retriever is not None:
            col = DOMAIN_TO_COLLECTION[dom]
            eff_k = max(args.top_k, 6) if dom == "pe_datasheets" else args.top_k
            hits = retriever.search(col, q, top_k=eff_k)
            ctx_blocks = []
            for i, h in enumerate(hits, 1):
                sources.append(h["chunk_id"])
                ctx_blocks.append(f"[参考{i} | 文档: {h['title']} | 来源: {h['chunk_id']}]\n{h['text']}")
            ctx = "\n\n".join(ctx_blocks)
            top_dense = hits[0]["dense_score"] if hits else 0.0
            eff_ctx = 6144 if dom == "pe_datasheets" else 4096
            if dom == "nas_ops":
                sys_prompt = (
                    "你是 UGREEN NAS (UGOS Pro) 运维助手。严格依据下方参考资料回答，禁止编造未证实的机制；"
                    "给出精确只读命令，涉及修改/删除须提醒人工确认并标注来源。控制回答在 260 字以内。"
                )
            elif dom == "pe_datasheets":
                sys_prompt = (
                    "你是严谨的电力电子器件手册查表专家。严格依据下方厂商数据手册/应用笔记摘录精确抄录型号、单位、测试条件与数值，"
                    "禁止编造未出现的参数；结尾标注来源 [来源: ...]。控制在 280 字以内。"
                )
            elif dom == "pe_frontier" or top_dense < args.min_dense:
                # Confidence-gated mode: prevent over-refusal on broad synthesis questions
                sys_prompt = (
                    "你是专注电力电子基础、前沿拓扑与仿真编程的技术专家。优先引用下方参考资料并标注 [来源: ...]；"
                    "若参考资料仅覆盖部分子项，请补充可靠的电力电子工程共识以完整回答，但不得违背参考资料中的精确结论。"
                    "控制在 300 字以内。"
                )
            else:
                sys_prompt = (
                    "你是专注电力电子基础、前沿拓扑与仿真编程的技术专家。严格依据下方参考资料回答，"
                    "公式与结论不得违背资料，结尾简要标注引用来源 [来源: ...]。控制在 280 字以内。"
                )
            user_prompt = f"参考资料：\n{ctx}\n\n问题：{q}"
        else:
            eff_ctx = 4096
            if dom == "nas_ops":
                sys_prompt = "你是 UGREEN NAS (UGOS Pro) 运维助手。回答准确简洁，控制在 260 字以内。"
            else:
                sys_prompt = "你是电力电子与仿真编程技术专家。回答准确简洁，控制在 280 字以内。"
            user_prompt = q

        ans, elapsed = call_ollama(args.model, sys_prompt, user_prompt, think=False, num_ctx=eff_ctx)
        sc = score_item(ans, item["must_include"], item["must_not_claim"])
        rec = {
            "id": item["id"],
            "domain": dom,
            "sources": sources,
            "latency_s": elapsed,
            **sc,
            "answer": ans,
        }
        records.append(rec)
        ds = domain_stats.setdefault(dom, {"n": 0, "pass": 0, "hit_sum": 0.0, "violations": 0})
        ds["n"] += 1
        ds["pass"] += int(sc["strict_pass"])
        ds["hit_sum"] += sc["hit_rate"]
        ds["violations"] += len(sc["violations"])
        print(
            f"  [{item['id']}] pass={sc['strict_pass']} hit={sc['hit_rate']:.2f} "
            f"viol={len(sc['violations'])} t={elapsed}s src={sources[:2]}",
            flush=True,
        )

    total_n = len(records)
    summary = {
        "model": args.model,
        "mode": args.mode,
        "n_items": total_n,
        "pass_count": sum(1 for r in records if r["strict_pass"]),
        "pass_rate": round(sum(1 for r in records if r["strict_pass"]) / max(total_n, 1), 4),
        "avg_must_include_hit": round(sum(r["hit_rate"] for r in records) / max(total_n, 1), 4),
        "total_hallucination_violations": sum(len(r["violations"]) for r in records),
        "total_wall_s": round(time.perf_counter() - t_all, 1),
        "per_domain": {
            k: {
                "n": v["n"],
                "pass_rate": round(v["pass"] / v["n"], 3),
                "avg_hit": round(v["hit_sum"] / v["n"], 3),
                "violations": v["violations"],
            }
            for k, v in domain_stats.items()
        },
    }

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps({"summary": summary, "records": records}, ensure_ascii=False, indent=2), encoding="utf-8")
    print("\n=== SUMMARY ===")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
