#!/usr/bin/env python3
"""Dual-Expert Local Web Workbench (runs on GPU host WSL2 127.0.0.1:8788, accessed via SSH tunnel).

Two strictly isolated expert modes:
  1. pe_expert : Power Electronics Fundamentals / Frontier / Simulation & Coding (Zhihu drafts)
  2. nas_ops   : UGREEN NAS (UGOS Pro) Ops & Data Curation Backend Expert (HITL read-only safety)

Features:
  - Zero third-party web framework dependencies (stdlib http.server + existing rag_engine.py).
  - Offline-first Zhihu-style Markdown + LaTeX preview renderer (XSS-safe, zero external CDN).
  - 3 view modes: Zhihu preview / live split-pane .md sync / raw Markdown editor.
  - Drag-and-drop & file picker to preview local .md files, plus read-only history drafts browser.
  - One-click copy (Markdown source & Zhihu rich-text HTML) + download .md.
  - Adaptive num_ctx per model, num_predict=-1, 300s backend fuse, AbortController stop button.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import subprocess
import sys
import time
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path.home() / "local_ai" / "pipeline"))
from rag_engine import HybridRetriever

OLLAMA_URL = "http://127.0.0.1:11434/api/chat"
SAFE_DRAFT_NAME = re.compile(r"^[A-Za-z0-9_.-]+\.md$")

HTML_PAGE = r"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Local_AI 双专家工作台 · 知乎 Markdown 实时预览</title>
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body { font-family: 'Microsoft YaHei UI', -apple-system, BlinkMacSystemFont, 'PingFang SC', system-ui, sans-serif; background: #F4F6F9; color: #1F2937; }
  header { background: #111827; color: #FFFFFF; padding: 12px 24px; display: flex; justify-content: space-between; align-items: center; }
  header h1 { font-size: 15.5px; font-weight: 700; letter-spacing: .2px; }
  header .badge { font-size: 12px; background: #1F2937; border: 1px solid #374151; padding: 4px 11px; border-radius: 99px; color: #D1D5DB; }
  main { max-width: 1380px; margin: 16px auto; padding: 0 18px 28px; display: grid; grid-template-columns: 1fr 300px; gap: 16px; align-items: start; }
  .card { background: #FFFFFF; border: 1px solid #E5E7EB; border-radius: 8px; padding: 16px; }
  .modes { display: flex; gap: 8px; margin-bottom: 10px; flex-wrap: wrap; align-items: center; }
  button.mode, button.tool { border: 1px solid #CBD5E1; background: #F8FAFC; color: #334155; padding: 6px 12px; border-radius: 6px; font-weight: 600; cursor: pointer; font-size: 12.5px; font-family: inherit; transition: background .12s, border-color .12s; }
  button.mode:hover, button.tool:hover { background: #EFF6FF; border-color: #93C5FD; color: #1E40AF; }
  button.mode.active-pe { background: #1E40AF; border-color: #1E40AF; color: #FFFFFF; }
  button.mode.active-nas { background: #065F46; border-color: #065F46; color: #FFFFFF; }
  button.tool.primary-copy { background: #EFF6FF; border-color: #93C5FD; color: #1772F6; }
  button.tool.primary-copy:hover { background: #1772F6; border-color: #1772F6; color: #FFFFFF; }
  button.tool.zhihu-copy { background: #1772F6; border-color: #1772F6; color: #FFFFFF; }
  button.tool.zhihu-copy:hover { background: #145EDB; }
  select, textarea { font-family: inherit; font-size: 13.5px; }
  select { border: 1px solid #CBD5E1; border-radius: 6px; padding: 6px 10px; background: #FFFFFF; color: #111827; max-width: 100%; }
  #question { width: 100%; min-height: 84px; border: 1px solid #CBD5E1; border-radius: 6px; padding: 10px 12px; resize: vertical; line-height: 1.5; }
  .row { display: flex; justify-content: space-between; align-items: center; margin-top: 10px; gap: 10px; flex-wrap: wrap; }
  button.send { background: #111827; color: #FFFFFF; border: none; padding: 8px 18px; border-radius: 6px; cursor: pointer; font-weight: 600; font-family: inherit; font-size: 13px; }
  button.send:disabled { opacity: .5; cursor: not-allowed; }
  button.stop { background: #FEF2F2; color: #B91C1C; border: 1px solid #FCA5A5; padding: 7px 14px; border-radius: 6px; cursor: pointer; font-weight: 600; font-family: inherit; font-size: 13px; display: none; }
  button.stop:hover { background: #FEE2E2; }
  .warn { background: #FFFBEB; border: 1px solid #FCD34D; color: #92400E; padding: 8px 12px; border-radius: 6px; font-size: 12px; margin-bottom: 10px; display: none; }
  .status-banner { display: none; margin-top: 12px; padding: 10px 14px; border-radius: 6px; font-size: 13px; line-height: 1.5; border: 1px solid #BFDBFE; background: #EFF6FF; color: #1E3A8A; white-space: pre-wrap; }
  .status-banner.err { border-color: #FCA5A5; background: #FEF2F2; color: #991B1B; }
  .status-banner.warn-box { border-color: #FCD34D; background: #FFFBEB; color: #92400E; }

  /* Output Toolbar & View Switcher */
  .out-section { margin-top: 14px; padding-top: 14px; border-top: 1px solid #E5E7EB; }
  .out-toolbar { display: flex; justify-content: space-between; align-items: center; gap: 8px; flex-wrap: wrap; margin-bottom: 12px; }
  .tabs { display: inline-flex; background: #F1F5F9; border: 1px solid #E2E8F0; border-radius: 7px; padding: 3px; gap: 2px; }
  .tab { border: none; background: transparent; color: #475569; padding: 5px 12px; border-radius: 5px; font-size: 12.5px; font-weight: 600; cursor: pointer; font-family: inherit; }
  .tab.active { background: #FFFFFF; color: #1772F6; box-shadow: 0 1px 2px rgba(15, 23, 42, .08); }
  .actions { display: flex; gap: 6px; flex-wrap: wrap; align-items: center; }
  .opt-chk { font-size: 12px; color: #475569; display: inline-flex; align-items: center; gap: 4px; margin-right: 4px; cursor: pointer; }
  .drop-hint { font-size: 11.5px; color: #64748B; margin-bottom: 8px; display: flex; justify-content: space-between; flex-wrap: wrap; gap: 6px; }
  .viewer-wrap { position: relative; border-radius: 8px; }
  .viewer-wrap.drag-over { outline: 2px dashed #1772F6; outline-offset: 2px; background: #EFF6FF; }
  .viewer-grid { display: grid; grid-template-columns: 1fr; gap: 12px; }
  .viewer-grid.split { grid-template-columns: 1fr 1fr; }
  .pane-label { font-size: 11px; font-weight: 700; color: #64748B; letter-spacing: .2px; margin-bottom: 5px; display: flex; justify-content: space-between; align-items: center; }
  #mdEditor { width: 100%; min-height: 460px; max-height: 76vh; border: 1px solid #CBD5E1; border-radius: 8px; padding: 14px; font-family: Consolas, 'JetBrains Mono', 'Courier New', monospace; font-size: 13px; line-height: 1.62; color: #1E293B; background: #F8FAFC; resize: vertical; }
  #mdEditor:focus { outline: none; border-color: #1772F6; background: #FFFFFF; }

  /* Zhihu Article Preview Sheet */
  .zhihu-shell { border: 1px solid #E5E7EB; border-radius: 8px; background: #FFFFFF; padding: 26px 32px; min-height: 220px; max-height: 76vh; overflow-y: auto; }
  .zhihu-article { max-width: 720px; margin: 0 auto; font-family: -apple-system, BlinkMacSystemFont, 'Helvetica Neue', 'PingFang SC', 'Source Han Sans SC', 'Noto Sans CJK SC', 'WenQuanYi Micro Hei', 'Microsoft YaHei', sans-serif; font-size: 15px; line-height: 1.78; color: #191B1F; word-break: break-word; }
  .zhihu-article .empty-placeholder { color: #94A3B8; font-size: 13.5px; text-align: center; padding: 48px 16px; }
  .zhihu-article h1 { font-size: 23px; font-weight: 700; color: #121212; line-height: 1.38; margin: 6px 0 16px; padding-bottom: 10px; border-bottom: 1px solid #EBEBEB; }
  .zhihu-article h2 { font-size: 19px; font-weight: 700; color: #121212; line-height: 1.45; margin: 22px 0 10px; }
  .zhihu-article h3 { font-size: 16.5px; font-weight: 700; color: #191B1F; line-height: 1.5; margin: 18px 0 8px; }
  .zhihu-article h4, .zhihu-article h5, .zhihu-article h6 { font-size: 15px; font-weight: 700; color: #191B1F; margin: 14px 0 6px; }
  .zhihu-article p { margin: 10px 0; }
  .zhihu-article strong { font-weight: 700; color: #121212; }
  .zhihu-article em { font-style: italic; }
  .zhihu-article del { color: #8590A6; text-decoration: line-through; }
  .zhihu-article a { color: #1772F6; text-decoration: none; border-bottom: 1px solid rgba(23,114,246,.3); }
  .zhihu-article a:hover { border-bottom-color: #1772F6; }
  .zhihu-article hr { border: none; border-top: 1px solid #E5E7EB; margin: 22px auto; width: 100%; }
  .zhihu-article blockquote { border-left: 3px solid #D3D3D3; color: #646464; padding: 6px 14px; margin: 14px 0; background: #FAFAFA; border-radius: 0 4px 4px 0; }
  .zhihu-article blockquote p { margin: 4px 0; }
  .zhihu-article ul, .zhihu-article ol { padding-left: 24px; margin: 10px 0; }
  .zhihu-article li { margin: 5px 0; }
  .zhihu-article code { font-family: Consolas, 'SFMono-Regular', Menlo, monospace; font-size: 13px; background: #F6F6F6; color: #1F2937; padding: 2px 5px; border-radius: 4px; border: 1px solid #EFEFEF; }
  .zhihu-article .code-wrap { margin: 14px 0; border-radius: 6px; border: 1px solid #E5E7EB; background: #F6F8FA; overflow: hidden; }
  .zhihu-article .code-lang { font-size: 11px; color: #64748B; background: #EEF2F6; padding: 4px 12px; font-family: Consolas, monospace; border-bottom: 1px solid #E5E7EB; }
  .zhihu-article pre { margin: 0; padding: 12px 14px; overflow-x: auto; line-height: 1.55; }
  .zhihu-article pre code { background: transparent; border: none; padding: 0; font-size: 12.8px; color: #1E293B; }
  .zhihu-article .tbl-wrap { overflow-x: auto; margin: 14px 0; }
  .zhihu-article table { width: 100%; border-collapse: collapse; font-size: 13.8px; }
  .zhihu-article th, .zhihu-article td { border: 1px solid #E5E7EB; padding: 7px 11px; text-align: left; }
  .zhihu-article th { background: #F6F6F6; font-weight: 700; color: #121212; white-space: nowrap; }
  .zhihu-article tr:nth-child(even) td { background: #FCFCFC; }
  .zhihu-article .math-block { margin: 14px 0; padding: 10px 14px; background: #FAFBFD; border: 1px solid #ECEFF4; border-radius: 6px; text-align: center; font-family: 'Cambria Math', 'Latin Modern Math', Georgia, 'Times New Roman', serif; font-size: 16px; color: #111827; overflow-x: auto; }
  .zhihu-article .math-inline { font-family: 'Cambria Math', 'Latin Modern Math', Georgia, 'Times New Roman', serif; font-size: 15.2px; padding: 0 2px; color: #0F172A; }
  .zhihu-article .cite-pill { display: inline-block; font-family: Consolas, monospace; font-size: 11px; background: #EBF5FF; color: #1772F6; border: 1px solid #CCE4FF; border-radius: 4px; padding: 0 5px; margin: 0 2px; vertical-align: middle; line-height: 1.5; }
  .zhihu-article.hide-cites .cite-pill { display: none; }
  .math-frac { display: inline-flex; flex-direction: column; align-items: center; vertical-align: middle; margin: 0 2px; line-height: 1.1; font-size: .88em; }
  .math-frac .num { border-bottom: 1px solid currentColor; padding: 0 3px 1px; }
  .math-frac .den { padding: 1px 3px 0; }

  .meta { font-size: 11.5px; color: #6B7280; margin-top: 8px; font-family: Consolas, monospace; word-break: break-all; }
  h2.side-h2 { font-size: 13.5px; color: #111827; margin-bottom: 10px; }
  .src-item { background: #F8FAFC; border: 1px solid #E5E7EB; border-radius: 6px; padding: 9px 10px; margin-bottom: 8px; }
  .src-item.filtered { opacity: .65; background: #F9FAFB; border-style: dashed; border-color: #CBD5E1; }
  .src-tag { display: inline-block; font-size: 10px; font-weight: 700; padding: 1px 5px; border-radius: 4px; margin-left: 4px; }
  .src-tag.ok { background: #ECFDF5; color: #047857; border: 1px solid #A7F3D0; }
  .src-tag.drop { background: #FEF2F2; color: #B91C1C; border: 1px solid #FECACA; }
  .src-id { font-family: Consolas, monospace; font-size: 11px; color: #1E40AF; font-weight: 700; }
  .src-title { font-size: 12px; font-weight: 600; color: #111827; margin: 2px 0; }
  .src-snippet { font-size: 11.5px; color: #4B5563; line-height: 1.45; }
  .stat { font-size: 12px; color: #374151; line-height: 1.6; }
  .draft-list { display: flex; flex-direction: column; gap: 6px; max-height: 210px; overflow-y: auto; }
  .draft-btn { text-align: left; background: #F8FAFC; border: 1px solid #E5E7EB; border-radius: 6px; padding: 7px 9px; cursor: pointer; font-family: inherit; }
  .draft-btn:hover { background: #EFF6FF; border-color: #93C5FD; }
  .draft-name { font-family: Consolas, monospace; font-size: 10.5px; color: #1E40AF; font-weight: 700; }
  .draft-title { font-size: 11.5px; color: #1F2937; margin-top: 2px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  @media (max-width: 960px) {
    main { grid-template-columns: 1fr; }
    .viewer-grid.split { grid-template-columns: 1fr; }
    .zhihu-shell { padding: 18px 16px; }
  }
</style>
</head>
<body>
<header>
  <h1>Local_AI 双专家工作台（4060 Ti 本地推理 · SSH 隧道 · 知乎 Markdown 实时预览）</h1>
  <span class="badge" id="statusBadge">加载状态中...</span>
</header>
<main>
  <section class="card">
    <div class="modes">
      <button class="mode active-pe" id="btnPE" onclick="setMode('pe')">电力电子专家（知乎创作）</button>
      <button class="mode" id="btnNAS" onclick="setMode('nas')">NAS 运维与数据后端专家</button>
      <select id="collectionSelect" title="知识库集合">
        <option value="auto">自动匹配电力电子四库</option>
        <option value="kb_pe_fundamentals">仅基础与原理 (fundamentals)</option>
        <option value="kb_pe_datasheets">仅器件手册 (datasheets)</option>
        <option value="kb_pe_frontier">仅前沿与电能质量 (frontier)</option>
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
        <button class="stop" id="stopBtn" onclick="stopAsk()">停止生成</button>
        <button class="send" id="sendBtn" onclick="ask()">提交提问</button>
      </div>
    </div>

    <div class="status-banner" id="statusBanner"></div>

    <div class="out-section">
      <div class="out-toolbar">
        <div class="tabs" role="tablist">
          <button class="tab active" id="tabPreview" onclick="setView('preview')">知乎预览</button>
          <button class="tab" id="tabSplit" onclick="setView('split')">分栏同步</button>
          <button class="tab" id="tabRaw" onclick="setView('raw')">Markdown 源码</button>
        </div>
        <div class="actions">
          <label class="opt-chk" title="勾选后隐藏 [来源: ...] 引用标签，预览纯净知乎发布效果（不改动 .md 源码）"><input type="checkbox" id="hideCites" onchange="renderMarkdown()"> 隐藏引用标签</label>
          <input type="file" id="mdFileInput" accept=".md,.markdown,.txt" style="display:none;" onchange="importMdFile(this.files[0]); this.value='';">
          <button class="tool" onclick="document.getElementById('mdFileInput').click()" title="选择本地 .md 文件直接按知乎样式预览">导入 .md</button>
          <button class="tool" id="dlBtn" onclick="downloadMd()" title="下载为本地 .md 文件">下载 .md</button>
          <button class="tool zhihu-copy" id="copyRichBtn" onclick="copyRich()" title="复制渲染后的富文本 HTML，可直接 Ctrl+V 粘贴到知乎编辑框保留排版">复制知乎富文本</button>
          <button class="tool primary-copy" id="copyMdBtn" onclick="copyMd()" title="一键复制完整原始 Markdown 文本（含 LaTeX 公式）">一键复制 .md</button>
        </div>
      </div>
      <div class="drop-hint">
        <span id="docLabel">当前文档：尚未生成（可提交提问、从右侧加载历史草稿，或直接拖入本地 .md 文件预览）</span>
        <span>离线渲染引擎：支持标题 / 公式 / 表格 / 代码块 / 引用 / 列表</span>
      </div>
      <div class="viewer-wrap" id="dropZone">
        <div class="viewer-grid" id="viewerGrid">
          <div id="editorPane" style="display:none;">
            <div class="pane-label"><span>Markdown 源码（实时同步右侧预览）</span><span id="charCount">0 字符</span></div>
            <textarea id="mdEditor" placeholder="在此粘贴、输入或编辑 Markdown 内容..." oninput="onEditorInput()"></textarea>
          </div>
          <div id="previewPane">
            <div class="pane-label"><span>知乎阅读排版预览（720px 标准列宽 · 离线渲染）</span><span>悬停公式可查看原始 LaTeX</span></div>
            <div class="zhihu-shell">
              <article class="zhihu-article" id="zhihuPreview">
                <div class="empty-placeholder">等待提问或导入 .md 文件。生成后将在此处同步呈现接近知乎正文的排版效果。</div>
              </article>
            </div>
          </div>
        </div>
      </div>
      <details id="thinkBox" style="display:none;margin-top:10px;background:#F8FAFC;border:1px solid #E5E7EB;border-radius:6px;padding:8px 10px;">
        <summary style="cursor:pointer;font-size:12px;color:#4B5563;font-weight:600;">展开模型思考过程 (thinking)</summary>
        <pre id="thinkText" style="white-space:pre-wrap;font-size:12px;color:#4B5563;margin-top:6px;font-family:inherit;line-height:1.5;"></pre>
      </details>
      <div class="meta" id="metaInfo"></div>
    </div>
  </section>

  <aside>
    <div class="card" style="margin-bottom:14px;">
      <h2 class="side-h2">后端状态</h2>
      <div class="stat" id="sysStat">-</div>
    </div>
    <div class="card" style="margin-bottom:14px;">
      <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:8px;">
        <h2 class="side-h2" style="margin-bottom:0;">历史草稿 (.md)</h2>
        <button class="tool" style="padding:3px 8px;font-size:11px;" onclick="loadDrafts()">刷新</button>
      </div>
      <div class="draft-list" id="draftList"><div class="stat">加载中...</div></div>
    </div>
    <div class="card">
      <h2 class="side-h2">RAG 引用来源</h2>
      <div id="sources"><div class="stat">提交问题后展示检索命中的参考卡片。</div></div>
    </div>
  </aside>
</main>
<script>
let currentMode = 'pe';
let currentView = 'preview';
let rawMarkdown = '';
let currentDocName = 'zhihu_draft.md';
let activeController = null;

function escHtml(s) {
  return String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;').replace(/'/g, '&#39;');
}

// Offline LaTeX-to-Unicode/HTML converter for clean Zhihu-like preview (preserves raw LaTeX in title tooltip & .md copy)
const LATEX_SYMS = {
  'alpha':'α','beta':'β','gamma':'γ','delta':'δ','epsilon':'ε','varepsilon':'ε','zeta':'ζ','eta':'η',
  'theta':'θ','vartheta':'ϑ','iota':'ι','kappa':'κ','lambda':'λ','mu':'μ','nu':'ν','xi':'ξ',
  'pi':'π','rho':'ρ','sigma':'σ','tau':'τ','upsilon':'υ','phi':'φ','varphi':'φ','chi':'χ','psi':'ψ','omega':'ω',
  'Gamma':'Γ','Delta':'Δ','Theta':'Θ','Lambda':'Λ','Xi':'Ξ','Pi':'Π','Sigma':'Σ','Phi':'Φ','Psi':'Ψ','Omega':'Ω',
  'cdot':'·','times':'×','div':'÷','pm':'±','mp':'∓','approx':'≈','equiv':'≡','neq':'≠','ne':'≠',
  'leq':'≤','le':'≤','geq':'≥','ge':'≥','ll':'≪','gg':'≫','sim':'∼','simeq':'≃','propto':'∝',
  'infty':'∞','partial':'∂','nabla':'∇','sum':'∑','prod':'∏','int':'∫','oint':'∮',
  'to':'→','rightarrow':'→','leftarrow':'←','Rightarrow':'⇒','Leftarrow':'⇐','leftrightarrow':'↔','Leftrightarrow':'⇔',
  'in':'∈','notin':'∉','subset':'⊂','subseteq':'⊆','cup':'∪','cap':'∩','forall':'∀','exists':'∃',
  'circ':'°','degree':'°','ldots':'…','cdots':'⋯','dots':'…','quad':'  ','qquad':'    ',
  'max':'max','min':'min','sin':'sin','cos':'cos','tan':'tan','log':'log','ln':'ln','exp':'exp','lim':'lim','arg':'arg','sqrt':'√'
};

function readBalancedBrace(s, pos) {
  if (pos >= s.length || s[pos] !== '{') return null;
  let depth = 0;
  for (let i = pos; i < s.length; i++) {
    if (s[i] === '{') depth++;
    else if (s[i] === '}') {
      depth--;
      if (depth === 0) return { content: s.slice(pos + 1, i), end: i + 1 };
    }
  }
  return null;
}

function renderLatexCore(raw) {
  let s = raw.trim();
  s = s.replace(/\\left|\\right|\\big|\\Big|\\bigg|\\Bigg/g, '');
  s = s.replace(/\\[,;!]/g, ' ');
  let out = '';
  let i = 0;
  while (i < s.length) {
    if (s[i] === '\\') {
      const m = s.slice(i + 1).match(/^[A-Za-z]+/);
      if (m) {
        const cmd = m[0];
        let j = i + 1 + cmd.length;
        if (cmd === 'text' || cmd === 'mathrm' || cmd === 'mathbf' || cmd === 'mathit' || cmd === 'operatorname' || cmd === 'boldsymbol') {
          while (s[j] === ' ') j++;
          const blk = readBalancedBrace(s, j);
          if (blk) {
            out += escHtml(blk.content);
            i = blk.end;
            continue;
          }
        }
        if (cmd === 'frac' || cmd === 'dfrac' || cmd === 'tfrac') {
          while (s[j] === ' ') j++;
          const num = readBalancedBrace(s, j);
          if (num) {
            let k = num.end;
            while (s[k] === ' ') k++;
            const den = readBalancedBrace(s, k);
            if (den) {
              out += `<span class="math-frac"><span class="num">${renderLatexCore(num.content)}</span><span class="den">${renderLatexCore(den.content)}</span></span>`;
              i = den.end;
              continue;
            }
          }
        }
        if (cmd === 'sqrt') {
          while (s[j] === ' ') j++;
          const blk = readBalancedBrace(s, j);
          if (blk) {
            out += `√(${renderLatexCore(blk.content)})`;
            i = blk.end;
            continue;
          }
        }
        if (LATEX_SYMS[cmd] !== undefined) {
          out += escHtml(LATEX_SYMS[cmd]);
          i = j;
          continue;
        }
        out += escHtml(cmd);
        i = j;
        continue;
      }
      if (s[i + 1] === '%' || s[i + 1] === '_' || s[i + 1] === '{' || s[i + 1] === '}' || s[i + 1] === '$') {
        out += escHtml(s[i + 1]);
        i += 2;
        continue;
      }
      out += '\\';
      i++;
      continue;
    }
    if (s[i] === '^' || s[i] === '_') {
      const tag = s[i] === '^' ? 'sup' : 'sub';
      const blk = readBalancedBrace(s, i + 1);
      if (blk) {
        out += `<${tag}>${renderLatexCore(blk.content)}</${tag}>`;
        i = blk.end;
        continue;
      }
      if (s[i + 1] === '\\') {
        const cm = s.slice(i + 2).match(/^[A-Za-z]+/);
        if (cm) {
          const cmd = cm[0];
          const val = LATEX_SYMS[cmd] !== undefined ? LATEX_SYMS[cmd] : cmd;
          // Render ^\circ cleanly at normal baseline (e.g., 100°C)
          out += (tag === 'sup' && (cmd === 'circ' || cmd === 'degree')) ? escHtml(val) : `<${tag}>${escHtml(val)}</${tag}>`;
          i = i + 2 + cmd.length;
          continue;
        }
      }
      if (i + 1 < s.length) {
        out += `<${tag}>${escHtml(s[i + 1])}</${tag}>`;
        i += 2;
        continue;
      }
    }
    if (s[i] === '{' || s[i] === '}') { i++; continue; }
    out += escHtml(s[i]);
    i++;
  }
  return out;
}

function renderInline(text) {
  const tokens = [];
  const stash = (html) => {
    const idx = tokens.length;
    tokens.push(html);
    return `\u0000T${idx}\u0000`;
  };
  let s = text;
  // 1. Inline code first (protect $ and * inside code)
  s = s.replace(/`([^`\n]+)`/g, (_, code) => stash(`<code>${escHtml(code)}</code>`));
  // 2. Protect escaped \$ so currency signs never form fake math spans
  s = s.replace(/\\\$/g, () => stash('$'));
  // 3. Inline math $...$ (skip pure numbers and CJK prose without \text{})
  s = s.replace(/\$(?!\s)([^$\n]+?)(?<!\s)\$/g, (m, expr) => {
    const t = expr.trim();
    if (/^\d+(?:[.,]\d+)?$/.test(t)) return m;
    if (/[\u4e00-\u9fff]/.test(t) && !/\\text\s*\{/.test(t)) return m;
    return stash(`<span class="math-inline" title="${escHtml('$' + expr + '$')}">${renderLatexCore(expr)}</span>`);
  });
  // 4. Escape remaining HTML safely
  s = escHtml(s);
  // 5. Citation pills [来源: ...]
  s = s.replace(/\[来源:\s*([^\]]+)\]/g, (_, c) => stash(`<span class="cite-pill">来源: ${c}</span>`));
  // 6. Safe links (http/https only)
  s = s.replace(/\[([^\]]+)\]\((https?:\/\/[^\s)]+)\)/g, (_, label, url) => `<a href="${url}" target="_blank" rel="noopener noreferrer">${label}</a>`);
  // 7. Emphasis & strikethrough
  s = s.replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>');
  s = s.replace(/~~([^~]+)~~/g, '<del>$1</del>');
  s = s.replace(/(^|[^*])\*([^*\n]+)\*/g, '$1<em>$2</em>');
  // 8. Restore stashed tokens
  return s.replace(/\u0000T(\d+)\u0000/g, (_, i) => tokens[Number(i)]);
}

function mdToHtml(md) {
  const src = String(md || '').replace(/\r\n/g, '\n');
  if (!src.trim()) return '';

  const blocks = [];
  const stashBlock = (html) => {
    const idx = blocks.length;
    blocks.push(html);
    return `\n\u0000B${idx}\u0000\n`;
  };

  // Strip HTML comments safely (e.g. metadata header inside saved drafts)
  let work = src.replace(/<!--[\s\S]*?-->/g, '');

  // Fenced code blocks
  work = work.replace(/```([^\n`]*)\n([\s\S]*?)```/g, (_, lang, code) => {
    const label = lang.trim();
    const hdr = label ? `<div class="code-lang">${escHtml(label)}</div>` : '';
    return stashBlock(`<div class="code-wrap">${hdr}<pre><code>${escHtml(code.replace(/\n$/, ''))}</code></pre></div>`);
  });

  // Display math $$...$$ (single or multi-line)
  work = work.replace(/\$\$([\s\S]*?)\$\$/g, (_, expr) => {
    return stashBlock(`<div class="math-block" title="${escHtml('$$' + expr.trim() + '$$')}">${renderLatexCore(expr)}</div>`);
  });

  const lines = work.split('\n');
  let html = '';
  let i = 0;

  const isTableSep = (line) => /^\s*\|?\s*:?-{2,}:?\s*(\|\s*:?-{2,}:?\s*)+\|?\s*$/.test(line);
  const splitRow = (line) => line.trim().replace(/^\|/, '').replace(/\|$/, '').split('|').map(c => c.trim());

  while (i < lines.length) {
    const line = lines[i];
    const trimmed = line.trim();
    if (!trimmed) { i++; continue; }

    // Stashed block placeholder
    const bm = trimmed.match(/^\u0000B(\d+)\u0000$/);
    if (bm) { html += blocks[Number(bm[1])]; i++; continue; }

    // ATX Headings
    const hm = line.match(/^(#{1,6})\s+(.*)$/);
    if (hm) {
      const lvl = hm[1].length;
      html += `<h${lvl}>${renderInline(hm[2].trim())}</h${lvl}>`;
      i++;
      continue;
    }

    // Horizontal rule
    if (/^\s*([-*_])(\s*\1){2,}\s*$/.test(line)) {
      html += '<hr>';
      i++;
      continue;
    }

    // GFM Table
    if (line.includes('|') && i + 1 < lines.length && isTableSep(lines[i + 1])) {
      const headers = splitRow(line);
      let tbl = '<div class="tbl-wrap"><table><thead><tr>' + headers.map(h => `<th>${renderInline(h)}</th>`).join('') + '</tr></thead><tbody>';
      i += 2;
      while (i < lines.length && lines[i].trim() && lines[i].includes('|')) {
        const cols = splitRow(lines[i]);
        tbl += '<tr>' + headers.map((_, ci) => `<td>${renderInline(cols[ci] || '')}</td>`).join('') + '</tr>';
        i++;
      }
      tbl += '</tbody></table></div>';
      html += tbl;
      continue;
    }

    // Blockquote
    if (/^\s*>/.test(line)) {
      const qLines = [];
      while (i < lines.length && /^\s*>/.test(lines[i])) {
        qLines.push(lines[i].replace(/^\s*>\s?/, ''));
        i++;
      }
      html += `<blockquote>${mdToHtml(qLines.join('\n'))}</blockquote>`;
      continue;
    }

    // Unordered / Ordered lists
    const ulm = line.match(/^(\s*)[-*•]\s+(.*)$/);
    const olm = line.match(/^(\s*)\d+[.)]\s+(.*)$/);
    if (ulm || olm) {
      const isOrd = Boolean(olm);
      const tag = isOrd ? 'ol' : 'ul';
      const pat = isOrd ? /^(\s*)\d+[.)]\s+(.*)$/ : /^(\s*)[-*•]\s+(.*)$/;
      const items = [];
      while (i < lines.length) {
        const lm = lines[i].match(pat);
        if (!lm) break;
        items.push(`<li>${renderInline(lm[2])}</li>`);
        i++;
      }
      html += `<${tag}>${items.join('')}</${tag}>`;
      continue;
    }

    // Paragraph (join consecutive plain lines)
    const pLines = [];
    while (i < lines.length) {
      const cur = lines[i];
      const ct = cur.trim();
      if (!ct || /^\u0000B\d+\u0000$/.test(ct) || /^#{1,6}\s+/.test(cur) || /^\s*>/.test(cur)
          || /^\s*[-*•]\s+/.test(cur) || /^\s*\d+[.)]\s+/.test(cur) || /^\s*([-*_])(\s*\1){2,}\s*$/.test(cur)
          || (cur.includes('|') && i + 1 < lines.length && isTableSep(lines[i + 1]))) {
        break;
      }
      pLines.push(ct);
      i++;
    }
    html += `<p>${pLines.map(renderInline).join('<br>')}</p>`;
  }
  return html;
}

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

function setView(v) {
  currentView = v;
  document.getElementById('tabPreview').className = 'tab' + (v === 'preview' ? ' active' : '');
  document.getElementById('tabSplit').className = 'tab' + (v === 'split' ? ' active' : '');
  document.getElementById('tabRaw').className = 'tab' + (v === 'raw' ? ' active' : '');
  const grid = document.getElementById('viewerGrid');
  const edPane = document.getElementById('editorPane');
  const pvPane = document.getElementById('previewPane');
  grid.className = 'viewer-grid' + (v === 'split' ? ' split' : '');
  edPane.style.display = (v === 'split' || v === 'raw') ? 'block' : 'none';
  pvPane.style.display = (v === 'split' || v === 'preview') ? 'block' : 'none';
}

function setDocument(md, label, filename) {
  rawMarkdown = md || '';
  if (filename) currentDocName = filename;
  document.getElementById('mdEditor').value = rawMarkdown;
  document.getElementById('charCount').textContent = `${rawMarkdown.length} 字符`;
  if (label) document.getElementById('docLabel').textContent = `当前文档：${label}`;
  renderMarkdown();
}

function onEditorInput() {
  rawMarkdown = document.getElementById('mdEditor').value;
  document.getElementById('charCount').textContent = `${rawMarkdown.length} 字符`;
  renderMarkdown();
}

function renderMarkdown() {
  const el = document.getElementById('zhihuPreview');
  const hideCites = document.getElementById('hideCites').checked;
  el.className = 'zhihu-article' + (hideCites ? ' hide-cites' : '');
  if (!rawMarkdown.trim()) {
    el.innerHTML = '<div class="empty-placeholder">等待提问或导入 .md 文件。生成后将在此处同步呈现接近知乎正文的排版效果。</div>';
    return;
  }
  el.innerHTML = mdToHtml(rawMarkdown);
}

function showStatus(msg, kind) {
  const b = document.getElementById('statusBanner');
  if (!msg) { b.style.display = 'none'; b.textContent = ''; return; }
  b.textContent = msg;
  b.className = 'status-banner' + (kind === 'err' ? ' err' : (kind === 'warn' ? ' warn-box' : ''));
  b.style.display = 'block';
}

function flashBtn(id, tmpText) {
  const b = document.getElementById(id);
  const old = b.textContent;
  b.textContent = tmpText;
  setTimeout(() => b.textContent = old, 1600);
}

async function copyMd() {
  if (!rawMarkdown.trim()) { showStatus('暂无可复制的 Markdown 内容。', 'warn'); return; }
  try {
    await navigator.clipboard.writeText(rawMarkdown);
    flashBtn('copyMdBtn', '已复制 .md');
  } catch (e) {
    const ta = document.getElementById('mdEditor');
    ta.focus(); ta.select();
    document.execCommand('copy');
    flashBtn('copyMdBtn', '已复制 .md');
  }
}

async function copyRich() {
  if (!rawMarkdown.trim()) { showStatus('暂无可复制的内容。', 'warn'); return; }
  const hideCites = document.getElementById('hideCites').checked;
  const clone = document.getElementById('zhihuPreview').cloneNode(true);
  if (hideCites) clone.querySelectorAll('.cite-pill').forEach(n => n.remove());
  const htmlPayload = `<div>${clone.innerHTML}</div>`;
  const textPayload = clone.innerText || rawMarkdown;
  try {
    if (window.ClipboardItem && navigator.clipboard && navigator.clipboard.write) {
      await navigator.clipboard.write([
        new ClipboardItem({
          'text/html': new Blob([htmlPayload], { type: 'text/html' }),
          'text/plain': new Blob([textPayload], { type: 'text/plain' }),
        })
      ]);
      flashBtn('copyRichBtn', '已复制富文本');
      return;
    }
  } catch (_) {}
  await navigator.clipboard.writeText(rawMarkdown);
  flashBtn('copyRichBtn', '已降级复制纯文本');
}

function downloadMd() {
  if (!rawMarkdown.trim()) { showStatus('暂无可下载的内容。', 'warn'); return; }
  const blob = new Blob([rawMarkdown], { type: 'text/markdown;charset=utf-8' });
  const a = document.createElement('a');
  a.href = URL.createObjectURL(blob);
  a.download = currentDocName || 'zhihu_draft.md';
  document.body.appendChild(a);
  a.click();
  setTimeout(() => { URL.revokeObjectURL(a.href); a.remove(); }, 200);
}

function importMdFile(file) {
  if (!file) return;
  const reader = new FileReader();
  reader.onload = () => {
    setDocument(String(reader.result || ''), `本地文件 ${file.name}`, file.name);
    showStatus('', '');
    if (currentView === 'raw') setView('split');
  };
  reader.readAsText(file, 'utf-8');
}

// Drag & drop .md directly onto viewer
const dz = document.getElementById('dropZone');
dz.addEventListener('dragover', (e) => { e.preventDefault(); dz.classList.add('drag-over'); });
dz.addEventListener('dragleave', () => dz.classList.remove('drag-over'));
dz.addEventListener('drop', (e) => {
  e.preventDefault();
  dz.classList.remove('drag-over');
  if (e.dataTransfer && e.dataTransfer.files && e.dataTransfer.files.length > 0) {
    importMdFile(e.dataTransfer.files[0]);
  }
});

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

async function loadDrafts() {
  const box = document.getElementById('draftList');
  try {
    const r = await fetch('/api/drafts');
    const d = await r.json();
    if (!d.drafts || !d.drafts.length) {
      box.innerHTML = '<div class="stat">暂无历史草稿</div>';
      return;
    }
    box.innerHTML = d.drafts.map(x => `<button class="draft-btn" onclick="openDraft('${encodeURIComponent(x.name)}')"><div class="draft-name">${escHtml(x.name)}</div><div class="draft-title" title="${escHtml(x.title)}">${escHtml(x.title)}</div></button>`).join('');
  } catch (e) {
    box.innerHTML = '<div class="stat">读取草稿失败</div>';
  }
}

async function openDraft(encName) {
  try {
    const r = await fetch('/api/draft?name=' + encName);
    const d = await r.json();
    if (d.error) { showStatus('打开草稿失败: ' + d.error, 'err'); return; }
    setDocument(d.content, `历史草稿 ~/local_ai/drafts/${d.name}`, d.name);
    document.getElementById('metaInfo').textContent = `loaded=~/local_ai/drafts/${d.name} | chars=${d.content.length}`;
    showStatus('', '');
  } catch (e) {
    showStatus('打开草稿失败: ' + e, 'err');
  }
}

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
  document.getElementById('thinkBox').style.display = 'none';
  document.getElementById('metaInfo').textContent = '';
  showStatus('检索 RAG 并推理中（0s，无 token 上限，后端超时熔断 300s）...', 'info');
  const controller = new AbortController();
  activeController = controller;
  const tStart = Date.now();
  const timer = setInterval(() => {
    const sec = Math.floor((Date.now() - tStart) / 1000);
    showStatus(`检索 RAG 并推理中（已等待 ${sec}s，可随时点击「停止生成」中断，后端熔断 300s）...`, 'info');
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
    if (d.error) { showStatus('错误: ' + d.error, 'err'); return; }
    if (d.answer) {
      const fname = d.saved_path ? d.saved_path.split('/').pop() : `zhihu_${d.mode}.md`;
      setDocument(d.answer, `${d.model} 实时生成（已保存至 ${d.saved_path || '本地'}）`, fname);
      if (d.low_confidence) {
        showStatus(`低置信度保护已触发：知识库最高相似度 ${d.top_dense ?? '-'} < 门禁阈值 ${d.min_dense ?? '-'}，已自动拦截 ${d.filtered_count ?? 0} 张无关参考卡，避免强行拼凑胡编。\n以下输出仅为保守通用框架（不可作为产品设计定案），请先将对应厂商手册/标准 PDF 投入 inbox/ 后再生成正式文档。`, 'warn');
      } else if (d.filtered_count > 0) {
        showStatus(`相关性过滤已生效：保留 ${d.accepted_count} 张达标卡片（≥${d.min_dense}），自动拦截 ${d.filtered_count} 张低相关卡片以减少噪音干扰。`, 'info');
      } else {
        showStatus('', '');
      }
      loadDrafts();
    } else if (d.thinking) {
      showStatus('提示：模型仅输出了思考过程（未产出最终正文）。可展开下方查看思考草稿，或取消勾选「开启深度思考」后重试。', 'warn');
    } else {
      showStatus('提示：模型返回空内容，请重试或检查后端日志。', 'warn');
    }
    if (d.thinking) {
      document.getElementById('thinkText').textContent = d.thinking;
      document.getElementById('thinkBox').style.display = 'block';
    }
    const saved = d.saved_path ? ` | saved=${d.saved_path}` : '';
    const ctx = d.num_ctx ? ` | ctx=${d.num_ctx}` : '';
    const gate = (d.top_dense !== undefined) ? ` | top_dense=${d.top_dense} (kept ${d.accepted_count}/${(d.accepted_count||0)+(d.filtered_count||0)}, >=${d.min_dense})` : '';
    const toks = d.eval_count ? ` | tokens=${d.eval_count} (${d.done_reason || ''})` : '';
    document.getElementById('metaInfo').textContent = `model=${d.model} | mode=${d.mode} | latency=${d.latency_s}s${ctx}${gate}${toks}${saved}`;
    const srcEl = document.getElementById('sources');
    srcEl.innerHTML = d.sources.map(s => {
      const ok = s.accepted !== false;
      const tag = ok ? `<span class="src-tag ok">已采纳</span>` : `<span class="src-tag drop">已拦截</span>`;
      return `<div class="src-item${ok ? '' : ' filtered'}"><div class="src-id">${escHtml(s.chunk_id)} (dense=${escHtml(s.dense_score)})${tag}</div><div class="src-title">${escHtml(s.title)}</div><div class="src-snippet">${escHtml(s.snippet)}</div></div>`;
    }).join('') || '<div class="stat">无命中参考资料</div>';
  } catch (e) {
    clearInterval(timer);
    if (e && e.name === 'AbortError') {
      showStatus('已手动停止生成。可根据需要修改提示词或取消勾选「开启深度思考」后重新提交。', 'warn');
    } else {
      showStatus('请求失败: ' + e + '\n请确认 start_workbench.ps1 窗口仍处于打开状态（关闭窗口后 WSL2 会休眠释放资源）。', 'err');
    }
  } finally {
    clearInterval(timer);
    activeController = null;
    stopBtn.style.display = 'none';
    btn.disabled = false;
  }
}

loadStatus();
loadDrafts();
</script>
</body>
</html>
"""


class WorkbenchState:
    def __init__(self, store_dir: Path, embed_dir: str, releases_file: Path, drafts_dir: Path | None = None):
        self.retriever = HybridRetriever(store_dir, embed_dir)
        self.releases_file = releases_file
        self.drafts_dir = (drafts_dir or (Path.home() / "local_ai" / "drafts")).resolve()

    def status(self) -> dict:
        rel = {}
        if self.releases_file.exists():
            rel = json.loads(self.releases_file.read_text(encoding="utf-8"))
        cols = {k: v["N"] for k, v in self.retriever.cols.items()}
        return {"release": rel, "collections": cols}

    def list_drafts(self, limit: int = 30) -> list[dict]:
        if not self.drafts_dir.exists():
            return []
        files = sorted(
            (p for p in self.drafts_dir.iterdir() if p.is_file() and SAFE_DRAFT_NAME.match(p.name)),
            key=lambda p: p.stat().st_mtime,
            reverse=True,
        )[:limit]
        items = []
        for p in files:
            title = p.name
            try:
                for line in p.read_text(encoding="utf-8", errors="ignore").splitlines():
                    t = line.strip()
                    if t.startswith("# ") and not t.startswith("# 提问") and not t.startswith("# 生成正文"):
                        title = t[2:].strip()
                        break
                    if t and not t.startswith("<!--") and t != "# 提问":
                        title = t[:42]
                        break
            except Exception:
                pass
            items.append({"name": p.name, "title": title, "size": p.stat().st_size})
        return items

    def read_draft(self, name: str) -> str:
        if not name or not SAFE_DRAFT_NAME.match(name):
            raise ValueError("invalid draft filename")
        target = (self.drafts_dir / name).resolve()
        if target.parent != self.drafts_dir or not target.is_file():
            raise FileNotFoundError("draft not found")
        return target.read_text(encoding="utf-8")

    def query(self, mode: str, collection: str, model: str, question: str, think: bool) -> dict:
        # Auto-heal: wake Ollama if WSL2 stopped it
        try:
            urllib.request.build_opener(urllib.request.ProxyHandler({})).open("http://127.0.0.1:11434/api/version", timeout=2).read()
        except Exception:
            subprocess.run(["sudo", "systemctl", "start", "ollama"], check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            time.sleep(2)
        if mode == "nas":
            cols = ["kb_nas_ops"]
            min_dense = 0.50
        else:
            if collection in ("kb_pe_fundamentals", "kb_pe_datasheets", "kb_pe_frontier", "kb_pe_sim_code"):
                cols = [collection]
            else:
                cols = ["kb_pe_fundamentals", "kb_pe_datasheets", "kb_pe_frontier", "kb_pe_sim_code"]
            min_dense = 0.55

        hits = []
        per_k = 6 if cols == ["kb_pe_datasheets"] else (4 if len(cols) == 1 else 2)
        for c in cols:
            if c in self.retriever.cols:
                for item in self.retriever.search(c, question, top_k=per_k):
                    item["collection"] = c
                    hits.append(item)
        # Keep RRF order for explicit datasheet lookup (exact part-number BM25 matters most!)
        if cols != ["kb_pe_datasheets"]:
            hits.sort(key=lambda x: x["dense_score"], reverse=True)
        hits = hits[: (6 if cols == ["kb_pe_datasheets"] else 4)]

        # RAG relevance gate: NEVER force-feed unrelated cards (prevents "Frankenstein stitching").
        # Cross-lingual English datasheets also accept strong exact BM25 hits (e.g., part numbers like T2481N28TOF).
        def _is_accepted(h: dict) -> bool:
            if float(h["dense_score"]) >= min_dense:
                return True
            if h.get("collection") == "kb_pe_datasheets" and float(h.get("bm25_score", 0.0)) >= 12.0:
                return True
            return False

        top_dense = round(max((float(h["dense_score"]) for h in hits), default=0.0), 4)
        accepted_hits = [h for h in hits if _is_accepted(h)]
        filtered_hits = [h for h in hits if not _is_accepted(h)]
        low_confidence = len(accepted_hits) == 0

        if mode == "nas":
            if low_confidence:
                sys_prompt = (
                    "你是 UGREEN NAS (UGOS Pro) 运维专家。当前本地知识库**未检索到直接相关的运维手册**。\n"
                    "1. 开头必须明确提示「当前知识库未覆盖此具体问题，以下仅提供通用只读排查思路」；\n"
                    "2. 仅给出只读排查命令，禁止编造专有配置路径或参数，涉及变更/sudo/删除必须提醒人工确认（HITL）。"
                )
                user_prompt = f"问题：{question}"
            else:
                sys_prompt = (
                    "你是 UGREEN NAS (UGOS Pro) 运维与数据后端专家。严格依据下方已通过相关性检查的参考资料给出精准排查步骤与只读命令；"
                    "涉及 sudo、修改配置或删除数据的命令必须标注风险与回滚方式，并提醒人工确认执行（HITL）。"
                    "结尾标注引用来源 [来源: ...]。"
                )
                ctx = "\n\n".join(f"[文档: {h['title']} | 来源: {h['chunk_id']}]\n{h['text']}" for h in accepted_hits)
                user_prompt = f"参考资料：\n{ctx}\n\n问题：{question}"
        else:
            if low_confidence:
                sys_prompt = (
                    "你是严谨的电力电子与工业电能质量工程专家。当前本地知识库**未检索到与本问题直接相关的权威资料**（已自动拦截全部低相似度无关卡片，禁止张冠李戴）。\n"
                    "1. 开头必须明确声明：「当前本地知识库未覆盖该主题，以下仅提供通用工程框架与待核查清单，禁止作为产品设计定案或正式技术说明书。」\n"
                    "2. 严格禁止将无关拓扑或器件强行套用进本问题；若不确定某缩略词定义、拓扑或标准号，必须明确写「需补充厂商手册/标准资料核实」，严禁编造型号、额定参数或标准条文；\n"
                    "3. 结尾列出建议用户投递进 `inbox/` 的资料清单。"
                )
                user_prompt = f"问题：{question}"
            else:
                sys_prompt = (
                    "你是专注电力电子基础、前沿拓扑、工业电能质量与仿真/嵌入式编程的硬核技术专家。"
                    "优先依据下方参考资料回答并标注 [来源: ...]；公式使用规范 LaTeX；"
                    "若资料仅覆盖部分内容，请严格区分「资料明确结论」与「通用工程共识」，严禁强行套用无关拓扑或编造器件型号与参数。"
                )
                ctx = "\n\n".join(f"[文档: {h['title']} | 来源: {h['chunk_id']}]\n{h['text']}" for h in accepted_hits)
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
            self.drafts_dir.mkdir(parents=True, exist_ok=True)
            ts = dt.datetime.now().strftime("%Y%m%d_%H%M%S")
            fp = self.drafts_dir / f"{ts}_{mode}.md"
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
                "dense_score": round(float(h["dense_score"]), 4),
                "bm25_score": round(float(h.get("bm25_score", 0.0)), 2),
                "accepted": _is_accepted(h),
                "snippet": h["text"][:160].replace("\n", " "),
            }
            for h in hits
        ]
        return {
            "answer": ans,
            "thinking": thinking,
            "sources": sources,
            "low_confidence": low_confidence,
            "top_dense": top_dense,
            "min_dense": min_dense,
            "accepted_count": len(accepted_hits),
            "filtered_count": len(filtered_hits),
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
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        if path in ("/", "/index.html"):
            raw = HTML_PAGE.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)
        elif path == "/api/status":
            self._send_json(200, STATE.status())
        elif path == "/api/drafts":
            self._send_json(200, {"drafts": STATE.list_drafts()})
        elif path == "/api/draft":
            qs = urllib.parse.parse_qs(parsed.query)
            name = (qs.get("name") or [""])[0]
            try:
                content = STATE.read_draft(name)
                self._send_json(200, {"name": name, "content": content})
            except ValueError as exc:
                self._send_json(400, {"error": str(exc)})
            except FileNotFoundError as exc:
                self._send_json(404, {"error": str(exc)})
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
    parser.add_argument("--drafts-dir", default=str(Path.home() / "local_ai" / "drafts"))
    args = parser.parse_args()

    STATE = WorkbenchState(Path(args.store_dir), args.embed_dir, Path(args.releases_file), Path(args.drafts_dir))
    srv = ThreadingHTTPServer((args.host, args.port), Handler)
    print(f"WORKBENCH_READY http://{args.host}:{args.port}", flush=True)
    srv.serve_forever()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
