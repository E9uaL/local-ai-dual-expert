#!/usr/bin/env python3
"""Backend Data Curation Agent: uses local Ollama model to triage & score newly collected papers.

Produces a structured JSON review queue (`curation_report.json`) with:
  - relevance score (1-5) for power electronics theory / frontier / simulation / MCU coding
  - 1-sentence Chinese summary
  - recommended collection (`kb_pe_frontier`, `kb_pe_sim_code`, or `reject`)
  - Zhihu article potential flag
Never deletes raw files automatically; human reviews before promotion.
"""

from __future__ import annotations

import argparse
import json
import re
import time
import urllib.request
from pathlib import Path

OLLAMA_URL = "http://127.0.0.1:11434/api/chat"


def ask_curator(model: str, title: str, abstract: str) -> dict:
    sys_prompt = (
        "你是电力电子知识库的数据质检与筛选专家。请评估下面这篇论文对「电力电子基础/前沿拓扑/"
        "宽禁带器件/仿真(PLECS/LTspice/Simulink)/嵌入式数字控制(C2000/STM32)」的价值。"
        "只输出合法 JSON 对象，字段必须为："
        '{"score": 1到5整数, "target": "kb_pe_frontier|kb_pe_sim_code|reject", '
        '"zhihu_worthy": true或false, "summary_zh": "一句话中文总结(<=45字)", "reason": "简短理由(<=25字)"}'
    )
    user_prompt = f"标题: {title}\n摘要: {abstract[:750]}"
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": sys_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "stream": False,
        "think": False,
        "format": "json",
        "options": {"num_ctx": 2048, "temperature": 0.1, "num_predict": 220},
    }
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    req = urllib.request.Request(
        OLLAMA_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    with opener.open(req, timeout=90) as resp:
        obj = json.loads(resp.read().decode("utf-8"))
    raw = obj.get("message", {}).get("content", "").strip()
    m = re.search(r"\{.*\}", raw, re.DOTALL)
    if not m:
        return {"score": 0, "target": "reject", "zhihu_worthy": False, "summary_zh": raw[:45], "reason": "json_parse_fail"}
    parsed = json.loads(m.group(0))
    return parsed


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True, help="Input cleaned JSONL file (e.g. kb_pe_frontier.jsonl).")
    parser.add_argument("--model", default="qwen3.5:4b")
    parser.add_argument("--limit", type=int, default=8)
    parser.add_argument("--out", required=True)
    args = parser.parse_args()

    lines = [ln for ln in Path(args.input).read_text(encoding="utf-8").splitlines() if ln.strip()]
    docs = [json.loads(ln) for ln in lines][: args.limit]
    results = []
    t0 = time.perf_counter()
    for doc in docs:
        # Extract abstract portion after "Abstract: "
        txt = doc.get("text", "")
        ab = txt.split("Abstract:", 1)[1].split("Source:", 1)[0].strip() if "Abstract:" in txt else txt
        verdict = ask_curator(args.model, doc.get("title", ""), ab)
        rec = {
            "id": doc["id"],
            "title": doc.get("title", ""),
            "published": doc.get("published", ""),
            "url": doc.get("url", ""),
            **verdict,
        }
        results.append(rec)
        print(
            f"  [{rec['id']}] score={rec.get('score')} target={rec.get('target')} "
            f"zhihu={rec.get('zhihu_worthy')} | {rec.get('summary_zh')}",
            flush=True,
        )

    keep = [r for r in results if int(r.get("score", 0)) >= 3 and r.get("target") != "reject"]
    report = {
        "model": args.model,
        "input": args.input,
        "reviewed": len(results),
        "kept": len(keep),
        "rejected": len(results) - len(keep),
        "wall_s": round(time.perf_counter() - t0, 1),
        "items": results,
    }
    out_p = Path(args.out)
    out_p.parent.mkdir(parents=True, exist_ok=True)
    out_p.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[DONE] reviewed={len(results)} kept={len(keep)} rejected={len(results)-len(keep)} wall={report['wall_s']}s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
