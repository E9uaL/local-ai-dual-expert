#!/usr/bin/env python3
"""End-to-end automated pipeline orchestrator (Laptop/Control -> NAS -> GPU Host).

Steps:
  1. Collect & deduplicate arXiv power electronics papers on NAS (configured via LOCAL_AI_NAS_ALIAS).
  2. Rebuild curated KB cards (fundamentals, frontier synthesis, sim/code, desensitized NAS ops).
  3. Sync cleaned/ + datasets/ from NAS to GPU Host WSL2 local SSD (binary tar pipe).
  4. Build candidate RAG store (`rag_store_cand/`) on GPU Host CPU (0 VRAM conflict).
  5. Ensure Ollama is awake and run frozen 24-item eval (`eval_set.jsonl`).
  6. Quality Gate: promote `rag_store_cand/` -> `rag_store/` (backing up previous to `rag_store_prev/`)
     ONLY IF pass_rate >= current baseline AND hallucination_violations == 0.
  7. Archive pipeline run JSON report back to NAS `~/local_ai_data/artifacts/pipeline_runs/`.

Configuration:
  Copy `.env.example` to `.env.local` (gitignored) or pass CLI flags `--nas-alias` / `--gpu-alias`.

Supports `--rollback` to atomically restore `rag_store_prev/` on the GPU Host.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

PIPELINE_DIR = Path(__file__).resolve().parent
REPO_ROOT = PIPELINE_DIR.parent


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
DEFAULT_MODEL = os.environ.get("LOCAL_AI_MODEL", "qwen3.5:4b")
_changelog_env = os.environ.get("LOCAL_AI_NAS_CHANGELOG", "").strip()
NAS_CHANGELOG: Path | None = Path(_changelog_env) if _changelog_env else None


def run_cmd(cmd: list[str] | str, shell: bool = False, check: bool = True) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, shell=shell, check=check, text=True, capture_output=True, encoding="utf-8", errors="replace")


def run_wsl_bash(script: str) -> str:
    import base64
    b64 = base64.b64encode(script.replace("\r", "").encode("utf-8")).decode("ascii")
    res = subprocess.run(
        ["ssh", "-o", "BatchMode=yes", GPU_ALIAS, f"wsl -d Ubuntu -- bash -c 'echo {b64} | base64 -d | bash'"],
        text=True,
        capture_output=True,
        encoding="utf-8",
        errors="replace",
    )
    if res.returncode != 0:
        raise RuntimeError(f"WSL bash failed (rc={res.returncode}):\nSTDOUT:\n{res.stdout}\nSTDERR:\n{res.stderr}")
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
        raise RuntimeError(f"NAS bash failed (rc={res.returncode}):\nSTDOUT:\n{res.stdout}\nSTDERR:\n{res.stderr}")
    return res.stdout


def do_rollback() -> int:
    out = run_wsl_bash(
        """
set -euo pipefail
cd "$HOME/local_ai"
test -d rag_store_prev || { echo "NO_PREV_BACKUP"; exit 2; }
rm -rf rag_store_failed
if [ -d rag_store ]; then mv rag_store rag_store_failed; fi
mv rag_store_prev rag_store
echo "ROLLBACK_OK"
ls -la rag_store/
"""
    )
    print(out.strip())
    return 0


def sync_scripts_to_nas() -> None:
    files = [
        PIPELINE_DIR / "collect_arxiv_pe.py",
        PIPELINE_DIR / "build_curated_kbs.py",
        PIPELINE_DIR / "build_eval_and_sft.py",
    ]
    if NAS_CHANGELOG and NAS_CHANGELOG.exists():
        files.append(NAS_CHANGELOG)
    with tempfile.TemporaryDirectory() as td:
        for f in files:
            (Path(td) / f.name).write_bytes(f.read_bytes())
        cmd = f'tar -cf - -C "{td}" . | ssh -o BatchMode=yes {NAS_ALIAS} "mkdir -p ~/local_ai_data/scripts && tar -xf - -C ~/local_ai_data/scripts"'
        res = run_cmd(cmd, shell=True, check=False)
        if res.returncode != 0:
            raise RuntimeError(f"NAS script sync failed: {res.stderr}")


def sync_scripts_to_gpu() -> None:
    files = [
        PIPELINE_DIR / "rag_engine.py",
        PIPELINE_DIR / "eval_runner.py",
        PIPELINE_DIR / "ingest_docs.py",
        PIPELINE_DIR / "train_qlora.py",
    ]
    with tempfile.TemporaryDirectory() as td:
        for f in files:
            (Path(td) / f.name).write_bytes(f.read_bytes())
        cmd = f'tar -cf - -C "{td}" . | ssh -o BatchMode=yes {GPU_ALIAS} "wsl -d Ubuntu -- bash -c \'mkdir -p ~/local_ai/pipeline && tar -xf - -C ~/local_ai/pipeline\'"'
        res = run_cmd(cmd, shell=True, check=False)
        if res.returncode != 0:
            raise RuntimeError(f"GPU script sync failed: {res.stderr}")


def sync_data_nas_to_gpu() -> None:
    cmd = (
        f'ssh -o BatchMode=yes {NAS_ALIAS} "tar -cf - -C ~/local_ai_data cleaned datasets" | '
        f'ssh -o BatchMode=yes {GPU_ALIAS} "wsl -d Ubuntu -- bash -c \'mkdir -p ~/local_ai/active_data && tar -xf - -C ~/local_ai/active_data\'"'
    )
    res = run_cmd(cmd, shell=True, check=False)
    if res.returncode != 0:
        raise RuntimeError(f"NAS->GPU data sync failed: {res.stderr}")


def main() -> int:
    global NAS_ALIAS, GPU_ALIAS, NAS_CHANGELOG
    parser = argparse.ArgumentParser(description="Local_AI end-to-end automated pipeline with quality gate & rollback.")
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("--nas-alias", default=NAS_ALIAS, help="SSH config alias for NAS host.")
    parser.add_argument("--gpu-alias", default=GPU_ALIAS, help="SSH config alias for GPU host.")
    parser.add_argument("--nas-changelog", default="", help="Optional path to a desensitized NAS_CHANGELOG.md.")
    parser.add_argument("--skip-collect", action="store_true", help="Skip arXiv API call (rebuild/sync/eval only).")
    parser.add_argument("--min-pass-rate", type=float, default=-1.0, help="Override gate floor; default uses current release.")
    parser.add_argument("--rollback", action="store_true", help="Restore rag_store_prev -> rag_store on GPU host.")
    args = parser.parse_args()

    NAS_ALIAS = args.nas_alias
    GPU_ALIAS = args.gpu_alias
    if args.nas_changelog:
        NAS_CHANGELOG = Path(args.nas_changelog)

    if args.rollback:
        return do_rollback()

    run_id = dt.datetime.now().strftime("%Y%m%d_%H%M%S")
    print(f"=== PIPELINE RUN {run_id} (model={args.model}) ===", flush=True)

    # 1. Sync scripts to both nodes
    sync_scripts_to_nas()
    sync_scripts_to_gpu()
    print("[1/6] Scripts synced to NAS & GPU host.", flush=True)

    # 2. Run curated KB build, eval/SFT build, and optional arXiv collection on NAS
    collect_cmd = "" if args.skip_collect else 'python3 scripts/collect_arxiv_pe.py --data-dir "$HOME/local_ai_data" --delay 3.5'
    changelog_arg = ' --nas-changelog "$HOME/local_ai_data/scripts/NAS_CHANGELOG.md"' if (NAS_CHANGELOG and NAS_CHANGELOG.exists()) else ""
    nas_out = run_nas_bash(
        f"""
set -euo pipefail
cd "$HOME/local_ai_data"
python3 scripts/build_curated_kbs.py --data-dir "$HOME/local_ai_data"{changelog_arg}
python3 scripts/build_eval_and_sft.py --data-dir "$HOME/local_ai_data"
{collect_cmd}
"""
    )
    print("[2/6] NAS build/collect done:\n" + nas_out.strip(), flush=True)

    # 3. Sync cleaned/ & datasets/ NAS -> GPU Host local SSD
    sync_data_nas_to_gpu()
    print("[3/6] Data synced NAS -> GPU host local SSD.", flush=True)

    # 4. Build candidate RAG store + run gated 24-item eval
    gpu_out = run_wsl_bash(
        f"""
set -euo pipefail
PY="$HOME/local_ai/.venv/bin/python"
sudo systemctl start ollama
sleep 2
rm -rf "$HOME/local_ai/rag_store_cand"
"$PY" "$HOME/local_ai/pipeline/rag_engine.py" build \
  --data-dir "$HOME/local_ai/active_data" \
  --store-dir "$HOME/local_ai/rag_store_cand" \
  --model-dir "$HOME/local_ai/models/bge-small-zh-v1.5"

"$PY" "$HOME/local_ai/pipeline/eval_runner.py" \
  --model {args.model} --mode rag \
  --eval-file "$HOME/local_ai/active_data/datasets/eval_set.jsonl" \
  --store-dir "$HOME/local_ai/rag_store_cand" \
  --embed-dir "$HOME/local_ai/models/bge-small-zh-v1.5" \
  --out "$HOME/local_ai/runs/eval_cand_{run_id}.json"
"""
    )
    print("[4/6] Candidate RAG indexed & evaluated.", flush=True)

    # 5. Fetch eval summary & apply quality gate + atomic promotion
    gate_script = f"""
set -euo pipefail
python3 - <<'PY'
import json, shutil
from pathlib import Path

home = Path.home() / "local_ai"
cand_eval = json.loads((home / "runs" / "eval_cand_{run_id}.json").read_text(encoding="utf-8"))
summary = cand_eval["summary"]

rel_dir = home / "releases"
rel_dir.mkdir(parents=True, exist_ok=True)
cur_meta = rel_dir / "current.json"
prev_rate = 0.0
if cur_meta.exists():
    prev_rate = float(json.loads(cur_meta.read_text(encoding="utf-8")).get("pass_rate", 0.0))

override = {args.min_pass_rate}
threshold = override if override >= 0 else prev_rate
cand_rate = float(summary["pass_rate"])
violations = int(summary["total_hallucination_violations"])

passed = (cand_rate >= threshold) and (violations == 0)
report = {{
    "run_id": "{run_id}",
    "model": "{args.model}",
    "threshold_pass_rate": threshold,
    "cand_pass_rate": cand_rate,
    "cand_avg_hit": summary["avg_must_include_hit"],
    "violations": violations,
    "per_domain": summary["per_domain"],
    "promoted": passed,
}}

if passed:
    store = home / "rag_store"
    prev = home / "rag_store_prev"
    cand = home / "rag_store_cand"
    if prev.exists():
        shutil.rmtree(prev)
    if store.exists():
        store.rename(prev)
    cand.rename(store)
    cur_meta.write_text(json.dumps({{
        "run_id": "{run_id}",
        "model": "{args.model}",
        "pass_rate": cand_rate,
        "avg_must_include_hit": summary["avg_must_include_hit"],
        "violations": violations,
    }}, ensure_ascii=False, indent=2), encoding="utf-8")
else:
    cand = home / "rag_store_cand"
    if cand.exists():
        shutil.rmtree(cand)

(home / "runs" / "gate_{run_id}.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(report, ensure_ascii=False, indent=2))
PY
"""
    gate_out = run_wsl_bash(gate_script)
    print("[5/6] Quality Gate result:\n" + gate_out.strip(), flush=True)

    # 6. Archive gate report back to NAS
    arch_cmd = (
        f'ssh -o BatchMode=yes {GPU_ALIAS} "wsl -d Ubuntu -- bash -c \'cat ~/local_ai/runs/gate_{run_id}.json\'" | '
        f'ssh -o BatchMode=yes {NAS_ALIAS} "mkdir -p ~/local_ai_data/artifacts/pipeline_runs && cat > ~/local_ai_data/artifacts/pipeline_runs/gate_{run_id}.json"'
    )
    run_cmd(arch_cmd, shell=True, check=False)
    print(f"[6/6] Report archived to NAS: ~/local_ai_data/artifacts/pipeline_runs/gate_{run_id}.json", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
