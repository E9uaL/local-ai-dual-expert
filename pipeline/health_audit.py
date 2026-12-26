#!/usr/bin/env python3
"""Long-term health, drift, and hallucination sampling audit for Local_AI dual experts.

Checks:
  1. Infrastructure health: GPU host disk free, Ollama liveness, model presence, rag_store chunk counts.
  2. NAS backend health: SQLite paper count, freshness (days since last collect), /volume1 free, inbox backlog.
  3. Stratified canary sampling on BOTH experts (Power Electronics + NAS Ops) via live RAG + Ollama:
     - must_include hit rate, negation-aware hallucination violations, citation presence,
       empty/truncated output, latency spike.
  4. Classifies overall status as GREEN / YELLOW / RED with concrete intervention recommendations,
     and archives audit JSON to NAS `~/local_ai_data/artifacts/health_audits/`.
"""

from __future__ import annotations

import argparse
import base64
import datetime as dt
import json
import os
import random
import subprocess
import tempfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent


def _load_local_env() -> None:
    env_file = REPO_ROOT / ".env.local"
    if not env_file.exists():
        return
    for raw in env_file.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


_load_local_env()
NAS_ALIAS = os.environ.get("LOCAL_AI_NAS_ALIAS", "nas-host")
GPU_ALIAS = os.environ.get("LOCAL_AI_GPU_ALIAS", "gpu-host")


def run_wsl_bash(script: str) -> str:
    b64 = base64.b64encode(script.replace("\r", "").encode("utf-8")).decode("ascii")
    res = subprocess.run(
        ["ssh", "-o", "BatchMode=yes", GPU_ALIAS, f"wsl -d Ubuntu -- bash -c 'echo {b64} | base64 -d | bash'"],
        text=True,
        capture_output=True,
        encoding="utf-8",
        errors="replace",
    )
    if res.returncode != 0:
        raise RuntimeError(f"WSL bash failed (rc={res.returncode}): {res.stderr or res.stdout}")
    return res.stdout


def run_nas_bash(script: str) -> str:
    res = subprocess.run(
        ["ssh", "-o", "BatchMode=yes", NAS_ALIAS, "tr -d '\\r' | bash -s"],
        input=script,
        text=True,
        capture_output=True,
        encoding="utf-8",
        errors="replace",
    )
    if res.returncode != 0:
        raise RuntimeError(f"NAS bash failed (rc={res.returncode}): {res.stderr or res.stdout}")
    return res.stdout


def check_gpu_disks() -> dict:
    ps = "Get-PSDrive C,D | ForEach-Object { \"$($_.Name):$([math]::Round($_.Free/1GB,2))\" }"
    enc = base64.b64encode(ps.encode("utf-16le")).decode("ascii")
    res = subprocess.run(
        ["ssh", "-o", "BatchMode=yes", GPU_ALIAS, f"powershell -NoProfile -NonInteractive -EncodedCommand {enc}"],
        text=True,
        capture_output=True,
        encoding="utf-8",
        errors="replace",
    )
    disks = {}
    for line in res.stdout.splitlines():
        if ":" in line:
            k, v = line.strip().split(":", 1)
            if k in ("C", "D"):
                try:
                    disks[k] = float(v)
                except ValueError:
                    pass
    return disks


def check_nas_health() -> dict:
    raw = run_nas_bash(
        r"""
python3 - <<'PY'
import datetime as dt, json, sqlite3, shutil
from pathlib import Path

root = Path.home() / "local_ai_data"
vol_free_gb = round(shutil.disk_usage(str(root)).free / (1024**3), 1)
db = root / "state" / "collector.sqlite"
papers, last_collected, stale_days = 0, "", None
if db.exists():
    conn = sqlite3.connect(str(db))
    papers = conn.execute("SELECT COUNT(*) FROM papers").fetchone()[0]
    row = conn.execute("SELECT MAX(collected_at) FROM papers").fetchone()
    last_collected = row[0] or ""
    conn.close()
    if last_collected:
        try:
            ts = dt.datetime.fromisoformat(last_collected)
            if ts.tzinfo is None:
                ts = ts.replace(tzinfo=dt.timezone.utc)
            stale_days = round((dt.datetime.now(dt.timezone.utc) - ts).total_seconds() / 86400.0, 2)
        except Exception:
            stale_days = None

inbox_pending = 0
inbox = root / "inbox"
if inbox.exists():
    for fp in inbox.rglob("*"):
        if fp.is_file() and not fp.name.startswith(".") and fp.name.upper() != "README.MD":
            inbox_pending += 1

log_errs = 0
log_f = root / "state" / "collector.log"
if log_f.exists():
    tail = log_f.read_text(encoding="utf-8", errors="replace").splitlines()[-80:]
    log_errs = sum(1 for ln in tail if "WARN" in ln or "ERROR" in ln or "Traceback" in ln)

print(json.dumps({
    "volume1_free_gb": vol_free_gb,
    "sqlite_papers": papers,
    "last_collected_at": last_collected,
    "stale_days": stale_days,
    "inbox_pending_files": inbox_pending,
    "collector_log_recent_errors": log_errs,
}, ensure_ascii=False))
PY
"""
    )
    return json.loads(raw.strip().splitlines()[-1])


def run_gpu_canary_audit(model: str, per_domain: int, seed: int) -> dict:
    script = f"""
set -euo pipefail
sudo systemctl start ollama
sleep 2
"$HOME/local_ai/.venv/bin/python" - <<'PY'
import json, random, sys, time
from pathlib import Path

home = Path.home() / "local_ai"
sys.path.insert(0, str(home / "pipeline"))
import eval_runner
from rag_engine import DOMAIN_TO_COLLECTION, HybridRetriever

rng = random.Random({seed})
store_dir = home / "rag_store"
embed_dir = str(home / "models" / "bge-small-zh-v1.5")
rel_file = home / "releases" / "current.json"
release = json.loads(rel_file.read_text(encoding="utf-8")) if rel_file.exists() else {{}}

retriever = HybridRetriever(store_dir, embed_dir)
col_counts = {{k: v["N"] for k, v in retriever.cols.items()}}

items = [json.loads(ln) for ln in (home / "active_data" / "datasets" / "eval_set.jsonl").read_text(encoding="utf-8").splitlines() if ln.strip()]
by_dom = {{}}
for it in items:
    by_dom.setdefault(it["domain"], []).append(it)

sample = []
for dom, pool in sorted(by_dom.items()):
    k = min({per_domain}, len(pool))
    sample.extend(rng.sample(pool, k))

probes = []
for it in sample:
    dom = it["domain"]
    q = it["question"]
    col = DOMAIN_TO_COLLECTION[dom]
    hits = retriever.search(col, q, top_k=3)
    ctx = "\\n\\n".join(f"[参考{{i+1}} | 来源: {{h['chunk_id']}}]\\n{{h['text']}}" for i, h in enumerate(hits))
    top_dense = hits[0]["dense_score"] if hits else 0.0
    if dom == "nas_ops":
        sys_p = "你是 UGREEN NAS (UGOS Pro) 运维助手。严格依据参考资料回答，禁止编造；结尾标注 [来源: ...]。控制在 260 字以内。"
    elif dom == "pe_frontier" or top_dense < 0.42:
        sys_p = "你是电力电子专家。优先引用参考资料并标注 [来源: ...]；未覆盖子项可补充工程共识。控制在 300 字以内。"
    else:
        sys_p = "你是电力电子与仿真编程技术专家。严格依据参考资料回答，结尾标注 [来源: ...]。控制在 280 字以内。"
    ans, lat = eval_runner.call_ollama("{model}", sys_p, f"参考资料：\\n{{ctx}}\\n\\n问题：{{q}}", think=False)
    sc = eval_runner.score_item(ans, it["must_include"], it["must_not_claim"])
    has_cite = ("来源" in ans) or (":" in ans and any(h["chunk_id"].split("#")[0] in ans for h in hits))
    probes.append({{
        "id": it["id"],
        "domain": dom,
        "strict_pass": sc["strict_pass"],
        "hit_rate": sc["hit_rate"],
        "violations": sc["violations"],
        "negated_mentions": sc["negated_mentions"],
        "has_citation": has_cite,
        "empty_or_short": len(ans.strip()) < 25,
        "latency_s": lat,
        "top_dense": top_dense,
        "misses": sc["misses"],
    }})

n = len(probes)
pass_n = sum(1 for p in probes if p["strict_pass"])
viol_n = sum(len(p["violations"]) for p in probes)
empty_n = sum(1 for p in probes if p["empty_or_short"])
cite_n = sum(1 for p in probes if p["has_citation"])
avg_lat = round(sum(p["latency_s"] for p in probes) / max(n, 1), 2)
max_lat = round(max((p["latency_s"] for p in probes), default=0.0), 2)

print(json.dumps({{
    "model": "{model}",
    "release": release,
    "collection_chunks": col_counts,
    "sample_size": n,
    "pass_count": pass_n,
    "pass_rate": round(pass_n / max(n, 1), 4),
    "hallucination_violations": viol_n,
    "empty_or_short_count": empty_n,
    "citation_rate": round(cite_n / max(n, 1), 4),
    "avg_latency_s": avg_lat,
    "max_latency_s": max_lat,
    "probes": probes,
}}, ensure_ascii=False))
PY
"""
    raw = run_wsl_bash(script)
    return json.loads(raw.strip().splitlines()[-1])


def evaluate_status(disks: dict, nas: dict, gpu: dict) -> tuple[str, list[str], list[str]]:
    alerts: list[str] = []
    actions: list[str] = []
    sev = "GREEN"

    def bump(level: str) -> None:
        nonlocal sev
        order = {"GREEN": 0, "YELLOW": 1, "RED": 2}
        if order[level] > order[sev]:
            sev = level

    if disks.get("C", 999) < 15.0:
        bump("RED")
        alerts.append(f"GPU 主机 C 盘可用仅 {disks['C']} GB (<15 GB)")
        actions.append("立即检查 C 盘临时文件/缓存，严禁往 C 盘写模型权重")
    elif disks.get("D", 999) < 20.0:
        bump("YELLOW")
        alerts.append(f"GPU 主机 D 盘可用仅 {disks['D']} GB (<20 GB)")
        actions.append("清理旧 checkpoint/未使用模型或归档至 NAS")

    if nas.get("volume1_free_gb", 9999) < 100.0:
        bump("YELLOW")
        alerts.append(f"NAS /volume1 剩余 {nas['volume1_free_gb']} GB (<100 GB)")
        actions.append("清理旧数据或扩容")

    if nas.get("stale_days") is not None and nas["stale_days"] > 10.0:
        bump("YELLOW")
        alerts.append(f"NAS arXiv 采集已 {nas['stale_days']} 天未更新")
        actions.append("检查 /etc/cron.d/local-ai-collect 与 collector.log")

    if nas.get("collector_log_recent_errors", 0) > 0:
        bump("YELLOW")
        alerts.append(f"NAS collector.log 近期出现 {nas['collector_log_recent_errors']} 条 WARN/ERROR")
        actions.append("查看 ~/local_ai_data/state/collector.log 排查网络或 API 限流")

    if nas.get("inbox_pending_files", 0) > 0:
        actions.append(f"检测到 inbox/ 有 {nas['inbox_pending_files']} 个新投递文档，运行 ingest_docs.py + run_pipeline.py 入库")

    for col, cnt in gpu.get("collection_chunks", {}).items():
        if cnt == 0:
            bump("RED")
            alerts.append(f"RAG 集合 {col} 为空（0 chunks）")
            actions.append("立即执行 python pipeline/run_pipeline.py --rollback")

    if gpu["hallucination_violations"] > 0:
        bump("RED")
        alerts.append(f"抽样检测到 {gpu['hallucination_violations']} 处幻觉黑名单违例")
        actions.append("核查违例 probe 原文，补充权威卡片/修正提示词，或执行 --rollback")

    if gpu["empty_or_short_count"] > 0:
        bump("RED")
        alerts.append(f"检测到 {gpu['empty_or_short_count']} 次空输出或异常截断")
        actions.append("检查 Ollama 服务日志、显存余量与 think 参数")

    if gpu["pass_rate"] < 0.65:
        bump("RED")
        alerts.append(f"抽样通过率降至 {gpu['pass_rate']*100:.1f}% (<65%)")
        actions.append("触发完整 24 题评估，必要时执行 --rollback 并复查新增噪声文档")
    elif gpu["pass_rate"] < 0.75:
        bump("YELLOW")
        alerts.append(f"抽样通过率偏低 {gpu['pass_rate']*100:.1f}% (<75%)")
        actions.append("检查 misses 集中的知识盲区，补充权威卡片或收紧相关性过滤")

    if gpu["citation_rate"] < 0.75:
        bump("YELLOW")
        alerts.append(f"来源引用标注率仅 {gpu['citation_rate']*100:.1f}% (<75%)")
        actions.append("检查 RAG 系统提示词或模型是否出现风格漂移")

    if gpu["max_latency_s"] > 20.0:
        bump("YELLOW")
        alerts.append(f"单题最大延迟达 {gpu['max_latency_s']}s (>20s)")
        actions.append("检查是否出现 CPU 卸载或桌面程序抢占显存")

    if not actions:
        actions.append("系统健康，维持当前版本；按周投递新文献并按需扩充 dataset_vN.jsonl")
    return sev, alerts, actions


def main() -> int:
    global NAS_ALIAS, GPU_ALIAS
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", default="qwen3.5:4b")
    parser.add_argument("--nas-alias", default=NAS_ALIAS, help="SSH config alias for NAS host.")
    parser.add_argument("--gpu-alias", default=GPU_ALIAS, help="SSH config alias for GPU host.")
    parser.add_argument("--per-domain", type=int, default=2, help="Canary questions sampled per domain.")
    parser.add_argument("--seed", type=int, default=-1, help="Fixed seed for reproducibility; -1 uses today.")
    args = parser.parse_args()

    NAS_ALIAS = args.nas_alias
    GPU_ALIAS = args.gpu_alias

    now = dt.datetime.now()
    audit_id = now.strftime("%Y%m%d_%H%M%S")
    seed = args.seed if args.seed >= 0 else int(now.strftime("%Y%m%d"))

    disks = check_gpu_disks()
    nas = check_nas_health()
    gpu = run_gpu_canary_audit(args.model, args.per_domain, seed)
    status, alerts, actions = evaluate_status(disks, nas, gpu)

    report = {
        "audit_id": audit_id,
        "status": status,
        "seed": seed,
        "gpu_disks_free_gb": disks,
        "nas_health": nas,
        "canary_audit": gpu,
        "alerts": alerts,
        "recommended_actions": actions,
    }

    # Save locally & archive to NAS
    local_dir = Path(__file__).resolve().parent.parent / "data" / "audits"
    local_dir.mkdir(parents=True, exist_ok=True)
    local_fp = local_dir / f"audit_{audit_id}.json"
    local_fp.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    with tempfile.NamedTemporaryFile("w", encoding="utf-8", delete=False, suffix=".json") as tf:
        json.dump(report, tf, ensure_ascii=False, indent=2)
        tmp_path = Path(tf.name)
    try:
        subprocess.run(
            f'type "{tmp_path}" | ssh -o BatchMode=yes {NAS_ALIAS} "mkdir -p ~/local_ai_data/artifacts/health_audits && cat > ~/local_ai_data/artifacts/health_audits/audit_{audit_id}.json"',
            shell=True,
            check=False,
        )
    finally:
        tmp_path.unlink(missing_ok=True)

    print(f"=== HEALTH AUDIT {audit_id} | STATUS: {status} ===")
    print(f"GPU Disks Free: C={disks.get('C')}GB, D={disks.get('D')}GB")
    print(f"NAS: /volume1 free={nas['volume1_free_gb']}GB | papers={nas['sqlite_papers']} | stale_days={nas['stale_days']} | inbox={nas['inbox_pending_files']}")
    print(
        f"Canary ({gpu['model']}): pass={gpu['pass_count']}/{gpu['sample_size']} ({gpu['pass_rate']*100:.1f}%) | "
        f"viol={gpu['hallucination_violations']} | cite={gpu['citation_rate']*100:.1f}% | "
        f"avg_lat={gpu['avg_latency_s']}s (max={gpu['max_latency_s']}s)"
    )
    if alerts:
        print("ALERTS:")
        for a in alerts:
            print(f"  - {a}")
    print("ACTIONS:")
    for ac in actions:
        print(f"  - {ac}")
    print(f"ARCHIVED: {local_fp} & NAS:~/local_ai_data/artifacts/health_audits/audit_{audit_id}.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
