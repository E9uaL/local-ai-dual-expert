#!/usr/bin/env bash
# Zero-laptop weekly sync, PDF inbox ingestion, AI curation, index rebuild & quality gate.
# Runs on GPU host WSL2 (triggered every Monday 10:45 by Windows Task Scheduler).
# Reads private NAS connection variables from ~/.config or local_ai/pipeline/.nas_env (0600).

set -euo pipefail

HOME_AI="$HOME/local_ai"
ENV_FILE="$HOME_AI/pipeline/.nas_env"
if [ ! -f "$ENV_FILE" ]; then
  echo "[ERROR] Missing $ENV_FILE (must define NAS_HOST, NAS_USER, NAS_SSH_KEY)" >&2
  exit 2
fi
# shellcheck disable=SC1090
source "$ENV_FILE"

PY="$HOME_AI/.venv/bin/python"
RUN_ID="$(date +%Y%m%d_%H%M%S)"
LOG_FILE="$HOME_AI/runs/weekly_sync.log"
mkdir -p "$HOME_AI/runs" "$HOME_AI/active_data" "$HOME_AI/releases"

exec > >(tee -a "$LOG_FILE") 2>&1
echo "=== GPU WEEKLY SYNC $RUN_ID (model=${MODEL:-qwen3.5:4b}) ==="

SSH_OPTS=(-o BatchMode=yes -o StrictHostKeyChecking=accept-new -o ConnectTimeout=15 -i "$NAS_SSH_KEY")
NAS_TARGET="${NAS_USER}@${NAS_HOST}"

# 1. Check NAS reachability before doing anything expensive
if ! ssh "${SSH_OPTS[@]}" "$NAS_TARGET" "test -d ~/local_ai_data"; then
  echo "[WARN] NAS unreachable or ~/local_ai_data missing; aborting cleanly."
  exit 0
fi

# 2. Pull cleaned/, datasets/, and inbox/ directly from NAS over LAN
echo "[1/6] Pulling cleaned/, datasets/, inbox/ from NAS..."
ssh "${SSH_OPTS[@]}" "$NAS_TARGET" "tar -cf - -C ~/local_ai_data cleaned datasets inbox" \
  | tar -xf - -C "$HOME_AI/active_data"

# 3. Parse newly dropped PDF/Markdown/TXT docs in inbox/ (pypdf lives on GPU host venv!)
echo "[2/6] Running ingest_docs.py (PDF/MD/TXT)..."
"$PY" "$HOME_AI/pipeline/ingest_docs.py" --data-dir "$HOME_AI/active_data"

# 4. Build candidate 4-collection Hybrid RAG store on CPU
echo "[3/6] Building candidate RAG store..."
rm -rf "$HOME_AI/rag_store_cand"
"$PY" "$HOME_AI/pipeline/rag_engine.py" build \
  --data-dir "$HOME_AI/active_data" \
  --store-dir "$HOME_AI/rag_store_cand" \
  --model-dir "$HOME_AI/models/bge-small-zh-v1.5"

# 5. Wake Ollama, run AI data curation triage + 24-item quality gate
MODEL="${MODEL:-qwen3.5:4b}"
echo "[4/6] Starting Ollama & running curation_agent.py..."
sudo systemctl start ollama
sleep 2
if [ -f "$HOME_AI/active_data/cleaned/kb_pe_frontier.jsonl" ]; then
  "$PY" "$HOME_AI/pipeline/curation_agent.py" \
    --input "$HOME_AI/active_data/cleaned/kb_pe_frontier.jsonl" \
    --model "$MODEL" --limit 15 \
    --out "$HOME_AI/runs/curation_${RUN_ID}.json"
fi

echo "[5/6] Running 24-item quality gate..."
"$PY" "$HOME_AI/pipeline/eval_runner.py" \
  --model "$MODEL" --mode rag \
  --eval-file "$HOME_AI/active_data/datasets/eval_set.jsonl" \
  --store-dir "$HOME_AI/rag_store_cand" \
  --embed-dir "$HOME_AI/models/bge-small-zh-v1.5" \
  --out "$HOME_AI/runs/eval_cand_${RUN_ID}.json"

"$PY" - "$RUN_ID" "$MODEL" <<'PY'
import json, shutil, sys
from pathlib import Path

run_id, model = sys.argv[1], sys.argv[2]
home = Path.home() / "local_ai"
summary = json.loads((home / "runs" / f"eval_cand_{run_id}.json").read_text(encoding="utf-8"))["summary"]
cur_meta = home / "releases" / "current.json"
prev_rate = float(json.loads(cur_meta.read_text(encoding="utf-8")).get("pass_rate", 0.0)) if cur_meta.exists() else 0.0

cand_rate = float(summary["pass_rate"])
violations = int(summary["total_hallucination_violations"])
passed = (cand_rate >= prev_rate) and (violations == 0)

report = {
    "run_id": run_id,
    "trigger": "gpu_weekly_sync",
    "model": model,
    "threshold_pass_rate": prev_rate,
    "cand_pass_rate": cand_rate,
    "cand_avg_hit": summary["avg_must_include_hit"],
    "violations": violations,
    "per_domain": summary["per_domain"],
    "promoted": passed,
}
if passed:
    store, prev, cand = home / "rag_store", home / "rag_store_prev", home / "rag_store_cand"
    if prev.exists():
        shutil.rmtree(prev)
    if store.exists():
        store.rename(prev)
    cand.rename(store)
    cur_meta.write_text(json.dumps({
        "run_id": run_id, "model": model, "pass_rate": cand_rate,
        "avg_must_include_hit": summary["avg_must_include_hit"], "violations": violations,
    }, ensure_ascii=False, indent=2), encoding="utf-8")
else:
    cand = home / "rag_store_cand"
    if cand.exists():
        shutil.rmtree(cand)

(home / "runs" / f"gate_{run_id}.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(report, ensure_ascii=False, indent=2))
PY

# 6. Archive gate & curation reports straight back to NAS
echo "[6/6] Archiving reports to NAS..."
ssh "${SSH_OPTS[@]}" "$NAS_TARGET" "mkdir -p ~/local_ai_data/artifacts/pipeline_runs ~/local_ai_data/artifacts/curation_reports"
ssh "${SSH_OPTS[@]}" "$NAS_TARGET" "cat > ~/local_ai_data/artifacts/pipeline_runs/gate_${RUN_ID}.json" < "$HOME_AI/runs/gate_${RUN_ID}.json"
if [ -f "$HOME_AI/runs/curation_${RUN_ID}.json" ]; then
  ssh "${SSH_OPTS[@]}" "$NAS_TARGET" "cat > ~/local_ai_data/artifacts/curation_reports/curation_${RUN_ID}.json" < "$HOME_AI/runs/curation_${RUN_ID}.json"
fi
echo "=== GPU WEEKLY SYNC DONE $RUN_ID ==="
