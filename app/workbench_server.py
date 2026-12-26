#!/usr/bin/env python3
"""Dual-Expert Local Web Workbench (runs on GPU host WSL2 127.0.0.1:8788, accessed via SSH tunnel).

Two strictly isolated expert modes:
  1. pe_expert : Power Electronics Fundamentals / Frontier / Simulation & Coding (Zhihu drafts)
  2. nas_ops   : UGREEN NAS (UGOS Pro) Ops & Data Curation Backend Expert (HITL read-only safety)

Zero third-party web framework dependencies (stdlib http.server + existing rag_engine.py).
"""

from __future__ import annotations

import argparse
import json
import sys
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path.home() / "local_ai" / "pipeline"))
from rag_engine import HybridRetriever

OLLAMA_URL = "http://127.0.0.1:11434/api/chat"

HTML_PAGE = r"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Local_AI 双专家工作台</title>
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body { font-family: 'Microsoft YaHei UI', system-ui, sans-serif; background: #F8FAFC; color: #1F2937; }
  header { background: #111827; color: #FFFFFF; padding: 14px 24px; display: flex; justify-content: space-between; align-items: center; }
  header h1 { font-size: 16px; font-weight: 700; letter-spacing: .2px; }
  header .badge { font-size: 12px; background: #1F2937; border: 1px solid #374151; padding: 4px 10px; border-radius: 99px; color: #D1D5DB; }
  main { max-width: 1120px; margin: 18px auto; padding: 0 18px; display: grid; grid-template-columns: 1fr 330px; gap: 16px; }
  .card { background: #FFFFFF; border: 1px solid #E5E7EB; border-radius: 8px; padding: 16px; }
  .modes { display: flex; gap: 8px; margin-bottom: 12px; flex-wrap: wrap; align-items: center; }
  button.mode { border: 1px solid #CBD5E1; background: #F8FAFC; color: #334155; padding: 7px 14px; border-radius: 6px; font-weight: 600; cursor: pointer; font-size: 13px; }
  button.mode.active-pe { background: #1E40AF; border-color: #1E40AF; color: #FFFFFF; }
  button.mode.active-nas { background: #065F46; border-color: #065F46; color: #FFFFFF; }
  select, textarea, button.send { font-family: inherit; font-size: 13.5px; }
  select { border: 1px solid #CBD5E1; border-radius: 6px; padding: 6px 10px; background: #FFFFFF; color: #111827; }
  textarea { width: 100%; min-height: 96px; border: 1px solid #CBD5E1; border-radius: 6px; padding: 10px 12px; resize: vertical; line-height: 1.5; }
  .row { display: flex; justify-content: space-between; align-items: center; margin-top: 10px; gap: 10px; flex-wrap: wrap; }
  button.send { background: #111827; color: #FFFFFF; border: none; padding: 8px 18px; border-radius: 6px; cursor: pointer; font-weight: 600; }
  button.send:disabled { opacity: .5; cursor: not-allowed; }
  button.stop { background: #FEF2F2; color: #B91C1C; border: 1px solid #FCA5A5; padding: 8px 14px; border-radius: 6px; cursor: pointer; font-weight: 600; font-family: inherit; font-size: 13.5px; display: none; }
  button.stop:hover { background: #FEE2E2; }
  .warn { background: #FFFBEB; border: 1px solid #FCD34D; color: #92400E; padding: 8px 12px; border-radius: 6px; font-size: 12px; margin-bottom: 10px; display: none; }
  #answer { white-space: pre-wrap; line-height: 1.65; font-size: 14px; margin-top: 14px; padding-top: 14px; border-top: 1px solid #E5E7EB; min-height: 140px; }
  .meta { font-size: 11.5px; color: #6B7280; margin-top: 8px; font-family: Consolas, monospace; }
  h2 { font-size: 13.5px; color: #111827; margin-bottom: 10px; }
  .src-item { background: #F8FAFC; border: 1px solid #E5E7EB; border-radius: 6px; padding: 9px 10px; margin-bottom: 8px; }
  .src-id { font-family: Consolas, monospace; font-size: 11px; color: #1E40AF; font-weight: 700; }
  .src-title { font-size: 12px; font-weight: 600; color: #111827; margin: 2px 0; }
  .src-snippet { font-size: 11.5px; color: #4B5563; line-height: 1.45; }
  .stat { font-size: 12px; color: #374151; line-height: 1.6; }
  @media (max-width: 860px) { main { grid-template-columns: 1fr; } }
</style>
</head>
<body>
<header>
  <h1>Local_AI 双专家工作台（4060 Ti 本地推理 · SSH 隧道访问）</h1>
  <span class="badge" id="statusBadge">加载状态中...</span>
</header>
<main>
  <section class="card">
    <div class="modes">
      <button class="mode active-pe" id="btnPE" onclick="setMode('pe')">电力电子专家（知乎创作）</button>
      <button class="mode" id="btnNAS" onclick="setMode('nas')">NAS 运维与数据后端专家</button>
      <select id="collectionSelect" title="知识库集合">
        <option value="auto">自动匹配电力电子三库</option>
        <option value="kb_pe_fundamentals">仅基础 (fundamentals)</option>
        <option value="kb_pe_frontier">仅前沿 (frontier)</option>
        <option value="kb_pe_sim_code">仅仿真/编程 (sim_code)</option>
      </select>
      <select id="modelSelect" title="本地模型">
        <option value="qwen3.5:4b">qwen3.5:4b (主力 ~77 tok/s)</option>
        <option value="qwen3:8b">qwen3:8b (对照 ~51 tok/s)</option>
        <option value="localai-pe-v1">localai-pe-v1 (1.7B 微调)</option>
      </select>
    </div>
    <div class="warn" id="nasWarn">安全边界：NAS 运维专家仅提供只读排查建议与命令草稿；涉及 sudo、修改配置或删除卷的操作必须人工核对确认后执行（HITL）。</div>
    <textarea id="question" placeholder="输入电力电子问题（如：SiC MOSFET 驱动布局关键坑点 / LLC ZVS 死区条件 / C2000 2P2Z 防饱和写法）..."></textarea>
    <div class="row">
      <label style="font-size:12.5px;color:#374151;"><input type="checkbox" id="useThink"> 开启深度思考 (think 模式，不限输出长度，耗时较长)</label>
      <div style="display:flex;gap:8px;">
        <button class="mode" id="copyBtn" onclick="copyAnswer()" style="display:none;">复制全文</button>
        <button class="stop" id="stopBtn" onclick="stopAsk()">停止生成</button>
        <button class="send" id="sendBtn" onclick="ask()">提交提问</button>
      </div>
    </div>
    <div id="answer">等待提问...</div>
    <details id="thinkBox" style="display:none;margin-top:10px;background:#F8FAFC;border:1px solid #E5E7EB;border-radius:6px;padding:8px 10px;">
      <summary style="cursor:pointer;font-size:12px;color:#4B5563;font-weight:600;">展开模型思考过程 (thinking)</summary>
      <pre id="thinkText" style="white-space:pre-wrap;font-size:12px;color:#4B5563;margin-top:6px;font-family:inherit;line-height:1.5;"></pre>
    </details>
    <div class="meta" id="metaInfo"></div>
  </section>
  <aside>
    <div class="card" style="margin-bottom:14px;">
      <h2>后端状态</h2>
      <div class="stat" id="sysStat">-</div>
    </div>
    <div class="card">
      <h2>RAG 引用来源</h2>
      <div id="sources"><div class="stat">提交问题后展示检索命中的参考卡片。</div></div>
    </div>
  </aside>
</main>
<script>
let currentMode = 'pe';
function setMode(m) {
  currentMode = m;
  document.getElementById('btnPE').className = 'mode' + (m === 'pe' ? ' active-pe' : '');
  document.getElementById('btnNAS').className = 'mode' + (m === 'nas' ? ' active-nas' : '');
  document.getElementById('collectionSelect').style.display = (m === 'pe' ? '' : 'none');
  document.getElementById('nasWarn').style.display = (m === 'nas' ? 'block' : 'none');
  document.getElementById('question').placeholder = m === 'pe'
    ? '输入电力电子问题（拓扑公式、SiC/GaN、前沿论文、PLECS/LTspice/C2000/Python）...'
    : '输入 UGREEN NAS 运维或数据质检问题（如：virsh list --all 为空 / 如何安全排查大目录 / 评估门禁指标）...';
}
async function loadStatus() {
  try {
    const r = await fetch('/api/status');
    const s = await r.json();
    document.getElementById('statusBadge').textContent = '就绪 · 门禁 ' + (s.release.pass_rate ? (s.release.pass_rate*100).toFixed(1)+'%' : 'N/A');
    const rows = Object.entries(s.collections).map(([k,v]) => `<div>• <code>${k}</code>: ${v} chunks</div>`).join('');
    document.getElementById('sysStat').innerHTML = `<div>当前模型门禁：<b>${s.release.model || '-'}</b> (${s.release.run_id || '-'})</div><div>严格通过率：<b>${s.release.pass_rate ? (s.release.pass_rate*100).toFixed(1)+'%' : '-'}</b> · 幻觉违例：<b>${s.release.violations ?? '-'}</b></div><hr style="margin:8px 0;border:none;border-top:1px solid #E5E7EB;">${rows}`;
  } catch (e) {
    document.getElementById('statusBadge').textContent = '连接异常';
  }
}
function copyAnswer() {
  const txt = document.getElementById('answer').textContent;
  navigator.clipboard.writeText(txt).then(() => {
    const b = document.getElementById('copyBtn');
    const old = b.textContent;
    b.textContent = '已复制';
    setTimeout(() => b.textContent = old, 1500);
  });
}
let activeController = null;
function stopAsk() {
  if (activeController) {
    activeController.abort();
    activeController = null;
  }
}
async function ask() {
  const q = document.getElementById('question').value.trim();
  if (!q) return;
  const btn = document.getElementById('sendBtn');
  const stopBtn = document.getElementById('stopBtn');
  btn.disabled = true;
  stopBtn.style.display = 'inline-block';
  document.getElementById('copyBtn').style.display = 'none';
  document.getElementById('thinkBox').style.display = 'none';
  document.getElementById('answer').textContent = '检索 RAG 并推理中（0s，无 token 上限，后端超时熔断 300s）...';
  document.getElementById('metaInfo').textContent = '';
  const controller = new AbortController();
  activeController = controller;
  const tStart = Date.now();
  const timer = setInterval(() => {
    const sec = Math.floor((Date.now() - tStart) / 1000);
    document.getElementById('answer').textContent = `检索 RAG 并推理中（已等待 ${sec}s，可随时点击「停止生成」中断，后端熔断 300s）...`;
  }, 1000);
  try {
    const r = await fetch('/api/ask', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      signal: controller.signal,
      body: JSON.stringify({
        mode: currentMode,
        collection: document.getElementById('collectionSelect').value,
        model: document.getElementById('modelSelect').value,
        think: document.getElementById('useThink').checked,
        question: q
      })
    });
    clearInterval(timer);
    const d = await r.json();
    if (d.error) { document.getElementById('answer').textContent = '错误: ' + d.error; return; }
    if (d.answer) {
      document.getElementById('answer').textContent = d.answer;
      document.getElementById('copyBtn').style.display = 'inline-block';
    } else if (d.thinking) {
      document.getElementById('answer').textContent = '提示：模型仅输出了思考过程（未产出最终正文）。可展开下方查看思考草稿，或取消勾选「开启深度思考」后重试。';
    } else {
      document.getElementById('answer').textContent = '提示：模型返回空内容，请重试或检查后端日志。';
    }
    if (d.thinking) {
      document.getElementById('thinkText').textContent = d.thinking;
      document.getElementById('thinkBox').style.display = 'block';
    }
    const saved = d.saved_path ? ` | saved=${d.saved_path}` : '';
    const ctx = d.num_ctx ? ` | ctx=${d.num_ctx}` : '';
    const toks = d.eval_count ? ` | tokens=${d.eval_count} (${d.done_reason || ''})` : '';
    document.getElementById('metaInfo').textContent = `model=${d.model} | mode=${d.mode} | latency=${d.latency_s}s${ctx}${toks}${saved}`;
    const srcEl = document.getElementById('sources');
    srcEl.innerHTML = d.sources.map(s => `<div class="src-item"><div class="src-id">${s.chunk_id} (dense=${s.dense_score})</div><div class="src-title">${s.title}</div><div class="src-snippet">${s.snippet}</div></div>`).join('') || '<div class="stat">无命中参考资料</div>';
  } catch (e) {
    clearInterval(timer);
    if (e && e.name === 'AbortError') {
      document.getElementById('answer').textContent = '已手动停止生成。可根据需要修改提示词或取消勾选「开启深度思考」后重新提交。';
    } else {
      document.getElementById('answer').textContent = '请求失败: ' + e + '\n请确认 start_workbench.ps1 窗口仍处于打开状态（关闭窗口后 WSL2 会休眠释放资源）。';
    }
  } finally {
    clearInterval(timer);
    activeController = null;
    stopBtn.style.display = 'none';
    btn.disabled = false;
  }
}
loadStatus();
</script>
</body>
</html>
"""

class WorkbenchState:
    def __init__(self, store_dir: Path, embed_dir: str, releases_file: Path):
        self.retriever = HybridRetriever(store_dir, embed_dir)
        self.releases_file = releases_file

    def status(self) -> dict:
        rel = {}
        if self.releases_file.exists():
            rel = json.loads(self.releases_file.read_text(encoding="utf-8"))
        cols = {k: v["N"] for k, v in self.retriever.cols.items()}
        return {"release": rel, "collections": cols}

    def query(self, mode: str, collection: str, model: str, question: str, think: bool) -> dict:
        import subprocess
        import time

        # Auto-heal: wake Ollama if WSL2 stopped it
        try:
            urllib.request.build_opener(urllib.request.ProxyHandler({})).open("http://127.0.0.1:11434/api/version", timeout=2).read()
        except Exception:
            subprocess.run(["sudo", "systemctl", "start", "ollama"], check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            time.sleep(2)
        if mode == "nas":
            cols = ["kb_nas_ops"]
            sys_prompt = (
                "你是 UGREEN NAS (UGOS Pro) 运维与数据后端专家。严格依据下方参考资料给出精准排查步骤与只读命令；"
                "涉及 sudo、修改配置或删除数据的命令必须标注风险与回滚方式，并提醒人工确认执行（HITL）。"
                "结尾标注引用来源 [来源: ...]。"
            )
        else:
            if collection in ("kb_pe_fundamentals", "kb_pe_frontier", "kb_pe_sim_code"):
                cols = [collection]
            else:
                cols = ["kb_pe_fundamentals", "kb_pe_frontier", "kb_pe_sim_code"]
            sys_prompt = (
                "你是专注电力电子基础、前沿拓扑与仿真/嵌入式编程的知乎硬核技术专家。"
                "优先依据下方参考资料回答并标注 [来源: ...]；公式使用规范 LaTeX；"
                "若资料仅覆盖部分内容，请补充可靠工程共识并区分边界，禁止编造器件参数。"
            )

        hits = []
        per_k = 3 if len(cols) == 1 else 2
        for c in cols:
            if c in self.retriever.cols:
                hits.extend(self.retriever.search(c, question, top_k=per_k))
        hits.sort(key=lambda x: x["dense_score"], reverse=True)
        hits = hits[:4]

        ctx = "\n\n".join(f"[来源: {h['chunk_id']}]\n{h['text']}" for h in hits)
        user_prompt = f"参考资料：\n{ctx}\n\n问题：{question}"
        # Adaptive context window tuned for RTX 4060 Ti 8GB VRAM; unlimited output tokens (-1) with 300s backend fuse
        ctx_map = {
            "qwen3.5:4b": 16384,
            "localai-pe-v1": 8192,
            "qwen3:8b": 6144,
        }
        num_ctx = ctx_map.get(model, 8192)
        num_pred = -1
        payload = {
            "model": model,
            "messages": [
                {"role": "system", "content": sys_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "stream": False,
            "think": think,
            "options": {"num_ctx": num_ctx, "temperature": 0.25, "num_predict": num_pred},
        }
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        req = urllib.request.Request(
            OLLAMA_URL,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
        )
        t0 = time.perf_counter()
        with opener.open(req, timeout=300) as resp:
            obj = json.loads(resp.read().decode("utf-8"))
        latency = round(time.perf_counter() - t0, 2)
        msg = obj.get("message", {})
        ans = (msg.get("content") or "").strip()
        thinking = (msg.get("thinking") or "").strip()
        eval_count = obj.get("eval_count", 0)
        done_reason = obj.get("done_reason", "")
        saved_path = ""
        if ans:
            import datetime as dt
            drafts_dir = Path.home() / "local_ai" / "drafts"
            drafts_dir.mkdir(parents=True, exist_ok=True)
            ts = dt.datetime.now().strftime("%Y%m%d_%H%M%S")
            fp = drafts_dir / f"{ts}_{mode}.md"
            src_lines = "\n".join(f"- `{h['chunk_id']}`: {h['title']}" for h in hits)
            fp.write_text(
                f"<!-- model={model} mode={mode} latency={latency}s tokens={eval_count} -->\n"
                f"# 提问\n{question}\n\n# 生成正文\n{ans}\n\n# RAG 引用来源\n{src_lines}\n",
                encoding="utf-8",
            )
            saved_path = f"~/local_ai/drafts/{fp.name}"
        sources = [
            {
                "chunk_id": h["chunk_id"],
                "title": h["title"],
                "dense_score": h["dense_score"],
                "snippet": h["text"][:160].replace("\n", " "),
            }
            for h in hits
        ]
        return {
            "answer": ans,
            "thinking": thinking,
            "sources": sources,
            "latency_s": latency,
            "num_ctx": num_ctx,
            "num_predict": num_pred,
            "eval_count": eval_count,
            "done_reason": done_reason,
            "saved_path": saved_path,
            "model": model,
            "mode": mode,
            "collections": cols,
        }


STATE: WorkbenchState | None = None


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        return

    def _send_json(self, code: int, data: dict) -> None:
        raw = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self):
        if self.path in ("/", "/index.html"):
            raw = HTML_PAGE.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)
        elif self.path == "/api/status":
            self._send_json(200, STATE.status())
        else:
            self._send_json(404, {"error": "not found"})

    def do_POST(self):
        if self.path != "/api/ask":
            self._send_json(404, {"error": "not found"})
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            body = json.loads(self.rfile.read(length).decode("utf-8"))
            q = (body.get("question") or "").strip()
            if not q:
                self._send_json(400, {"error": "question is empty"})
                return
            res = STATE.query(
                mode=body.get("mode", "pe"),
                collection=body.get("collection", "auto"),
                model=body.get("model", "qwen3.5:4b"),
                question=q,
                think=bool(body.get("think", False)),
            )
            self._send_json(200, res)
        except (BrokenPipeError, ConnectionResetError):
            # Client clicked "停止生成" (AbortController) or closed the tab
            return
        except Exception as exc:
            self._send_json(500, {"error": str(exc)})


def main() -> int:
    global STATE
    parser = argparse.ArgumentParser()
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8788)
    parser.add_argument("--store-dir", default=str(Path.home() / "local_ai" / "rag_store"))
    parser.add_argument("--embed-dir", default=str(Path.home() / "local_ai" / "models" / "bge-small-zh-v1.5"))
    parser.add_argument("--releases-file", default=str(Path.home() / "local_ai" / "releases" / "current.json"))
    args = parser.parse_args()

    STATE = WorkbenchState(Path(args.store_dir), args.embed_dir, Path(args.releases_file))
    srv = ThreadingHTTPServer((args.host, args.port), Handler)
    print(f"WORKBENCH_READY http://{args.host}:{args.port}", flush=True)
    srv.serve_forever()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
