"""Generate 7 clean SVG/HTML engineering diagrams and render them to 2x PNG via headless Chrome."""

from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parent
SRC_DIR = ROOT / "src"
OUT_DIR = ROOT
SRC_DIR.mkdir(parents=True, exist_ok=True)
OUT_DIR.mkdir(parents=True, exist_ok=True)

CHROME_CANDIDATES = [
    Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
    Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
    Path(r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"),
]

def find_browser() -> Path:
    for p in CHROME_CANDIDATES:
        if p.exists():
            return p
    raise FileNotFoundError("Neither Chrome nor Edge found.")

BASE_CSS = """
* { box-sizing: border-box; margin: 0; padding: 0; }
html, body {
  background: #FFFFFF;
  font-family: 'Microsoft YaHei UI', 'Microsoft YaHei', sans-serif;
  color: #1F2937;
  overflow: hidden;
}
.canvas {
  width: 960px;
  padding: 20px 24px 18px 24px;
  background: #FFFFFF;
  border: 1px solid #E5E7EB;
}
.title {
  font-size: 16px;
  font-weight: 700;
  color: #111827;
  letter-spacing: 0.2px;
  margin-bottom: 4px;
}
.subtitle {
  font-size: 11px;
  color: #6B7280;
  margin-bottom: 14px;
}
.mono {
  font-family: 'Consolas', 'Courier New', monospace;
}
svg { display: block; width: 100%; }
"""

def wrap_html(title: str, subtitle: str, svg_body: str, width: int, height: int) -> str:
    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<style>{BASE_CSS}
.canvas {{ width: {width}px; height: {height}px; }}
</style>
</head>
<body>
<div class="canvas">
  <div class="title">{title}</div>
  <div class="subtitle">{subtitle}</div>
  {svg_body}
</div>
</body>
</html>
"""

SVG_DEFS = """
<defs>
  <marker id="arr" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6.5" markerHeight="6.5" orient="auto-start-reverse">
    <path d="M 0 1 L 10 5 L 0 9 z" fill="#374151"/>
  </marker>
  <marker id="arrBlue" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6.5" markerHeight="6.5" orient="auto-start-reverse">
    <path d="M 0 1 L 10 5 L 0 9 z" fill="#2563EB"/>
  </marker>
  <marker id="arrGreen" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6.5" markerHeight="6.5" orient="auto-start-reverse">
    <path d="M 0 1 L 10 5 L 0 9 z" fill="#059669"/>
  </marker>
  <marker id="arrAmber" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6.5" markerHeight="6.5" orient="auto-start-reverse">
    <path d="M 0 1 L 10 5 L 0 9 z" fill="#D97706"/>
  </marker>
  <marker id="arrRed" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6.5" markerHeight="6.5" orient="auto-start-reverse">
    <path d="M 0 1 L 10 5 L 0 9 z" fill="#DC2626"/>
  </marker>
</defs>
"""

def d01_three_node() -> tuple[str, int, int]:
    w, h = 960, 470
    svg = f"""
<svg viewBox="0 0 912 390" xmlns="http://www.w3.org/2000/svg">
  {SVG_DEFS}
  <!-- Tailscale Network Zone -->
  <rect x="8" y="8" width="896" height="374" rx="10" fill="#F8FAFC" stroke="#CBD5E1" stroke-width="1.5" stroke-dasharray="6,4"/>
  <rect x="24" y="0" width="290" height="20" rx="4" fill="#FFFFFF" stroke="#CBD5E1" stroke-width="1"/>
  <text x="169" y="14" text-anchor="middle" font-size="10.5" font-weight="700" fill="#334155">私有加密边界：LAN / Tailscale (autogroup:member)</text>

  <!-- Blocked shared badge -->
  <rect x="652" y="0" width="236" height="20" rx="4" fill="#FEF2F2" stroke="#FCA5A5" stroke-width="1"/>
  <text x="770" y="14" text-anchor="middle" font-size="10" font-weight="700" fill="#991B1B">外部共享 autogroup:shared 已阻断</text>

  <!-- Office Laptop -->
  <rect x="28" y="102" width="208" height="176" rx="8" fill="#FFFFFF" stroke="#374151" stroke-width="1.8"/>
  <rect x="28" y="102" width="208" height="32" rx="8" fill="#111827"/>
  <rect x="28" y="122" width="208" height="12" fill="#111827"/>
  <text x="132" y="123" text-anchor="middle" font-size="12.5" font-weight="700" fill="#FFFFFF">办公笔记本（控制端）</text>
  <text x="44" y="156" font-size="11" fill="#374151">• 便携低功耗 Windows 终端</text>
  <text x="44" y="176" font-size="11" fill="#374151">• 不承担推理或训练算力</text>
  <rect x="42" y="192" width="180" height="30" rx="5" fill="#F3F4F6" stroke="#D1D5DB"/>
  <text x="132" y="211" text-anchor="middle" font-size="10.5" class="mono" fill="#111827">SSH / VS Code Remote-SSH</text>
  <rect x="42" y="230" width="180" height="30" rx="5" fill="#EFF6FF" stroke="#BFDBFE"/>
  <text x="132" y="249" text-anchor="middle" font-size="10.5" class="mono" fill="#1E40AF">127.0.0.1:11435 API 隧道</text>

  <!-- UGREEN NAS -->
  <rect x="366" y="42" width="250" height="296" rx="8" fill="#FFFFFF" stroke="#059669" stroke-width="1.8"/>
  <rect x="366" y="42" width="250" height="32" rx="8" fill="#065F46"/>
  <rect x="366" y="62" width="250" height="12" fill="#065F46"/>
  <text x="491" y="63" text-anchor="middle" font-size="12.5" font-weight="700" fill="#FFFFFF">UGREEN NAS (7×24 数据与调度)</text>
  <text x="382" y="92" font-size="10" fill="#4B5563">DXP4800 · 4 vCPU · 7.5 GiB RAM · 3.6 TB</text>

  <rect x="380" y="102" width="222" height="148" rx="6" fill="#F0FDF4" stroke="#BBF7D0"/>
  <text x="392" y="120" font-size="10.5" font-weight="700" class="mono" fill="#065F46">/volume1/local_ai_data</text>
  <text x="392" y="139" font-size="10.5" fill="#1F2937">• <tspan class="mono" font-weight="700">raw/</tspan>      原始抓取语料 + SQLite</text>
  <text x="392" y="159" font-size="10.5" fill="#1F2937">• <tspan class="mono" font-weight="700">cleaned/</tspan>  去重清洗文本 (RAG 源)</text>
  <text x="392" y="179" font-size="10.5" fill="#1F2937">• <tspan class="mono" font-weight="700">datasets/</tspan> dataset_vN + eval_set</text>
  <text x="392" y="199" font-size="10.5" fill="#1F2937">• <tspan class="mono" font-weight="700">artifacts/</tspan> LoRA / GGUF / 报告冷备</text>
  <rect x="390" y="212" width="202" height="28" rx="4" fill="#FFFBEB" stroke="#FCD34D"/>
  <text x="491" y="230" text-anchor="middle" font-size="9.8" fill="#92400E">专用低权限 SMB 账号（与私人文件隔离）</text>

  <rect x="380" y="262" width="222" height="60" rx="6" fill="#F3F4F6" stroke="#D1D5DB"/>
  <text x="491" y="282" text-anchor="middle" font-size="10.5" font-weight="700" fill="#111827">Ubuntu KVM VM（2 vCPU / 2 GiB）</text>
  <text x="491" y="300" text-anchor="middle" font-size="9.8" fill="#374151">Python 3.12 · httpx · trafilatura · cron</text>
  <text x="491" y="314" text-anchor="middle" font-size="9.5" fill="#6B7280">轻量采集调度（禁跑重型浏览器爬虫）</text>

  <!-- GPU Host -->
  <rect x="678" y="42" width="210" height="296" rx="8" fill="#FFFFFF" stroke="#2563EB" stroke-width="1.8"/>
  <rect x="678" y="42" width="210" height="32" rx="8" fill="#1E3A8A"/>
  <rect x="678" y="62" width="210" height="12" fill="#1E3A8A"/>
  <text x="783" y="63" text-anchor="middle" font-size="12.5" font-weight="700" fill="#FFFFFF">4060 Ti 主机（算力节点）</text>
  <text x="692" y="92" font-size="10" fill="#4B5563">i7-14700KF · 16GB RAM · 8GB VRAM</text>

  <rect x="690" y="102" width="186" height="220" rx="6" fill="#EFF6FF" stroke="#BFDBFE"/>
  <text x="702" y="120" font-size="10.2" font-weight="700" class="mono" fill="#1E40AF">D:\\WSL\\Ubuntu (24.04)</text>
  <text x="702" y="137" font-size="9.5" fill="#4B5563">10GB RAM 上限 · 12GB D盘 Swap</text>

  <rect x="702" y="148" width="162" height="34" rx="4" fill="#FFFFFF" stroke="#93C5FD"/>
  <text x="783" y="169" text-anchor="middle" font-size="10.2" font-weight="700" fill="#111827">Ollama v0.40.25 (11434)</text>

  <rect x="702" y="190" width="162" height="34" rx="4" fill="#FFFFFF" stroke="#93C5FD"/>
  <text x="783" y="211" text-anchor="middle" font-size="10.2" fill="#111827">qwen3.5:4b / qwen3:8b</text>

  <rect x="702" y="232" width="162" height="36" rx="4" fill="#FFFFFF" stroke="#93C5FD"/>
  <text x="783" y="248" text-anchor="middle" font-size="10" font-weight="700" fill="#111827">本地 SSD 缓存 (active_data)</text>
  <text x="783" y="262" text-anchor="middle" font-size="9.2" fill="#6B7280">RAG 向量库 · QLoRA 训练</text>

  <rect x="702" y="276" width="162" height="34" rx="4" fill="#F3F4F6" stroke="#D1D5DB"/>
  <text x="783" y="297" text-anchor="middle" font-size="10" class="mono" fill="#111827">torch 2.16+cu132 / uv</text>

  <!-- Arrows: Laptop -> NAS -->
  <path d="M 236 162 L 364 162" fill="none" stroke="#374151" stroke-width="1.6" marker-end="url(#arr)"/>
  <rect x="255" y="140" width="90" height="17" rx="3" fill="#FFFFFF" stroke="#E5E7EB"/>
  <text x="300" y="152" text-anchor="middle" font-size="9.5" fill="#374151">SSH 密钥管理</text>

  <!-- Arrows: Laptop -> GPU Host (routed below NAS) -->
  <path d="M 236 245 L 288 245 L 288 358 L 783 358 L 783 340" fill="none" stroke="#2563EB" stroke-width="1.8" marker-end="url(#arrBlue)"/>
  <rect x="422" y="346" width="248" height="22" rx="4" fill="#EFF6FF" stroke="#BFDBFE"/>
  <text x="546" y="361" text-anchor="middle" font-size="9.8" font-weight="700" fill="#1E40AF">SSH 密钥 / 端口转发 11435→11434（禁用密码）</text>

  <!-- Arrows: NAS <-> GPU Host -->
  <path d="M 616 170 L 676 170" fill="none" stroke="#059669" stroke-width="1.7" marker-end="url(#arrGreen)"/>
  <text x="646" y="162" text-anchor="middle" font-size="9.2" font-weight="700" fill="#065F46">拉取同步</text>

  <path d="M 676 218 L 616 218" fill="none" stroke="#D97706" stroke-width="1.7" stroke-dasharray="5,3" marker-end="url(#arrAmber)"/>
  <text x="646" y="210" text-anchor="middle" font-size="9.2" font-weight="700" fill="#92400E">产物回传</text>

  <!-- Warning badge between NAS and GPU Host -->
  <rect x="620" y="246" width="54" height="36" rx="4" fill="#FEF2F2" stroke="#FCA5A5"/>
  <text x="647" y="261" text-anchor="middle" font-size="8.6" font-weight="700" fill="#991B1B">禁直接读</text>
  <text x="647" y="274" text-anchor="middle" font-size="8.6" font-weight="700" fill="#991B1B">SMB训练</text>
</svg>
"""
    return wrap_html(
        "图 1 · 三节点整体架构与数据流",
        "办公笔记本负责控制调度，UGREEN NAS 负责 7×24 采集归档，RTX 4060 Ti 主机负责本地 SSD 推理与微调",
        svg, w, h
    ), w, h


def d02_dual_domain() -> tuple[str, int, int]:
    w, h = 960, 430
    svg = f"""
<svg viewBox="0 0 912 350" xmlns="http://www.w3.org/2000/svg">
  {SVG_DEFS}
  <!-- Top Base Model -->
  <rect x="296" y="10" width="320" height="58" rx="8" fill="#111827"/>
  <text x="456" y="34" text-anchor="middle" font-size="13" font-weight="700" fill="#FFFFFF">共享基座模型（Single Base Model）</text>
  <text x="456" y="54" text-anchor="middle" font-size="10.5" class="mono" fill="#D1D5DB">qwen3.5:4b (主力长上下文) / qwen3:8b (对照)</text>

  <!-- Split Connectors -->
  <path d="M 380 68 L 380 90 L 222 90 L 222 108" fill="none" stroke="#374151" stroke-width="1.6" marker-end="url(#arr)"/>
  <path d="M 532 68 L 532 90 L 690 90 L 690 108" fill="none" stroke="#374151" stroke-width="1.6" marker-end="url(#arr)"/>

  <!-- Separation Line -->
  <line x1="456" y1="98" x2="456" y2="338" stroke="#CBD5E1" stroke-width="1.5" stroke-dasharray="5,4"/>
  <rect x="424" y="198" width="64" height="24" rx="12" fill="#F3F4F6" stroke="#9CA3AF"/>
  <text x="456" y="214" text-anchor="middle" font-size="9.5" font-weight="700" fill="#374151">物理隔离</text>

  <!-- Domain A -->
  <rect x="16" y="110" width="412" height="224" rx="8" fill="#F8FAFC" stroke="#2563EB" stroke-width="1.6"/>
  <rect x="16" y="110" width="412" height="30" rx="8" fill="#1E40AF"/>
  <rect x="16" y="128" width="412" height="12" fill="#1E40AF"/>
  <text x="222" y="130" text-anchor="middle" font-size="11.6" font-weight="700" fill="#FFFFFF">业务域 A · 电力电子基础/前沿与仿真编程专家</text>

  <!-- Domain A RAG -->
  <rect x="30" y="152" width="186" height="114" rx="6" fill="#FFFFFF" stroke="#93C5FD"/>
  <text x="123" y="170" text-anchor="middle" font-size="10.8" font-weight="700" fill="#1E40AF">知识层：三库 RAG（保事实）</text>
  <text x="40" y="189" font-size="9.5" fill="#1F2937">• <tspan class="mono">kb_pe_fundamentals</tspan></text>
  <text x="48" y="202" font-size="8.9" fill="#6B7280">拓扑 / 磁件 / 环路 / SiC·GaN</text>
  <text x="40" y="218" font-size="9.5" fill="#1F2937">• <tspan class="mono">kb_pe_frontier</tspan></text>
  <text x="48" y="231" font-size="8.9" fill="#6B7280">arXiv LLC/DAB/SST/48V/PINN</text>
  <text x="40" y="247" font-size="9.5" fill="#1F2937">• <tspan class="mono">kb_pe_sim_code</tspan></text>
  <text x="48" y="260" font-size="8.9" fill="#6B7280">PLECS / LTspice / Python / C2000</text>

  <!-- Domain A LoRA -->
  <rect x="228" y="152" width="186" height="114" rx="6" fill="#FFFFFF" stroke="#93C5FD"/>
  <text x="321" y="170" text-anchor="middle" font-size="11" font-weight="700" fill="#1E40AF">能力层：QLoRA（保写作风格）</text>
  <text x="240" y="191" font-size="9.8" fill="#1F2937">• <tspan class="mono">adapter_zhihu_writer</tspan></text>
  <text x="240" y="210" font-size="9.6" fill="#374151">• 仅用清洗后的高质量范例微调</text>
  <text x="240" y="228" font-size="9.6" fill="#374151">• 学习结构、LaTeX 排版与术语</text>
  <text x="240" y="246" font-size="9.6" fill="#374151">• 约 30–150 MB，独立按需挂载</text>

  <!-- Domain A Output -->
  <rect x="30" y="278" width="384" height="42" rx="6" fill="#EFF6FF" stroke="#BFDBFE"/>
  <text x="222" y="296" text-anchor="middle" font-size="10.5" font-weight="700" fill="#1E3A8A">输出：知乎硬核技术回答 / 仿真与代码解读草稿</text>
  <text x="222" y="311" text-anchor="middle" font-size="9.2" fill="#991B1B">红线：禁止将 NAS 抓取的原始网页直接裸喂微调（防灾难性遗忘）</text>

  <!-- Domain B -->
  <rect x="484" y="110" width="412" height="224" rx="8" fill="#F8FAFC" stroke="#059669" stroke-width="1.6"/>
  <rect x="484" y="110" width="412" height="30" rx="8" fill="#065F46"/>
  <rect x="484" y="128" width="412" height="12" fill="#065F46"/>
  <text x="690" y="130" text-anchor="middle" font-size="12" font-weight="700" fill="#FFFFFF">业务域 B · UGREEN NAS 运维与管理助手</text>

  <!-- Domain B RAG -->
  <rect x="498" y="152" width="186" height="114" rx="6" fill="#FFFFFF" stroke="#86EFAC"/>
  <text x="591" y="170" text-anchor="middle" font-size="11" font-weight="700" fill="#065F46">专属知识库：kb_nas_ops</text>
  <text x="510" y="191" font-size="9.6" fill="#1F2937">• 脱敏 <tspan class="mono">NAS_CHANGELOG.md</tspan></text>
  <text x="510" y="210" font-size="9.6" fill="#1F2937">• OneNote NAS 运维手册</text>
  <text x="510" y="229" font-size="9.6" fill="#1F2937">• UGOS Pro 专属坑位库</text>
  <text x="510" y="246" font-size="9" class="mono" fill="#6B7280">qemu:///system · StrictModes</text>

  <!-- Domain B HITL -->
  <rect x="696" y="152" width="186" height="114" rx="6" fill="#FFFBEB" stroke="#FCD34D"/>
  <text x="789" y="170" text-anchor="middle" font-size="11" font-weight="700" fill="#92400E">安全闸门：HITL 人工确认</text>
  <text x="708" y="191" font-size="9.6" fill="#1F2937">1. 只读排查建议（可直接执行）</text>
  <text x="708" y="210" font-size="9.6" fill="#1F2937">2. 变更 / <tspan class="mono">sudo</tspan> / 删除命令草拟</text>
  <text x="708" y="229" font-size="9.6" fill="#991B1B" font-weight="700">3. 必须人工审阅确认后运行</text>
  <text x="708" y="247" font-size="9.1" fill="#6B7280">可选：adapter_nas_ops 格式化</text>

  <!-- Domain B Output -->
  <rect x="498" y="278" width="384" height="42" rx="6" fill="#ECFDF5" stroke="#A7F3D0"/>
  <text x="690" y="296" text-anchor="middle" font-size="10.5" font-weight="700" fill="#065F46">输出：精准 UGOS Pro 诊断步骤 + 可回滚命令清单</text>
  <text x="690" y="311" text-anchor="middle" font-size="9.2" fill="#991B1B">红线：不赋予 4B/8B 本地模型自主修改或提权执行权限</text>
</svg>
"""
    return wrap_html(
        "图 2 · 双业务解耦与「RAG + QLoRA」分层架构",
        "共用基座节省 8GB 显存与 D 盘空间；通过独立知识库集合与轻量 Adapter 实现事实可溯源与运维安全隔离",
        svg, w, h
    ), w, h


def d03_roadmap() -> tuple[str, int, int]:
    w, h = 960, 260
    steps = [
        ("Day 0", "立项与架构", "可行性评估\nOneNote建库", "done"),
        ("Day 1", "远程与GPU", "SSH加固 · WSL迁D盘\ntorch CUDA验证", "done"),
        ("Day 2", "推理与基准", "Ollama 0.40 · 4B/8B\n速度与幻觉摸底", "done"),
        ("Day 3", "数据与隔离", "NAS存储 · arXiv抓取\nSQLite去重+评估集", "done"),
        ("Day 4", "RAG+QLoRA", "四库RAG + 1.7B微调\n四组对照验证闭环", "done"),
        ("Day 5", "自动化闭环", "过滤剪枝 · 83.3%门禁\n晋升与回滚实测", "done"),
        ("Day 6+", "长期演进", "投递/质检/工作台\n已上线 · 持续迭代", "done"),
    ]
    colors = {
        "done": ("#ECFDF5", "#059669", "#065F46", "已完成"),
        "next": ("#EFF6FF", "#2563EB", "#1E40AF", "下一步"),
        "todo": ("#F8FAFC", "#CBD5E1", "#475569", "待执行"),
    }
    cards = []
    bw, gap, x0 = 116, 16, 4
    for i, (day, title, desc, state) in enumerate(steps):
        x = x0 + i * (bw + gap)
        bg, stroke, tc, badge = colors[state]
        d1, d2 = desc.split("\n")
        cards.append(f"""
  <rect x="{x}" y="28" width="{bw}" height="106" rx="7" fill="{bg}" stroke="{stroke}" stroke-width="{'2' if state=='next' else '1.4'}"/>
  <rect x="{x}" y="28" width="{bw}" height="24" rx="7" fill="{stroke}"/>
  <rect x="{x}" y="42" width="{bw}" height="10" fill="{stroke}"/>
  <text x="{x+bw/2}" y="44" text-anchor="middle" font-size="11" font-weight="700" fill="#FFFFFF">{day}</text>
  <text x="{x+bw/2}" y="72" text-anchor="middle" font-size="11.2" font-weight="700" fill="#111827">{title}</text>
  <text x="{x+bw/2}" y="91" text-anchor="middle" font-size="9.3" fill="#374151">{d1}</text>
  <text x="{x+bw/2}" y="105" text-anchor="middle" font-size="9.3" fill="#374151">{d2}</text>
  <rect x="{x+30}" y="114" width="56" height="15" rx="7" fill="#FFFFFF" stroke="{stroke}" stroke-width="0.9"/>
  <text x="{x+bw/2}" y="125" text-anchor="middle" font-size="8.6" font-weight="700" fill="{tc}">{badge}</text>
""")
        if i < len(steps) - 1:
            ax1 = x + bw + 1
            ax2 = x + bw + gap - 1
            cards.append(f'<line x1="{ax1}" y1="81" x2="{ax2}" y2="81" stroke="#374151" stroke-width="1.5" marker-end="url(#arr)"/>')
    svg = f"""
<svg viewBox="0 0 912 180" xmlns="http://www.w3.org/2000/svg">
  {SVG_DEFS}
  {''.join(cards)}
  <!-- Progress Summary Bar -->
  <rect x="4" y="152" width="904" height="12" rx="6" fill="#E5E7EB"/>
  <rect x="4" y="152" width="904" height="12" rx="6" fill="#059669"/>
  <text x="456" y="176" text-anchor="middle" font-size="9.5" font-weight="700" fill="#065F46">Day 0–6 全部阶段已落地 · 进入电力电子与 NAS 双专家长期持续迭代</text>
</svg>
"""
    return wrap_html(
        "图 3 · Local_AI 实施路线图与当前进度",
        "策略原则：先跑通 RAG + QLoRA 端到端闭环并建立评估门禁，再按真实短板投入量化、蒸馏与推理加速",
        svg, w, h
    ), w, h


def d04_remote_ssh_tunnel() -> tuple[str, int, int]:
    w, h = 960, 340
    svg = f"""
<svg viewBox="0 0 912 260" xmlns="http://www.w3.org/2000/svg">
  {SVG_DEFS}
  <!-- Laptop -->
  <rect x="14" y="34" width="186" height="168" rx="8" fill="#FFFFFF" stroke="#374151" stroke-width="1.7"/>
  <rect x="14" y="34" width="186" height="30" rx="8" fill="#111827"/>
  <rect x="14" y="52" width="186" height="12" fill="#111827"/>
  <text x="107" y="54" text-anchor="middle" font-size="11.5" font-weight="700" fill="#FFFFFF">办公笔记本</text>
  <text x="107" y="84" text-anchor="middle" font-size="10" class="mono" fill="#374151">&lt;LAPTOP_TS_IP&gt;</text>
  <rect x="26" y="96" width="162" height="38" rx="5" fill="#EFF6FF" stroke="#BFDBFE"/>
  <text x="107" y="112" text-anchor="middle" font-size="9.8" font-weight="700" fill="#1E40AF">客户端请求</text>
  <text x="107" y="126" text-anchor="middle" font-size="9.5" class="mono" fill="#1E3A8A">127.0.0.1:11435</text>
  <rect x="26" y="144" width="162" height="44" rx="5" fill="#F3F4F6" stroke="#D1D5DB"/>
  <text x="107" y="162" text-anchor="middle" font-size="9.5" font-weight="700" fill="#111827">专用私钥 (隔离 NAS)</text>
  <text x="107" y="177" text-anchor="middle" font-size="9" class="mono" fill="#4B5563">id_ed25519_gpu</text>

  <!-- Tailscale Tunnel Zone -->
  <rect x="228" y="64" width="150" height="108" rx="8" fill="#F8FAFC" stroke="#2563EB" stroke-width="1.5" stroke-dasharray="5,3"/>
  <text x="303" y="86" text-anchor="middle" font-size="10.5" font-weight="700" fill="#1E40AF">Tailscale 加密通道</text>
  <text x="303" y="106" text-anchor="middle" font-size="9.8" class="mono" fill="#111827">TCP 22 (SSH)</text>
  <text x="303" y="125" text-anchor="middle" font-size="9.2" fill="#374151">仅端口转发 + 密钥认证</text>
  <rect x="242" y="138" width="122" height="22" rx="4" fill="#FEF2F2" stroke="#FCA5A5"/>
  <text x="303" y="153" text-anchor="middle" font-size="9" font-weight="700" fill="#991B1B">11434 不暴露外网/LAN</text>

  <!-- Windows Host Boundary -->
  <rect x="406" y="18" width="492" height="202" rx="8" fill="#F8FAFC" stroke="#374151" stroke-width="1.7"/>
  <rect x="406" y="18" width="492" height="28" rx="8" fill="#374151"/>
  <rect x="406" y="34" width="492" height="12" fill="#374151"/>
  <text x="652" y="37" text-anchor="middle" font-size="11.5" font-weight="700" fill="#FFFFFF">RTX 4060 Ti Windows 主机 (&lt;GPU_HOST_TS_IP&gt;)</text>

  <!-- Windows sshd -->
  <rect x="422" y="64" width="176" height="136" rx="6" fill="#FFFFFF" stroke="#9CA3AF"/>
  <text x="510" y="84" text-anchor="middle" font-size="10.8" font-weight="700" fill="#111827">Windows sshd</text>
  <text x="434" y="105" font-size="9.3" fill="#374151">• 防火墙仅放行：</text>
  <text x="442" y="119" font-size="9" class="mono" fill="#1E40AF">&lt;LAPTOP_TS_IP&gt;</text>
  <text x="442" y="132" font-size="9" class="mono" fill="#1E40AF">LocalSubnet</text>
  <text x="434" y="151" font-size="9.3" fill="#065F46" font-weight="700">• PasswordAuth: no</text>
  <text x="434" y="167" font-size="9.3" fill="#065F46" font-weight="700">• PubkeyAuth: yes</text>
  <text x="434" y="184" font-size="8.8" fill="#6B7280">SID ACL 锁定管理员公钥</text>

  <!-- WSL2 Ubuntu -->
  <rect x="634" y="64" width="248" height="136" rx="6" fill="#EFF6FF" stroke="#2563EB" stroke-width="1.4"/>
  <text x="758" y="84" text-anchor="middle" font-size="10.8" font-weight="700" fill="#1E40AF">WSL2 Ubuntu 24.04 (mirrored)</text>
  <rect x="648" y="96" width="220" height="44" rx="5" fill="#FFFFFF" stroke="#93C5FD"/>
  <text x="758" y="114" text-anchor="middle" font-size="10.2" font-weight="700" fill="#111827">Ollama v0.40.25</text>
  <text x="758" y="130" text-anchor="middle" font-size="9.5" class="mono" fill="#1E40AF">绑定 127.0.0.1:11434</text>
  <rect x="648" y="148" width="220" height="40" rx="5" fill="#ECFDF5" stroke="#86EFAC"/>
  <text x="758" y="165" text-anchor="middle" font-size="9.8" font-weight="700" fill="#065F46">RTX 4060 Ti (8GB VRAM 直通)</text>
  <text x="758" y="180" text-anchor="middle" font-size="9" class="mono" fill="#374151">/api/chat · /v1/chat/completions</text>

  <!-- Arrows -->
  <line x1="200" y1="115" x2="226" y2="115" stroke="#2563EB" stroke-width="2" marker-end="url(#arrBlue)"/>
  <line x1="378" y1="115" x2="420" y2="115" stroke="#2563EB" stroke-width="2" marker-end="url(#arrBlue)"/>
  <line x1="598" y1="118" x2="646" y2="118" stroke="#374151" stroke-width="1.8" marker-end="url(#arr)"/>
  <text x="616" y="110" text-anchor="middle" font-size="8.7" fill="#374151">回环</text>

  <!-- Footer command -->
  <rect x="14" y="228" width="884" height="24" rx="4" fill="#F3F4F6" stroke="#D1D5DB"/>
  <text x="456" y="244" text-anchor="middle" font-size="10" class="mono" fill="#111827">ssh -N -L 127.0.0.1:11435:127.0.0.1:11434 &lt;GPU_HOST_ALIAS&gt;   (Day 5 接入 NAS 调度时再按需放行 NAS IP)</text>
</svg>
"""
    return wrap_html(
        "图 4 · 安全远程接入与 SSH 隧道链路",
        "通过 Tailscale + SSH 密钥 + 防火墙白名单收口至唯一 22/tcp 入口，本地转发访问 127.0.0.1:11434",
        svg, w, h
    ), w, h


def d05_disk_ram() -> tuple[str, int, int]:
    w, h = 960, 360
    # Scale helpers: left chart max 110 GB -> width 250px; right chart max 24 GB -> height 160px
    def bw(gb): return round(gb / 110.0 * 240, 1)
    svg = f"""
<svg viewBox="0 0 912 280" xmlns="http://www.w3.org/2000/svg">
  {SVG_DEFS}
  <!-- Left Card: Disk Migration -->
  <rect x="8" y="10" width="440" height="258" rx="8" fill="#F8FAFC" stroke="#CBD5E1" stroke-width="1.4"/>
  <text x="26" y="34" font-size="12.5" font-weight="700" fill="#111827">磁盘可用空间对比（wsl --manage --move）</text>
  <text x="26" y="51" font-size="9.8" fill="#6B7280">将 42.07 GB Ubuntu ext4.vhdx 从 C 盘迁至 D:\\WSL\\Ubuntu</text>

  <!-- C drive -->
  <text x="26" y="84" font-size="11" font-weight="700" fill="#1F2937">C: 系统盘</text>
  <text x="26" y="106" font-size="9.5" fill="#6B7280">迁移前</text>
  <rect x="78" y="94" width="{bw(14.02)}" height="18" rx="3" fill="#EF4444"/>
  <text x="{84+bw(14.02)}" y="107" font-size="9.8" font-weight="700" fill="#991B1B">14.02 GB（告急）</text>
  <text x="26" y="132" font-size="9.5" fill="#6B7280">迁移后</text>
  <rect x="78" y="120" width="{bw(55.04)}" height="18" rx="3" fill="#059669"/>
  <text x="{84+bw(55.04)}" y="133" font-size="9.8" font-weight="700" fill="#065F46">55.04 GB（+41.0 GB 净释放）</text>

  <!-- D drive -->
  <text x="26" y="168" font-size="11" font-weight="700" fill="#1F2937">D: 数据盘</text>
  <text x="26" y="190" font-size="9.5" fill="#6B7280">迁移前</text>
  <rect x="78" y="178" width="{bw(95.86)}" height="18" rx="3" fill="#64748B"/>
  <text x="{84+bw(95.86)}" y="191" font-size="9.8" font-weight="700" fill="#334155">95.86 GB</text>
  <text x="26" y="216" font-size="9.5" fill="#6B7280">迁移后</text>
  <rect x="78" y="204" width="{bw(48.49)}" height="18" rx="3" fill="#2563EB"/>
  <text x="{84+bw(48.49)}" y="217" font-size="9.8" font-weight="700" fill="#1E40AF">48.49 GB（含 venv 5.4 GB）</text>

  <rect x="26" y="232" width="404" height="24" rx="4" fill="#ECFDF5" stroke="#A7F3D0"/>
  <text x="228" y="248" text-anchor="middle" font-size="9.3" fill="#047857">后续已将旧 WSL2 备份迁至 NAS · 当前 C: 59.4 GB / D: 75.4 GB 可用</text>

  <!-- Right Card: .wslconfig RAM & Swap -->
  <rect x="464" y="10" width="440" height="258" rx="8" fill="#F8FAFC" stroke="#CBD5E1" stroke-width="1.4"/>
  <text x="482" y="34" font-size="12.5" font-weight="700" fill="#111827">.wslconfig 内存保护前后对比</text>
  <text x="482" y="51" font-size="9.8" fill="#6B7280">物理内存上限 15.72 GB；修正后增加 D 盘 Swap 与自动回收</text>

  <!-- Baseline axis -->
  <line x1="510" y1="224" x2="884" y2="224" stroke="#9CA3AF" stroke-width="1.2"/>
  <!-- Physical RAM red line at 15.72GB (max 24GB -> height 144px, yBase=224 -> 1GB=6px) -->
  <line x1="510" y1="{224-15.72*6:.1f}" x2="884" y2="{224-15.72*6:.1f}" stroke="#DC2626" stroke-width="1.4" stroke-dasharray="5,3"/>
  <rect x="760" y="{224-15.72*6-19:.1f}" width="124" height="16" rx="3" fill="#FEF2F2" stroke="#FCA5A5" stroke-width="0.9"/>
  <text x="822" y="{224-15.72*6-8:.1f}" text-anchor="middle" font-size="8.7" font-weight="700" fill="#991B1B">物理内存 15.72 GB 红线</text>

  <!-- Y ticks -->
  <text x="502" y="227" text-anchor="end" font-size="8.8" fill="#6B7280">0</text>
  <text x="502" y="{224-10*6+3}" text-anchor="end" font-size="8.8" fill="#6B7280">10G</text>
  <text x="502" y="{224-20*6+3}" text-anchor="end" font-size="8.8" fill="#6B7280">20G</text>

  <!-- Before bar: 16GB RAM -->
  <rect x="536" y="{224-16*6}" width="76" height="{16*6}" rx="3" fill="#EF4444" fill-opacity="0.88"/>
  <text x="574" y="{224-16*6+18}" text-anchor="middle" font-size="10" font-weight="700" fill="#FFFFFF">16 GB</text>
  <text x="574" y="{224-16*6+32}" text-anchor="middle" font-size="8.6" fill="#FEE2E2">易拖死宿主</text>
  <text x="574" y="241" text-anchor="middle" font-size="10" font-weight="700" fill="#374151">修正前</text>
  <text x="574" y="254" text-anchor="middle" font-size="8.6" fill="#6B7280">无 D 盘 Swap</text>

  <!-- After bar: 10GB RAM (solid green) separated visually from 12GB Disk Swap (dashed light blue) -->
  <rect x="646" y="{224-10*6}" width="78" height="{10*6}" rx="3" fill="#059669"/>
  <text x="685" y="{224-10*6+34}" text-anchor="middle" font-size="10" font-weight="700" fill="#FFFFFF">10 GB RAM</text>

  <rect x="740" y="{224-12*6}" width="78" height="{12*6}" rx="3" fill="#EFF6FF" stroke="#2563EB" stroke-width="1.3" stroke-dasharray="4,2"/>
  <text x="779" y="{224-12*6+32}" text-anchor="middle" font-size="9.6" font-weight="700" fill="#1E3A8A">12 GB Swap</text>
  <text x="779" y="{224-12*6+47}" text-anchor="middle" font-size="8.8" fill="#1E40AF">D:\\wsl_swap</text>
  <text x="779" y="{224-12*6+60}" text-anchor="middle" font-size="8.2" fill="#475569">(不占物理内存)</text>

  <text x="732" y="241" text-anchor="middle" font-size="10" font-weight="700" fill="#374151">修正后（拆开显示）</text>
  <text x="732" y="254" text-anchor="middle" font-size="8.8" fill="#065F46">autoMemoryReclaim=gradual</text>
</svg>
"""
    return wrap_html(
        "图 5 · Day 1 磁盘迁移与内存保护前后对比",
        "实测验证：C 盘解除爆盘风险，WSL2 内存上限回调至物理内存安全区内并挂载 D 盘 Swap",
        svg, w, h
    ), w, h


def d06_vram_perf() -> tuple[str, int, int]:
    w, h = 960, 390
    # Left VRAM chart: max 10240 MiB -> width 320px
    def vw(mib): return round(mib / 10240.0 * 320, 1)
    # Right speed chart: max 90 tok/s -> height 140px (yBase=212)
    def sh(tps): return round(tps / 90.0 * 140, 1)
    svg = f"""
<svg viewBox="0 0 912 310" xmlns="http://www.w3.org/2000/svg">
  {SVG_DEFS}
  <!-- Left Card: 8GB VRAM Fit -->
  <rect x="8" y="10" width="468" height="288" rx="8" fill="#F8FAFC" stroke="#CBD5E1" stroke-width="1.4"/>
  <text x="26" y="34" font-size="12.5" font-weight="700" fill="#111827">显存占用对比（8188 MiB 总显存，num_ctx=4096）</text>
  <text x="26" y="51" font-size="9.5" fill="#6B7280">含 Windows 桌面常驻占用；超过 8188 MiB 红线将溢出内存并大幅降速</text>

  <!-- 8188 MiB vertical limit line -->
  <line x1="{126+vw(8188):.1f}" y1="70" x2="{126+vw(8188):.1f}" y2="238" stroke="#DC2626" stroke-width="1.6" stroke-dasharray="5,3"/>
  <text x="{126+vw(8188):.1f}" y="66" text-anchor="middle" font-size="9" font-weight="700" fill="#991B1B">8188 MiB 上限</text>

  <!-- Row 1: qwen3.5:4b (5134 used, 2816 free, ~238 driver reserved) -->
  <text x="118" y="103" text-anchor="end" font-size="10.8" font-weight="700" class="mono" fill="#111827">qwen3.5:4b</text>
  <text x="118" y="116" text-anchor="end" font-size="9" fill="#065F46">主力首选</text>
  <rect x="126" y="88" width="{vw(5134)}" height="30" rx="4" fill="#059669"/>
  <rect x="{126+vw(5134)}" y="88" width="{vw(2816)}" height="30" rx="4" fill="#D1FAE5" stroke="#6EE7B7"/>
  <rect x="{126+vw(7950)}" y="88" width="{vw(238)}" height="30" rx="1" fill="#CBD5E1"/>
  <text x="{126+vw(5134)/2}" y="107" text-anchor="middle" font-size="9.8" font-weight="700" fill="#FFFFFF">5134 MiB (100% GPU)</text>
  <text x="{126+vw(5134)+vw(2816)/2}" y="107" text-anchor="middle" font-size="9.2" font-weight="700" fill="#065F46">余 2816</text>

  <!-- Row 2: qwen3:8b (6830 used, 1120 free, ~238 driver reserved) -->
  <text x="118" y="160" text-anchor="end" font-size="10.8" font-weight="700" class="mono" fill="#111827">qwen3:8b</text>
  <text x="118" y="173" text-anchor="end" font-size="9" fill="#1E40AF">对照基座</text>
  <rect x="126" y="145" width="{vw(6830)}" height="30" rx="4" fill="#2563EB"/>
  <rect x="{126+vw(6830)}" y="145" width="{vw(1120)}" height="30" rx="4" fill="#DBEAFE" stroke="#93C5FD"/>
  <rect x="{126+vw(7950)}" y="145" width="{vw(238)}" height="30" rx="1" fill="#CBD5E1"/>
  <text x="{126+vw(6830)/2}" y="164" text-anchor="middle" font-size="9.8" font-weight="700" fill="#FFFFFF">6830 MiB (100% GPU)</text>
  <text x="{126+vw(6830)+vw(1120)/2}" y="164" text-anchor="middle" font-size="8.6" font-weight="700" fill="#1E40AF">余1120</text>

  <!-- Row 3: gemma4:e4b (removed, ~9600 MB weights alone!) -->
  <text x="118" y="216" text-anchor="end" font-size="10.8" font-weight="700" class="mono" fill="#6B7280">gemma4:e4b</text>
  <text x="118" y="229" text-anchor="end" font-size="8.6" fill="#991B1B">已淘汰删除</text>
  <rect x="126" y="201" width="{vw(9830)}" height="30" rx="4" fill="#EF4444" fill-opacity="0.82"/>
  <text x="{126+vw(8188)/2}" y="220" text-anchor="middle" font-size="9.8" font-weight="700" fill="#FFFFFF">仅权重即 9.6 GB (严重超限溢出)</text>

  <!-- Legend / takeaway -->
  <rect x="26" y="248" width="432" height="36" rx="5" fill="#FFFFFF" stroke="#E5E7EB"/>
  <text x="242" y="264" text-anchor="middle" font-size="9.5" fill="#1F2937">模型总盘占用由 <tspan font-weight="700">14.3 GB → 8.0 GB</tspan>（净省 6.3 GB）· 灰条为驱动预留 ~238 MiB</text>
  <text x="242" y="278" text-anchor="middle" font-size="9" fill="#065F46">qwen3.5:4b 留有 2.8 GB 显存余量，可扩容 16K–32K 上下文支撑 RAG</text>

  <!-- Right Card: Throughput & TTFT -->
  <rect x="492" y="10" width="412" height="288" rx="8" fill="#F8FAFC" stroke="#CBD5E1" stroke-width="1.4"/>
  <text x="510" y="34" font-size="12.5" font-weight="700" fill="#111827">稳态生成速度与首字延迟（think=False）</text>
  <text x="510" y="51" font-size="9.5" fill="#6B7280">Ollama v0.40.25 · runner=llamacpp · 6 题三域基线实测均值</text>

  <!-- Baseline -->
  <line x1="542" y1="216" x2="880" y2="216" stroke="#9CA3AF" stroke-width="1.2"/>
  <line x1="542" y1="{216-sh(50)}" x2="880" y2="{216-sh(50)}" stroke="#E5E7EB" stroke-dasharray="3,3"/>
  <text x="534" y="219" text-anchor="end" font-size="8.8" fill="#6B7280">0</text>
  <text x="534" y="{216-sh(50)+3}" text-anchor="end" font-size="8.8" fill="#6B7280">50</text>
  <text x="534" y="{216-sh(80)+3}" text-anchor="end" font-size="8.8" fill="#6B7280">80</text>
  <text x="540" y="69" text-anchor="end" font-size="8.4" fill="#6B7280">tok/s</text>

  <!-- Bar 1: qwen3.5:4b (76.9 tok/s peak avg excl outlier 47.3) -> note range 76.1-77.8 -->
  <rect x="598" y="{216-sh(76.9)}" width="84" height="{sh(76.9)}" rx="4" fill="#059669"/>
  <text x="640" y="{216-sh(76.9)-7}" text-anchor="middle" font-size="11.5" font-weight="700" fill="#065F46">76.9 tok/s</text>
  <text x="640" y="233" text-anchor="middle" font-size="10.2" font-weight="700" class="mono" fill="#111827">qwen3.5:4b</text>
  <text x="640" y="246" text-anchor="middle" font-size="8.8" fill="#4B5563">TTFT: 0.13–0.19s</text>

  <!-- Bar 2: qwen3:8b (50.8 tok/s avg) -->
  <rect x="744" y="{216-sh(50.8)}" width="84" height="{sh(50.8)}" rx="4" fill="#2563EB"/>
  <text x="786" y="{216-sh(50.8)-7}" text-anchor="middle" font-size="11.5" font-weight="700" fill="#1E40AF">50.8 tok/s</text>
  <text x="786" y="233" text-anchor="middle" font-size="10.2" font-weight="700" class="mono" fill="#111827">qwen3:8b</text>
  <text x="786" y="246" text-anchor="middle" font-size="8.8" fill="#4B5563">TTFT: 0.04–0.12s</text>

  <!-- Note box -->
  <rect x="510" y="252" width="376" height="34" rx="5" fill="#EFF6FF" stroke="#BFDBFE"/>
  <text x="698" y="266" text-anchor="middle" font-size="9.1" font-weight="700" fill="#1E40AF">qwen3.5:4b 稳态吞吐快约 51%</text>
  <text x="698" y="280" text-anchor="middle" font-size="8.7" fill="#1E3A8A">日常建议 think=False（复杂推导放宽 max_tokens≥1500）</text>
</svg>
"""
    return wrap_html(
        "图 6 · RTX 4060 Ti 8GB 显存占用与推理性能对比",
        "实测数据来自 ~/local_ai/day2_bench_results.json（排除冷加载与 CODE-1 波动样本，取稳态区间代表值）",
        svg, w, h
    ), w, h


def d07_wsl_pitfalls() -> tuple[str, int, int]:
    w, h = 960, 310
    svg = f"""
<svg viewBox="0 0 912 230" xmlns="http://www.w3.org/2000/svg">
  {SVG_DEFS}
  <!-- Left Panel: Proxy 502 Trap -->
  <rect x="8" y="10" width="440" height="210" rx="8" fill="#F8FAFC" stroke="#CBD5E1" stroke-width="1.4"/>
  <text x="24" y="34" font-size="12" font-weight="700" fill="#111827">坑点 A · WSL2 本地请求误走代理报 502</text>

  <!-- Bad Path -->
  <rect x="24" y="54" width="98" height="36" rx="5" fill="#FFFFFF" stroke="#9CA3AF"/>
  <text x="73" y="76" text-anchor="middle" font-size="9.5" class="mono" fill="#111827">Python urllib</text>
  <rect x="156" y="54" width="138" height="36" rx="5" fill="#FEF2F2" stroke="#FCA5A5"/>
  <text x="225" y="69" text-anchor="middle" font-size="9.2" font-weight="700" fill="#991B1B">http_proxy 劫持</text>
  <text x="225" y="83" text-anchor="middle" font-size="8.4" class="mono" fill="#991B1B">no_proxy 仅含 &lt;local&gt;</text>
  <rect x="328" y="54" width="102" height="36" rx="5" fill="#EF4444"/>
  <text x="379" y="76" text-anchor="middle" font-size="10" font-weight="700" fill="#FFFFFF">502 Bad Gateway</text>
  <line x1="122" y1="72" x2="154" y2="72" stroke="#DC2626" stroke-width="1.6" marker-end="url(#arrRed)"/>
  <line x1="294" y1="72" x2="326" y2="72" stroke="#DC2626" stroke-width="1.6" marker-end="url(#arrRed)"/>

  <!-- Good Path -->
  <rect x="24" y="114" width="98" height="36" rx="5" fill="#FFFFFF" stroke="#059669"/>
  <text x="73" y="136" text-anchor="middle" font-size="9.5" class="mono" fill="#111827">Python / curl</text>
  <rect x="156" y="114" width="138" height="36" rx="5" fill="#ECFDF5" stroke="#6EE7B7"/>
  <text x="225" y="129" text-anchor="middle" font-size="9.2" font-weight="700" fill="#065F46">直连回环地址</text>
  <text x="225" y="143" text-anchor="middle" font-size="8.4" class="mono" fill="#065F46">env -u *_proxy</text>
  <rect x="328" y="114" width="102" height="36" rx="5" fill="#059669"/>
  <text x="379" y="136" text-anchor="middle" font-size="10" font-weight="700" fill="#FFFFFF">Ollama 200 OK</text>
  <line x1="122" y1="132" x2="154" y2="132" stroke="#059669" stroke-width="1.6" marker-end="url(#arrGreen)"/>
  <line x1="294" y1="132" x2="326" y2="132" stroke="#059669" stroke-width="1.6" marker-end="url(#arrGreen)"/>

  <rect x="24" y="168" width="406" height="36" rx="5" fill="#F3F4F6" stroke="#D1D5DB"/>
  <text x="227" y="183" text-anchor="middle" font-size="9.2" fill="#374151">根治建议：调用本地 API 时设置 <tspan class="mono" font-weight="700">NO_PROXY=127.0.0.1,localhost</tspan></text>
  <text x="227" y="197" text-anchor="middle" font-size="8.9" fill="#6B7280">同理：大体积下载（GitHub / 阿里云源）直连 + aria2c 可提速至 30 MiB/s</text>

  <!-- Right Panel: WSL2 Idle Sleep Trap -->
  <rect x="464" y="10" width="440" height="210" rx="8" fill="#F8FAFC" stroke="#CBD5E1" stroke-width="1.4"/>
  <text x="480" y="34" font-size="12" font-weight="700" fill="#111827">坑点 B · WSL2 空闲休眠导致隧道空响应</text>

  <rect x="480" y="54" width="118" height="44" rx="5" fill="#FFFFFF" stroke="#9CA3AF"/>
  <text x="539" y="73" text-anchor="middle" font-size="9.5" font-weight="700" fill="#111827">SSH 会话结束</text>
  <text x="539" y="88" text-anchor="middle" font-size="8.6" fill="#6B7280">无前台 wsl 进程</text>

  <rect x="628" y="54" width="118" height="44" rx="5" fill="#FFFBEB" stroke="#FCD34D"/>
  <text x="687" y="73" text-anchor="middle" font-size="9.5" font-weight="700" fill="#92400E">WSL2 自动休眠</text>
  <text x="687" y="88" text-anchor="middle" font-size="8.5" class="mono" fill="#92400E">ollama inactive</text>

  <rect x="776" y="54" width="112" height="44" rx="5" fill="#EF4444"/>
  <text x="832" y="73" text-anchor="middle" font-size="9.5" font-weight="700" fill="#FFFFFF">API 请求失败</text>
  <text x="832" y="88" text-anchor="middle" font-size="8.4" fill="#FEE2E2">curl (52) Empty</text>

  <line x1="598" y1="76" x2="626" y2="76" stroke="#D97706" stroke-width="1.6" marker-end="url(#arrAmber)"/>
  <line x1="746" y1="76" x2="774" y2="76" stroke="#DC2626" stroke-width="1.6" marker-end="url(#arrRed)"/>

  <!-- Recovery -->
  <rect x="480" y="122" width="408" height="36" rx="5" fill="#ECFDF5" stroke="#6EE7B7"/>
  <text x="684" y="144" text-anchor="middle" font-size="9.6" class="mono" font-weight="700" fill="#065F46">唤醒：wsl -d Ubuntu -- bash -c 'sudo systemctl start ollama'</text>

  <rect x="480" y="168" width="408" height="36" rx="5" fill="#F3F4F6" stroke="#D1D5DB"/>
  <text x="684" y="183" text-anchor="middle" font-size="9.1" fill="#374151">Day 5 自动化方案：调用前先执行唤醒探针，或评估 .wslconfig <tspan class="mono">vmIdleTimeout</tspan></text>
  <text x="684" y="197" text-anchor="middle" font-size="8.8" fill="#6B7280">另注：OpenAI 兼容接口忽略 think:false，严格关闭须用原生 /api/chat</text>
</svg>
"""
    return wrap_html(
        "图 7 · Day 2 两个隐蔽 WSL2 坑点排查路径",
        "快速复盘代理劫持与空闲休眠的根因及绕过方法，供后续自动化脚本直接引用",
        svg, w, h
    ), w, h


def d08_data_pipeline() -> tuple[str, int, int]:
    w, h = 960, 390
    svg = f"""
<svg viewBox="0 0 912 310" xmlns="http://www.w3.org/2000/svg">
  {SVG_DEFS}
  <!-- Stage 1: Sources -->
  <text x="95" y="20" text-anchor="middle" font-size="11" font-weight="700" fill="#374151">1. 数据源（合规只读）</text>
  <rect x="10" y="34" width="170" height="72" rx="7" fill="#FFFFFF" stroke="#2563EB" stroke-width="1.5"/>
  <text x="95" y="55" text-anchor="middle" font-size="10.2" font-weight="700" fill="#1E40AF">arXiv 官方 API</text>
  <text x="95" y="72" text-anchor="middle" font-size="9.5" fill="#374151">LLC / DAB / SiC / GaN</text>
  <text x="95" y="87" text-anchor="middle" font-size="9.5" fill="#374151">48V / SST / PINN / PLECS</text>
  <text x="95" y="100" text-anchor="middle" font-size="8.8" fill="#6B7280">限速 ≥3.5s · 礼貌 UA</text>

  <rect x="10" y="120" width="170" height="68" rx="7" fill="#FFFFFF" stroke="#059669" stroke-width="1.5"/>
  <text x="95" y="142" text-anchor="middle" font-size="10.2" font-weight="700" fill="#065F46">权威人工校验卡片</text>
  <text x="95" y="160" text-anchor="middle" font-size="9.5" fill="#374151">基础公式 / 损耗 / 磁件</text>
  <text x="95" y="176" text-anchor="middle" font-size="9.5" fill="#374151">Python / C2000 / LTspice</text>

  <rect x="10" y="202" width="170" height="68" rx="7" fill="#FFFFFF" stroke="#374151" stroke-width="1.5"/>
  <text x="95" y="224" text-anchor="middle" font-size="10.2" font-weight="700" fill="#111827">脱敏运维文档</text>
  <text x="95" y="242" text-anchor="middle" font-size="9.5" class="mono" fill="#374151">NAS_CHANGELOG.md</text>
  <text x="95" y="258" text-anchor="middle" font-size="9.5" fill="#374151">UGOS Pro 专有坑位库</text>

  <!-- Stage 2: NAS Ingestion & Gates -->
  <text x="348" y="20" text-anchor="middle" font-size="11" font-weight="700" fill="#374151">2. NAS 清洗与校验闸门</text>
  <rect x="234" y="34" width="228" height="236" rx="8" fill="#F8FAFC" stroke="#CBD5E1" stroke-width="1.5"/>
  <text x="348" y="56" text-anchor="middle" font-size="10.2" font-weight="700" class="mono" fill="#111827">~/local_ai_data (/volume1)</text>

  <rect x="250" y="68" width="196" height="44" rx="5" fill="#FFFFFF" stroke="#94A3B8"/>
  <text x="348" y="87" text-anchor="middle" font-size="9.8" font-weight="700" fill="#111827">raw/ 原始落盘</text>
  <text x="348" y="102" text-anchor="middle" font-size="9.2" class="mono" fill="#4B5563">arxiv_pe_YYYYMMDD.jsonl</text>

  <rect x="250" y="124" width="196" height="58" rx="5" fill="#EFF6FF" stroke="#93C5FD"/>
  <text x="348" y="143" text-anchor="middle" font-size="9.8" font-weight="700" fill="#1E40AF">SQLite 幂等去重 + 相关性过滤</text>
  <text x="348" y="159" text-anchor="middle" font-size="9.2" fill="#374151">主键 arxiv_id + 标题 SHA256</text>
  <text x="348" y="173" text-anchor="middle" font-size="9.1" fill="#065F46">实测二次运行: inserted=0, dup=53</text>

  <rect x="250" y="194" width="196" height="62" rx="5" fill="#FFFBEB" stroke="#FCD34D"/>
  <text x="348" y="213" text-anchor="middle" font-size="9.8" font-weight="700" fill="#92400E">安全与防泄漏门禁</text>
  <text x="348" y="230" text-anchor="middle" font-size="9.2" fill="#374151">• 密钥 / 私网 IP 正则扫描 (0 命中)</text>
  <text x="348" y="246" text-anchor="middle" font-size="9.2" fill="#374151">• eval 与 SFT 哈希零重叠 (0 泄漏)</text>

  <!-- Stage 3: Output Splits -->
  <text x="618" y="20" text-anchor="middle" font-size="11" font-weight="700" fill="#374151">3. 三路分流（严禁混用）</text>
  <rect x="510" y="34" width="216" height="84" rx="7" fill="#ECFDF5" stroke="#059669" stroke-width="1.5"/>
  <text x="618" y="54" text-anchor="middle" font-size="10.2" font-weight="700" fill="#065F46">RAG 事实库 (cleaned/)</text>
  <text x="524" y="72" font-size="9.4" class="mono" fill="#1F2937">kb_pe_fundamentals (7)</text>
  <text x="524" y="87" font-size="9.4" class="mono" fill="#1F2937">kb_pe_frontier (40 arXiv)</text>
  <text x="524" y="102" font-size="9.4" class="mono" fill="#1F2937">kb_pe_sim_code (5+10) · nas (10)</text>

  <rect x="510" y="132" width="216" height="64" rx="7" fill="#EFF6FF" stroke="#2563EB" stroke-width="1.5"/>
  <text x="618" y="153" text-anchor="middle" font-size="10.2" font-weight="700" fill="#1E40AF">SFT 风格种子 (datasets/)</text>
  <text x="618" y="170" text-anchor="middle" font-size="9.4" class="mono" fill="#1F2937">dataset_v1.jsonl (4 条范例)</text>
  <text x="618" y="185" text-anchor="middle" font-size="9" fill="#475569">仅学知乎结构/LaTeX/HITL语气</text>

  <rect x="510" y="210" width="216" height="60" rx="7" fill="#FEF2F2" stroke="#DC2626" stroke-width="1.5" stroke-dasharray="5,3"/>
  <text x="618" y="231" text-anchor="middle" font-size="10.2" font-weight="700" fill="#991B1B">冻结评估集（禁入训练/RAG）</text>
  <text x="618" y="248" text-anchor="middle" font-size="9.4" class="mono" fill="#1F2937">eval_set.jsonl (24 题)</text>
  <text x="618" y="262" text-anchor="middle" font-size="8.9" fill="#991B1B">含 must_include &amp; 幻觉黑名单</text>

  <!-- Stage 4: GPU Host SSD -->
  <text x="836" y="20" text-anchor="middle" font-size="11" font-weight="700" fill="#374151">4. 主机本地 SSD</text>
  <rect x="768" y="64" width="136" height="176" rx="8" fill="#111827"/>
  <text x="836" y="92" text-anchor="middle" font-size="10.5" font-weight="700" fill="#FFFFFF">4060 Ti WSL2</text>
  <text x="836" y="112" text-anchor="middle" font-size="9.2" class="mono" fill="#93C5FD">active_data/</text>
  <line x1="786" y1="126" x2="886" y2="126" stroke="#374151"/>
  <text x="836" y="150" text-anchor="middle" font-size="9.5" fill="#E5E7EB">Day 4 建向量库</text>
  <text x="836" y="170" text-anchor="middle" font-size="9.5" fill="#E5E7EB">QLoRA 微调训练</text>
  <text x="836" y="190" text-anchor="middle" font-size="9.5" fill="#A7F3D0">eval_set 自动评分</text>
  <text x="836" y="218" text-anchor="middle" font-size="8.9" fill="#9CA3AF">D: 余 82.5 GB 可用</text>

  <!-- Arrows -->
  <line x1="180" y1="70" x2="232" y2="88" stroke="#2563EB" stroke-width="1.6" marker-end="url(#arrBlue)"/>
  <line x1="180" y1="154" x2="232" y2="154" stroke="#059669" stroke-width="1.6" marker-end="url(#arrGreen)"/>
  <line x1="180" y1="236" x2="232" y2="225" stroke="#374151" stroke-width="1.6" marker-end="url(#arr)"/>

  <line x1="348" y1="112" x2="348" y2="122" stroke="#374151" stroke-width="1.5" marker-end="url(#arr)"/>
  <line x1="348" y1="182" x2="348" y2="192" stroke="#374151" stroke-width="1.5" marker-end="url(#arr)"/>

  <line x1="462" y1="150" x2="508" y2="76" stroke="#059669" stroke-width="1.6" marker-end="url(#arrGreen)"/>
  <line x1="462" y1="220" x2="508" y2="164" stroke="#2563EB" stroke-width="1.6" marker-end="url(#arrBlue)"/>
  <line x1="462" y1="236" x2="508" y2="240" stroke="#DC2626" stroke-width="1.5" stroke-dasharray="4,2" marker-end="url(#arrRed)"/>

  <line x1="726" y1="76" x2="766" y2="128" stroke="#059669" stroke-width="1.6" marker-end="url(#arrGreen)"/>
  <line x1="726" y1="164" x2="766" y2="164" stroke="#2563EB" stroke-width="1.6" marker-end="url(#arrBlue)"/>
  <line x1="726" y1="240" x2="766" y2="196" stroke="#DC2626" stroke-width="1.5" stroke-dasharray="4,2" marker-end="url(#arrRed)"/>

  <text x="456" y="295" text-anchor="middle" font-size="9.3" fill="#4B5563">零第三方依赖 Python 标准库脚本运行于 NAS（7.5 GiB 内存零压力），通过 tar/SSH 同步至主机本地 SSD 供 Day 4 直接加载</text>
</svg>
"""
    return wrap_html(
        "图 8 · Day 3 数据采集、去重、三路分流与防泄漏管道",
        "严格分离「RAG 事实库」「SFT 风格种子」「冻结评估集」，并完成 NAS → 主机本地 SSD 同步",
        svg, w, h
    ), w, h


def d09_day4_eval_matrix() -> tuple[str, int, int]:
    w, h = 960, 410
    # Left chart: Pass rate (0-100% -> width 165px)
    def ph(pct): return round(pct / 100.0 * 140, 1)
    # Right chart: Per-domain A vs B (0-100% -> width 220px)
    def dw(pct): return round(pct / 100.0 * 210, 1)
    svg = f"""
<svg viewBox="0 0 912 330" xmlns="http://www.w3.org/2000/svg">
  {SVG_DEFS}
  <!-- Left Card: 4-way matrix (raw auto-score) -->
  <rect x="8" y="10" width="444" height="308" rx="8" fill="#F8FAFC" stroke="#CBD5E1" stroke-width="1.4"/>
  <text x="26" y="34" font-size="12.2" font-weight="700" fill="#111827">四组实验总成绩（24 题冻结评估集）</text>
  <text x="26" y="50" font-size="9.3" fill="#6B7280">柱高为严格自动通过率（原始未复核）；上方括号标出关键点平均命中率</text>

  <line x1="46" y1="226" x2="430" y2="226" stroke="#9CA3AF" stroke-width="1.2"/>
  <line x1="46" y1="{226-ph(50)}" x2="430" y2="{226-ph(50)}" stroke="#E5E7EB" stroke-dasharray="3,3"/>
  <line x1="46" y1="{226-ph(100)}" x2="430" y2="{226-ph(100)}" stroke="#E5E7EB" stroke-dasharray="3,3"/>
  <text x="40" y="229" text-anchor="end" font-size="8.6" fill="#6B7280">0%</text>
  <text x="40" y="{226-ph(50)+3}" text-anchor="end" font-size="8.6" fill="#6B7280">50%</text>
  <text x="40" y="{226-ph(100)+3}" text-anchor="end" font-size="8.6" fill="#6B7280">100%</text>

  <!-- A: 20.8% (5/24) hit 50.4% -->
  <rect x="64" y="{226-ph(20.8)}" width="68" height="{ph(20.8)}" rx="3" fill="#94A3B8"/>
  <text x="98" y="{226-ph(20.8)-18}" text-anchor="middle" font-size="10.2" font-weight="700" fill="#334155">20.8%</text>
  <text x="98" y="{226-ph(20.8)-6}" text-anchor="middle" font-size="8.2" fill="#64748B">(hit 50.4%)</text>
  <text x="98" y="242" text-anchor="middle" font-size="9.5" font-weight="700" fill="#111827">A. 4B基座</text>
  <text x="98" y="255" text-anchor="middle" font-size="8.5" fill="#6B7280">无 RAG</text>

  <!-- B: 70.8% (17/24) hit 84.7% -->
  <rect x="158" y="{226-ph(70.8)}" width="68" height="{ph(70.8)}" rx="3" fill="#059669"/>
  <text x="192" y="{226-ph(70.8)-18}" text-anchor="middle" font-size="10.5" font-weight="700" fill="#065F46">70.8% ★</text>
  <text x="192" y="{226-ph(70.8)-6}" text-anchor="middle" font-size="8.2" fill="#047857">(hit 84.7%)</text>
  <text x="192" y="242" text-anchor="middle" font-size="9.5" font-weight="700" fill="#111827">B. 4B+RAG</text>
  <text x="192" y="255" text-anchor="middle" font-size="8.5" fill="#065F46">+50.0 pp</text>

  <!-- C: 4.2% (1/24) hit 29.4% -->
  <rect x="252" y="{226-ph(4.2)}" width="68" height="{ph(4.2)}" rx="2" fill="#CBD5E1"/>
  <text x="286" y="{226-ph(4.2)-18}" text-anchor="middle" font-size="10.2" font-weight="700" fill="#475569">4.2%</text>
  <text x="286" y="{226-ph(4.2)-6}" text-anchor="middle" font-size="8.2" fill="#64748B">(hit 29.4%)</text>
  <text x="286" y="242" text-anchor="middle" font-size="9.5" font-weight="700" fill="#111827">C. 1.7B微调</text>
  <text x="286" y="255" text-anchor="middle" font-size="8.5" fill="#6B7280">无 RAG</text>

  <!-- D: 66.7% (16/24) hit 81.0% -->
  <rect x="346" y="{226-ph(66.7)}" width="68" height="{ph(66.7)}" rx="3" fill="#2563EB"/>
  <text x="380" y="{226-ph(66.7)-18}" text-anchor="middle" font-size="10.5" font-weight="700" fill="#1E40AF">66.7%</text>
  <text x="380" y="{226-ph(66.7)-6}" text-anchor="middle" font-size="8.2" fill="#1D4ED8">(hit 81.0%)</text>
  <text x="380" y="242" text-anchor="middle" font-size="9.5" font-weight="700" fill="#111827">D. 1.7B+RAG</text>
  <text x="380" y="255" text-anchor="middle" font-size="8.5" fill="#1E40AF">+62.5 pp</text>

  <rect x="24" y="268" width="412" height="38" rx="5" fill="#FFFFFF" stroke="#E5E7EB"/>
  <text x="230" y="284" text-anchor="middle" font-size="9" fill="#1F2937">人工复核排除 2 条否定句误判后：<tspan font-weight="700" fill="#065F46">B 真实通过 79.2%（19/24，0 幻觉）</tspan></text>
  <text x="230" y="298" text-anchor="middle" font-size="8.7" fill="#4B5563">结论：知识/公式准确度由 RAG 主导，1.7B 挂 RAG 即可逼近 4B+RAG（且快 20%）</text>

  <!-- Right Card: Per-Domain Baseline vs RAG (qwen3.5:4b) -->
  <rect x="468" y="10" width="436" height="308" rx="8" fill="#F8FAFC" stroke="#CBD5E1" stroke-width="1.4"/>
  <text x="486" y="34" font-size="12.2" font-weight="700" fill="#111827">分域对比：qwen3.5:4b 基座 vs 四库混合 RAG</text>
  <text x="486" y="50" font-size="9.3" fill="#6B7280">灰条 = 无 RAG 基座；彩条 = 挂载对应独立知识库集合</text>

  <!-- Domain 1: pe_fundamentals 28.6 -> 85.7 -->
  <text x="486" y="84" font-size="10.2" font-weight="700" fill="#111827">电力电子基础 (7题)</text>
  <rect x="614" y="70" width="{dw(28.6)}" height="12" rx="2" fill="#94A3B8"/>
  <text x="{620+dw(28.6)}" y="80" font-size="8.8" fill="#475569">28.6%</text>
  <rect x="614" y="86" width="{dw(85.7)}" height="13" rx="2" fill="#059669"/>
  <text x="{620+dw(85.7)}" y="96" font-size="9" font-weight="700" fill="#065F46">85.7% (复核100%)</text>

  <!-- Domain 2: pe_sim_code 0 -> 71.4 -->
  <text x="486" y="132" font-size="10.2" font-weight="700" fill="#111827">仿真与编程 (7题)</text>
  <rect x="614" y="118" width="2" height="12" rx="1" fill="#94A3B8"/>
  <text x="622" y="128" font-size="8.8" fill="#475569">0.0%</text>
  <rect x="614" y="134" width="{dw(71.4)}" height="13" rx="2" fill="#059669"/>
  <text x="{620+dw(71.4)}" y="144" font-size="9" font-weight="700" fill="#065F46">71.4% (复核85.7%)</text>

  <!-- Domain 3: nas_ops 0 -> 83.3 -->
  <text x="486" y="180" font-size="10.2" font-weight="700" fill="#111827">NAS 运维 (6题)</text>
  <rect x="614" y="166" width="2" height="12" rx="1" fill="#94A3B8"/>
  <text x="622" y="176" font-size="8.8" fill="#475569">0.0%</text>
  <rect x="614" y="182" width="{dw(83.3)}" height="13" rx="2" fill="#059669"/>
  <text x="{620+dw(83.3)}" y="192" font-size="9" font-weight="700" fill="#065F46">83.3% (0 幻觉)</text>

  <!-- Domain 4: pe_frontier 75 -> 25 (RAG regression!) -->
  <text x="486" y="228" font-size="10.2" font-weight="700" fill="#991B1B">前沿综述 (4题) ⚠</text>
  <rect x="614" y="214" width="{dw(75.0)}" height="12" rx="2" fill="#94A3B8"/>
  <text x="{620+dw(75.0)}" y="224" font-size="8.8" fill="#475569">75.0%</text>
  <rect x="614" y="230" width="{dw(25.0)}" height="13" rx="2" fill="#D97706"/>
  <text x="{620+dw(25.0)}" y="240" font-size="9" font-weight="700" fill="#92400E">25.0% (窄摘要误拒答)</text>

  <!-- QLoRA resource box -->
  <rect x="486" y="256" width="400" height="50" rx="5" fill="#EFF6FF" stroke="#BFDBFE"/>
  <text x="686" y="274" text-anchor="middle" font-size="9.5" font-weight="700" fill="#1E40AF">4-bit QLoRA (Qwen3-1.7B, r=16) 资源实测</text>
  <text x="686" y="290" text-anchor="middle" font-size="9" fill="#1E3A8A">峰值显存 <tspan font-weight="700">3532 MiB</tspan> / 8188 · 峰值内存 <tspan font-weight="700">5029 MiB</tspan> / 10GB · 耗时 <tspan font-weight="700">26.3s</tspan></text>
  <text x="686" y="302" text-anchor="middle" font-size="8.4" fill="#475569">Loss: 3.67 → 1.82 · Adapter 仅 78 MB（已归档 NAS）</text>
</svg>
"""
    return wrap_html(
        "图 9 · Day 4 四组实验矩阵（RAG vs QLoRA vs RAG+QLoRA）",
        "实测验证 RAG 消除专业幻觉的核心价值，同时暴露英文窄摘要在宽泛综述题上的「过度拒答」反例",
        svg, w, h
    ), w, h


def d10_automation_gate() -> tuple[str, int, int]:
    w, h = 960, 380
    def bh(pct): return round(pct / 100.0 * 92, 1)
    svg = f"""
<svg viewBox="0 0 912 300" xmlns="http://www.w3.org/2000/svg">
  {SVG_DEFS}
  <!-- Top Flow: run_pipeline.py 6 stages -->
  <text x="12" y="20" font-size="11.2" font-weight="700" fill="#111827">端到端编排流水线（run_pipeline.py · 单命令幂等执行）</text>

  <!-- Stage boxes -->
  <rect x="12" y="34" width="122" height="66" rx="6" fill="#FFFFFF" stroke="#059669" stroke-width="1.5"/>
  <text x="73" y="54" text-anchor="middle" font-size="9.8" font-weight="700" fill="#065F46">1. NAS 采集剪枝</text>
  <text x="73" y="70" text-anchor="middle" font-size="9" fill="#374151">强特征过滤</text>
  <text x="73" y="84" text-anchor="middle" font-size="8.6" class="mono" fill="#6B7280">pruned=8 · total=42</text>

  <rect x="158" y="34" width="122" height="66" rx="6" fill="#FFFFFF" stroke="#2563EB" stroke-width="1.5"/>
  <text x="219" y="54" text-anchor="middle" font-size="9.8" font-weight="700" fill="#1E40AF">2. 同步本地 SSD</text>
  <text x="219" y="70" text-anchor="middle" font-size="9" fill="#374151">tar/SSH 二进制流</text>
  <text x="219" y="84" text-anchor="middle" font-size="8.6" class="mono" fill="#6B7280">active_data/</text>

  <rect x="304" y="34" width="122" height="66" rx="6" fill="#FFFFFF" stroke="#2563EB" stroke-width="1.5"/>
  <text x="365" y="54" text-anchor="middle" font-size="9.8" font-weight="700" fill="#1E40AF">3. 候选索引构建</text>
  <text x="365" y="70" text-anchor="middle" font-size="9" fill="#374151">BGE(CPU) + BM25</text>
  <text x="365" y="84" text-anchor="middle" font-size="8.6" class="mono" fill="#6B7280">rag_store_cand/</text>

  <rect x="450" y="34" width="122" height="66" rx="6" fill="#FFFFFF" stroke="#374151" stroke-width="1.5"/>
  <text x="511" y="54" text-anchor="middle" font-size="9.8" font-weight="700" fill="#111827">4. 唤醒与评测</text>
  <text x="511" y="70" text-anchor="middle" font-size="9" fill="#374151">Ollama + 24题门禁</text>
  <text x="511" y="84" text-anchor="middle" font-size="8.6" class="mono" fill="#6B7280">eval_cand_*.json</text>

  <!-- Gate diamond/box -->
  <rect x="596" y="30" width="142" height="74" rx="6" fill="#FFFBEB" stroke="#D97706" stroke-width="1.8"/>
  <text x="667" y="50" text-anchor="middle" font-size="10" font-weight="700" fill="#92400E">5. 质量门禁判定</text>
  <text x="667" y="67" text-anchor="middle" font-size="8.8" class="mono" fill="#78350F">rate &gt;= current</text>
  <text x="667" y="81" text-anchor="middle" font-size="8.8" class="mono" fill="#78350F">violations == 0</text>
  <text x="667" y="95" text-anchor="middle" font-size="8.4" fill="#92400E">(含否定词窗口检测)</text>

  <!-- Outcomes -->
  <rect x="762" y="22" width="138" height="36" rx="5" fill="#ECFDF5" stroke="#059669" stroke-width="1.5"/>
  <text x="831" y="38" text-anchor="middle" font-size="9.4" font-weight="700" fill="#065F46">PASS · 原子晋升</text>
  <text x="831" y="51" text-anchor="middle" font-size="8.3" class="mono" fill="#047857">prev←store←cand</text>

  <rect x="762" y="70" width="138" height="36" rx="5" fill="#FEF2F2" stroke="#DC2626" stroke-width="1.5"/>
  <text x="831" y="86" text-anchor="middle" font-size="9.4" font-weight="700" fill="#991B1B">FAIL · 丢弃保留旧版</text>
  <text x="831" y="99" text-anchor="middle" font-size="8.3" class="mono" fill="#991B1B">rm rag_store_cand</text>

  <!-- Arrows -->
  <line x1="134" y1="67" x2="156" y2="67" stroke="#374151" stroke-width="1.5" marker-end="url(#arr)"/>
  <line x1="280" y1="67" x2="302" y2="67" stroke="#2563EB" stroke-width="1.5" marker-end="url(#arrBlue)"/>
  <line x1="426" y1="67" x2="448" y2="67" stroke="#374151" stroke-width="1.5" marker-end="url(#arr)"/>
  <line x1="572" y1="67" x2="594" y2="67" stroke="#D97706" stroke-width="1.5" marker-end="url(#arrAmber)"/>
  <path d="M 738 52 L 760 40" fill="none" stroke="#059669" stroke-width="1.6" marker-end="url(#arrGreen)"/>
  <path d="M 738 82 L 760 88" fill="none" stroke="#DC2626" stroke-width="1.6" marker-end="url(#arrRed)"/>

  <!-- Bottom Left: Progression chart -->
  <rect x="12" y="128" width="470" height="162" rx="8" fill="#F8FAFC" stroke="#CBD5E1" stroke-width="1.4"/>
  <text x="28" y="150" font-size="11.2" font-weight="700" fill="#111827">迭代效果跃迁（qwen3.5:4b · 24 题冻结评估集）</text>
  <line x1="48" y1="262" x2="458" y2="262" stroke="#9CA3AF" stroke-width="1.2"/>
  <text x="40" y="265" text-anchor="end" font-size="8.2" fill="#6B7280">0%</text>
  <text x="40" y="{262-bh(50)+3}" text-anchor="end" font-size="8.2" fill="#6B7280">50%</text>
  <text x="40" y="{262-bh(100)+3}" text-anchor="end" font-size="8.2" fill="#6B7280">100%</text>

  <!-- Baseline 20.8% -->
  <rect x="76" y="{262-bh(20.8)}" width="74" height="{bh(20.8)}" rx="3" fill="#94A3B8"/>
  <text x="113" y="{262-bh(20.8)-5}" text-anchor="middle" font-size="10" font-weight="700" fill="#334155">20.8%</text>
  <text x="113" y="278" text-anchor="middle" font-size="9.2" font-weight="700" fill="#374151">Day 2 基座</text>

  <!-- Day 4 RAG 70.8% -->
  <rect x="196" y="{262-bh(70.8)}" width="74" height="{bh(70.8)}" rx="3" fill="#2563EB"/>
  <text x="233" y="{262-bh(70.8)-5}" text-anchor="middle" font-size="10" font-weight="700" fill="#1E40AF">70.8%</text>
  <text x="233" y="278" text-anchor="middle" font-size="9.2" font-weight="700" fill="#374151">Day 4 RAG</text>

  <!-- Day 5 Gated RAG 83.3% -->
  <rect x="316" y="{262-bh(83.3)}" width="74" height="{bh(83.3)}" rx="3" fill="#059669"/>
  <text x="353" y="{262-bh(83.3)-5}" text-anchor="middle" font-size="10.2" font-weight="700" fill="#065F46">83.3% ★</text>
  <text x="353" y="278" text-anchor="middle" font-size="9.2" font-weight="700" fill="#065F46">Day 5 门控</text>

  <text x="412" y="210" font-size="9" font-weight="700" fill="#065F46">hit 90.6%</text>
  <text x="412" y="226" font-size="9" font-weight="700" fill="#065F46">幻觉 0/24</text>
  <text x="412" y="242" font-size="8.6" fill="#1E40AF">前沿 25→100%</text>

  <!-- Bottom Right: Rollback & Archive -->
  <rect x="500" y="128" width="400" height="162" rx="8" fill="#F8FAFC" stroke="#CBD5E1" stroke-width="1.4"/>
  <text x="518" y="150" font-size="11.2" font-weight="700" fill="#111827">安全回滚与报告归档（实测验证通过）</text>

  <rect x="518" y="164" width="364" height="46" rx="5" fill="#FFFFFF" stroke="#93C5FD"/>
  <text x="700" y="183" text-anchor="middle" font-size="9.8" font-weight="700" fill="#1E40AF">一键回滚命令（保留上一版快照）</text>
  <text x="700" y="199" text-anchor="middle" font-size="9.3" class="mono" fill="#111827">py pipeline/run_pipeline.py --rollback</text>

  <rect x="518" y="220" width="364" height="56" rx="5" fill="#ECFDF5" stroke="#86EFAC"/>
  <text x="700" y="239" text-anchor="middle" font-size="9.6" font-weight="700" fill="#065F46">NAS 归档路径（每次门禁自动回传）</text>
  <text x="700" y="255" text-anchor="middle" font-size="8.9" class="mono" fill="#1F2937">~/local_ai_data/artifacts/pipeline_runs/</text>
  <text x="700" y="269" text-anchor="middle" font-size="8.6" fill="#475569">gate_20261226_020344.json · promoted=true</text>
</svg>
"""
    return wrap_html(
        "图 10 · Day 5 自动化流水线、质量门禁与一键回滚",
        "实测验证：严格过滤剪枝 8 篇误召、总通过率提升至 83.3%（0 幻觉），并完成原子晋升与回滚测试",
        svg, w, h
    ), w, h


def render_all():
    browser = find_browser()
    diagrams = [
        ("01_three_node_architecture", d01_three_node),
        ("02_dual_domain_decoupling", d02_dual_domain),
        ("03_roadmap_pipeline", d03_roadmap),
        ("04_remote_ssh_tunnel", d04_remote_ssh_tunnel),
        ("05_disk_ram_before_after", d05_disk_ram),
        ("06_vram_perf_benchmark", d06_vram_perf),
        ("07_wsl_proxy_sleep_pitfalls", d07_wsl_pitfalls),
        ("08_data_pipeline_day3", d08_data_pipeline),
        ("09_day4_rag_qlora_results", d09_day4_eval_matrix),
        ("10_day5_automation_gate", d10_automation_gate),
    ]
    for name, fn in diagrams:
        html, w, h = fn()
        html_path = SRC_DIR / f"{name}.html"
        png_path = OUT_DIR / f"{name}.png"
        html_path.write_text(html, encoding="utf-8")
        cmd = [
            str(browser),
            "--headless=new",
            "--disable-gpu",
            "--hide-scrollbars",
            f"--window-size={w},{h}",
            "--force-device-scale-factor=2",
            "--default-background-color=ffffffff",
            f"--screenshot={png_path}",
            html_path.as_uri(),
        ]
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        print(f"RENDERED: {png_path.name} ({png_path.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    render_all()
