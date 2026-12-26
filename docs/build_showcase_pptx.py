#!/usr/bin/env python3
"""Build polished 14-slide 16:9 PowerPoint showcase for Local_AI project.

Output:
  docs/Local_AI_Project_Showcase.pptx

Privacy / Security:
  Uses placeholders only (<LAPTOP_TS_IP>, <GPU_HOST_TS_IP>, <NAS_USER>, etc.).
  Uses the pre-cropped, privacy-safe workbench screenshot (`workbench_demo_cropped.png`).
"""

from __future__ import annotations

from pathlib import Path
from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

# Paths (repo-relative, portable across machines)
ROOT = Path(__file__).resolve().parent.parent
DIAGRAMS_DIR = ROOT / "docs" / "diagrams"
OUT_PPTX = ROOT / "docs" / "Local_AI_Project_Showcase.pptx"
CROPPED_SHOT = DIAGRAMS_DIR / "workbench_demo_cropped.png"

# Palette (modern restrained slate/navy engineering aesthetic)
NAVY = RGBColor(0x0F, 0x17, 0x2A)       # #0F172A Cover & headers
DARK = RGBColor(0x11, 0x18, 0x27)       # #111827 Strong titles
SLATE_700 = RGBColor(0x33, 0x41, 0x55)  # #334155 Body
SLATE_500 = RGBColor(0x64, 0x74, 0x8B)  # #64748B Captions / muted
SLATE_300 = RGBColor(0xCB, 0xD5, 0xE1)  # #CBD5E1 Light lines
SLATE_200 = RGBColor(0xE2, 0xE8, 0xF0)  # #E2E8F0 Borders
BG_LIGHT = RGBColor(0xF8, 0xFA, 0xFC)   # #F8FAFC Slide background
WHITE = RGBColor(0xFF, 0xFF, 0xFF)

BLUE = RGBColor(0x1E, 0x40, 0xAF)       # #1E40AF Primary PE / Inference
BLUE_LIGHT = RGBColor(0xEF, 0xF6, 0xFF) # #EFF6FF
BLUE_BDR = RGBColor(0xBF, 0xDB, 0xFE)   # #BFDBFE

GREEN = RGBColor(0x04, 0x78, 0x57)      # #047857 Verified / NAS / Promoted
GREEN_LIGHT = RGBColor(0xEC, 0xFD, 0xF5)# #ECFDF5
GREEN_BDR = RGBColor(0xA7, 0xF3, 0xD0)  # #A7F3D0

AMBER = RGBColor(0xB4, 0x53, 0x09)      # #B45309 Gate / Roadmap / Warning
AMBER_LIGHT = RGBColor(0xFF, 0xFB, 0xEB)# #FFFBEB
AMBER_BDR = RGBColor(0xFC, 0xD3, 0x4D)  # #FCD34D

ROSE = RGBColor(0xB9, 0x1C, 0x1C)       # #B91C1C Limitation / Boundary
ROSE_LIGHT = RGBColor(0xFE, 0xF2, 0xF2) # #FEF2F2
ROSE_BDR = RGBColor(0xFE, 0xCA, 0xCA)   # #FECACA

PURPLE = RGBColor(0x5B, 0x21, 0xB6)     # #5B21B6 Multimodal future
PURPLE_LIGHT = RGBColor(0xF5, 0xF3, 0xFF)
PURPLE_BDR = RGBColor(0xDD, 0xD6, 0xFE)

FONT_CN = "Microsoft YaHei"
FONT_MONO = "Consolas"
SLIDE_W = Inches(13.333)
SLIDE_H = Inches(7.5)
TOTAL_SLIDES = 14


def prepare_cropped_shot() -> Path:
    if not CROPPED_SHOT.exists():
        raise FileNotFoundError(f"Missing sanitized screenshot: {CROPPED_SHOT}")
    return CROPPED_SHOT


def set_bg(slide, color: RGBColor) -> None:
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = color


def add_rect(
    slide,
    x: float,
    y: float,
    w: float,
    h: float,
    fill_color: RGBColor | None = WHITE,
    border_color: RGBColor | None = SLATE_200,
    border_pt: float = 0.9,
    rounded: bool = True,
    radius: float = 0.04,
):
    shape_type = MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE
    shp = slide.shapes.add_shape(shape_type, Inches(x), Inches(y), Inches(w), Inches(h))
    if rounded:
        try:
            shp.adjustments[0] = radius
        except Exception:
            pass
    if fill_color is None:
        shp.fill.background()
    else:
        shp.fill.solid()
        shp.fill.fore_color.rgb = fill_color
    if border_color is None:
        shp.line.fill.background()
    else:
        shp.line.color.rgb = border_color
        shp.line.width = Pt(border_pt)
    shp.shadow.inherit = False
    return shp


def add_text(
    slide,
    x: float,
    y: float,
    w: float,
    h: float,
    text: str,
    size: float = 12,
    bold: bool = False,
    color: RGBColor = DARK,
    font_name: str = FONT_CN,
    align=PP_ALIGN.LEFT,
    valign=MSO_ANCHOR.TOP,
    line_spacing: float = 1.18,
    margin_lr: float = 0.04,
    margin_tb: float = 0.02,
):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = valign
    tf.margin_left = Inches(margin_lr)
    tf.margin_right = Inches(margin_lr)
    tf.margin_top = Inches(margin_tb)
    tf.margin_bottom = Inches(margin_tb)
    lines = text.split("\n")
    for idx, line in enumerate(lines):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = line_spacing
        r = p.add_run()
        r.text = line
        r.font.name = font_name
        r.font.size = Pt(size)
        r.font.bold = bold
        r.font.color.rgb = color
    return tb


def add_rich_bullets(
    slide,
    x: float,
    y: float,
    w: float,
    h: float,
    items: list[tuple[str, str]],
    size: float = 10.5,
    lead_color: RGBColor = DARK,
    body_color: RGBColor = SLATE_700,
    space_after: float = 6,
    line_spacing: float = 1.22,
    bullet_char: str = "• ",
    bullet_color: RGBColor = BLUE,
):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = Inches(0.02)
    tf.margin_right = Inches(0.02)
    tf.margin_top = Inches(0.01)
    tf.margin_bottom = Inches(0.01)
    for idx, (lead, body) in enumerate(items):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        p.space_after = Pt(space_after)
        p.line_spacing = line_spacing
        if bullet_char:
            rb = p.add_run()
            rb.text = bullet_char
            rb.font.name = FONT_CN
            rb.font.size = Pt(size)
            rb.font.bold = True
            rb.font.color.rgb = bullet_color
        if lead:
            rl = p.add_run()
            rl.text = lead
            rl.font.name = FONT_CN
            rl.font.size = Pt(size)
            rl.font.bold = True
            rl.font.color.rgb = lead_color
        if body:
            rt = p.add_run()
            rt.text = body
            rt.font.name = FONT_CN
            rt.font.size = Pt(size)
            rt.font.bold = False
            rt.font.color.rgb = body_color
    return tb


def add_pill(
    slide,
    x: float,
    y: float,
    w: float,
    h: float,
    label: str,
    fill_color: RGBColor,
    text_color: RGBColor,
    border_color: RGBColor | None = None,
    size: float = 9.5,
    bold: bool = True,
):
    shp = add_rect(
        slide,
        x,
        y,
        w,
        h,
        fill_color=fill_color,
        border_color=border_color,
        border_pt=0.75,
        rounded=True,
        radius=0.45,
    )
    add_text(
        slide,
        x,
        y,
        w,
        h,
        label,
        size=size,
        bold=bold,
        color=text_color,
        align=PP_ALIGN.CENTER,
        valign=MSO_ANCHOR.MIDDLE,
        margin_lr=0.04,
        margin_tb=0.0,
    )
    return shp


def add_picture_fit(
    slide, img_path: Path, x: float, y: float, max_w: float, max_h: float, frame: bool = False
):
    with Image.open(img_path) as im:
        iw, ih = im.size
    ratio = iw / ih
    box_ratio = max_w / max_h
    if ratio >= box_ratio:
        fw = max_w
        fh = max_w / ratio
    else:
        fh = max_h
        fw = max_h * ratio
    px = x + (max_w - fw) / 2
    py = y + (max_h - fh) / 2
    if frame:
        add_rect(slide, px - 0.04, py - 0.04, fw + 0.08, fh + 0.08, WHITE, SLATE_200, 1.0, True, 0.02)
    return slide.shapes.add_picture(str(img_path), Inches(px), Inches(py), Inches(fw), Inches(fh))


def add_chrome(slide, page_num: int, eyebrow: str, title: str, subtitle: str, accent: RGBColor = BLUE):
    set_bg(slide, BG_LIGHT)
    # Top accent bars
    add_rect(slide, 0, 0, 13.333, 0.06, SLATE_200, None, 0, rounded=False)
    add_rect(slide, 0, 0, 3.2, 0.06, accent, None, 0, rounded=False)

    # Eyebrow pill
    add_pill(
        slide,
        0.55,
        0.24,
        2.35,
        0.27,
        eyebrow,
        BLUE_LIGHT if accent == BLUE else (GREEN_LIGHT if accent == GREEN else (AMBER_LIGHT if accent == AMBER else PURPLE_LIGHT)),
        accent,
        None,
        size=9.0,
        bold=True,
    )
    # Title & subtitle
    add_text(slide, 0.55, 0.54, 12.23, 0.44, title, size=22.5, bold=True, color=DARK)
    add_text(slide, 0.55, 0.96, 12.23, 0.30, subtitle, size=11.5, bold=False, color=SLATE_500)
    # Thin divider
    add_rect(slide, 0.55, 1.29, 12.23, 0.015, SLATE_200, None, 0, rounded=False)

    # Footer
    add_rect(slide, 0.55, 7.03, 12.23, 0.012, SLATE_200, None, 0, rounded=False)
    add_text(
        slide,
        0.55,
        7.08,
        8.5,
        0.28,
        "Local_AI  ·  消费级硬件上的双专家本地大模型与自动化系统  ·  已脱敏工程展示",
        size=8.5,
        color=SLATE_500,
    )
    add_text(
        slide,
        11.2,
        7.08,
        1.58,
        0.28,
        f"{page_num} / {TOTAL_SLIDES}",
        size=8.8,
        bold=True,
        color=SLATE_500,
        align=PP_ALIGN.RIGHT,
    )


def build_deck() -> Path:
    shot_path = prepare_cropped_shot()
    prs = Presentation()
    prs.slide_width = SLIDE_W
    prs.slide_height = SLIDE_H
    # Scrub default python-pptx template metadata before publishing
    prs.core_properties.author = "Local_AI Open Source Project"
    prs.core_properties.last_modified_by = ""
    prs.core_properties.title = "Local_AI Project Showcase"
    prs.core_properties.subject = "Dual-Expert Local LLM & Automation System"
    prs.core_properties.comments = ""
    blank = prs.slide_layouts[6]

    # =========================================================================
    # SLIDE 1 — Cover
    # =========================================================================
    s = prs.slides.add_slide(blank)
    set_bg(s, NAVY)

    # Subtle right-side geometric motif (layered abstract architecture cards)
    add_rect(s, 8.95, 0.85, 3.75, 4.95, RGBColor(0x17, 0x25, 0x54), RGBColor(0x1E, 0x3A, 0x8A), 1.2, True, 0.04)
    add_rect(s, 9.28, 1.25, 3.10, 1.15, RGBColor(0x0F, 0x17, 0x2A), RGBColor(0x3B, 0x82, 0xF6), 1.0, True, 0.06)
    add_text(s, 9.48, 1.43, 2.7, 0.30, "办公笔记本  ·  控制端", size=11, bold=True, color=RGBColor(0x93, 0xC5, 0xFD))
    add_text(s, 9.48, 1.76, 2.7, 0.48, "Tailscale + SSH 隧道\n127.0.0.1:8788 / 11435", size=9.5, color=SLATE_300, font_name=FONT_MONO)

    add_rect(s, 9.28, 2.68, 3.10, 1.25, RGBColor(0x06, 0x4E, 0x3B), RGBColor(0x10, 0xB9, 0x81), 1.0, True, 0.06)
    add_text(s, 9.48, 2.86, 2.7, 0.30, "UGREEN NAS  ·  数据调度", size=11, bold=True, color=RGBColor(0x6E, 0xE7, 0xB7))
    add_text(s, 9.48, 3.19, 2.7, 0.56, "7×24 归档 /volume1\n周一 10:30 自动采集去重", size=9.5, color=RGBColor(0xD1, 0xFA, 0xE5))

    add_rect(s, 9.28, 4.21, 3.10, 1.28, RGBColor(0x1E, 0x3A, 0x8A), RGBColor(0x60, 0xA5, 0xFA), 1.0, True, 0.06)
    add_text(s, 9.48, 4.39, 2.7, 0.30, "RTX 4060 Ti 8GB  ·  算力节点", size=11, bold=True, color=WHITE)
    add_text(s, 9.48, 4.72, 2.7, 0.56, "Ollama v0.40 + 混合 RAG\nQLoRA 微调与门禁晋升", size=9.5, color=RGBColor(0xDB, 0xEA, 0xFE))

    # Top accent bar on cover
    add_rect(s, 0.72, 1.18, 1.15, 0.08, RGBColor(0x3B, 0x82, 0xF6), None, 0, rounded=False)
    add_pill(s, 0.72, 1.46, 3.3, 0.34, "项目阶段汇报  ·  Day 0–6 闭环已落地", RGBColor(0x1E, 0x29, 0x3B), RGBColor(0x93, 0xC5, 0xFD), RGBColor(0x33, 0x41, 0x55), size=10)

    add_text(s, 0.72, 2.02, 7.8, 1.2, "Local_AI\n个人双专家本地大模型系统", size=38, bold=True, color=WHITE, line_spacing=1.18)
    add_text(
        s,
        0.72,
        3.56,
        7.6,
        0.92,
        "基于消费级 RTX 4060 Ti 8GB 与 UGREEN NAS 构建：\n电力电子知乎硬核创作专家  ×  UGOS Pro NAS 运维与数据质检助手\n实现从数据采集、RAG/QLoRA 训练、质量门禁到全自动周更的工程闭环",
        size=13.5,
        color=RGBColor(0xCB, 0xD5, 0xE1),
        line_spacing=1.45,
    )

    # Bottom 4 KPI cards on cover
    kpis = [
        ("83.3%", "严格门禁通过率", "基座仅 20.8% (+62.5 pp)", RGBColor(0x34, 0xD3, 0x99)),
        ("76.9 tok/s", "qwen3.5:4b 稳态吞吐", "4060 Ti 100% GPU 推理", RGBColor(0x60, 0xA5, 0xFA)),
        ("0 / 24", "门禁幻觉违例数", "否定窗口防误判实测验证", RGBColor(0xFB, 0xBF, 0x24)),
        ("3 节点", "周一零接触全自动闭环", "10:30 / 10:45 / 11:00 串联", RGBColor(0xA7, 0x8B, 0xFA)),
    ]
    for i, (num, lbl, sub, col) in enumerate(kpis):
        kx = 0.72 + i * 3.03
        add_rect(s, kx, 5.98, 2.82, 1.05, RGBColor(0x1E, 0x29, 0x3B), RGBColor(0x33, 0x41, 0x55), 0.9, True, 0.06)
        add_text(s, kx + 0.18, 6.10, 2.46, 0.36, num, size=20, bold=True, color=col)
        add_text(s, kx + 0.18, 6.48, 2.46, 0.24, lbl, size=10.5, bold=True, color=WHITE)
        add_text(s, kx + 0.18, 6.72, 2.46, 0.22, sub, size=8.5, color=SLATE_300)

    # =========================================================================
    # SLIDE 2 — Background, Pain Points & Dual Goals
    # =========================================================================
    s = prs.slides.add_slide(blank)
    add_chrome(
        s,
        2,
        "01 · 项目背景与目标",
        "为什么在消费级硬件上自建双专家本地模型？",
        "用低成本现有设备解决隐私、领域幻觉与长期自动化更新三大核心诉求",
        BLUE,
    )

    # Left: Pain points card
    add_rect(s, 0.55, 1.55, 5.45, 4.42, WHITE, SLATE_200, 1.0, False)
    add_rect(s, 0.55, 1.55, 5.45, 0.46, DARK, None, 0, rounded=False)
    add_text(s, 0.75, 1.63, 5.05, 0.30, "核心痛点与建设动机", size=13, bold=True, color=WHITE)
    add_rich_bullets(
        s,
        0.78,
        2.22,
        5.0,
        3.55,
        [
            ("通用模型幻觉严重：", "未经领域约束的 4B/8B 模型在 SiC 寄生电容、驱动电阻及 UGOS Pro 虚拟化命令上极易一本正经地胡说。"),
            ("隐私与数据隔离需求：", "NAS 运维日志、内网拓扑与个人工程笔记严禁上传至公有云，必须全链路私有化部署。"),
            ("算力与便携性失衡：", "日常办公笔记本性能较弱；但家庭 RTX 4060 Ti 8GB 主机与 7×24 运行的 NAS 处于闲置状态。"),
            ("拒绝“一次性玩具”：", "需要一套可长期投递文献、自动清洗质检、可评估可回滚的持续演进工程体系。"),
        ],
        size=11.0,
        space_after=13,
        line_spacing=1.32,
        bullet_color=ROSE,
    )

    # Right top: Domain A
    add_rect(s, 6.28, 1.55, 6.50, 2.10, WHITE, BLUE_BDR, 1.1, False)
    add_rect(s, 6.28, 1.55, 0.12, 2.10, BLUE, None, 0, rounded=False)
    add_pill(s, 6.58, 1.72, 1.65, 0.28, "业务域 A · 内容输出", BLUE_LIGHT, BLUE, BLUE_BDR, size=9)
    add_text(s, 8.38, 1.71, 4.2, 0.30, "电力电子硬核知乎创作专家", size=14, bold=True, color=BLUE)
    add_rich_bullets(
        s,
        6.58,
        2.14,
        5.95,
        1.35,
        [
            ("基础与拓扑：", "Buck/Boost/LLC/DAB、磁件损耗、SiC/GaN 物理与 EMI 规则。"),
            ("前沿跟踪：", "arXiv 电力电子最新论文（48V / SST / PINN / WBG）持续入库。"),
            ("仿真与编程：", "PLECS / LTspice 收敛排坑、Python 数值计算、TI C2000 嵌入式。"),
        ],
        size=10.5,
        space_after=7,
        bullet_color=BLUE,
    )

    # Right bottom: Domain B
    add_rect(s, 6.28, 3.87, 6.50, 2.10, WHITE, GREEN_BDR, 1.1, False)
    add_rect(s, 6.28, 3.87, 0.12, 2.10, GREEN, None, 0, rounded=False)
    add_pill(s, 6.58, 4.04, 1.65, 0.28, "业务域 B · 后端运维", GREEN_LIGHT, GREEN, GREEN_BDR, size=9)
    add_text(s, 8.38, 4.03, 4.2, 0.30, "UGREEN NAS 运维与数据质检助手", size=14, bold=True, color=GREEN)
    add_rich_bullets(
        s,
        6.58,
        4.46,
        5.95,
        1.35,
        [
            ("UGOS Pro 专精：", "Docker、KVM/virsh、SSH StrictModes、Download Center 排障。"),
            ("数据后端质检：", "驱动 curation_agent 对新入库论文打分筛选，拦截噪音误召。"),
            ("安全红线 (HITL)：", "严格限定只读排查建议与命令草稿，高危操作必须人工复核执行。"),
        ],
        size=10.5,
        space_after=7,
        bullet_color=GREEN,
    )

    # Bottom principle strip
    add_rect(s, 0.55, 6.20, 12.23, 0.62, AMBER_LIGHT, AMBER_BDR, 1.0, True, 0.04)
    add_text(
        s,
        0.78,
        6.34,
        11.8,
        0.34,
        "实施原则：先以最小可用闭环验证「RAG 保事实 + QLoRA 保风格 + 自动门禁保质量」，再按真实短板迭代图文生成、语料扩容与量化蒸馏。",
        size=11.0,
        bold=True,
        color=AMBER,
        valign=MSO_ANCHOR.MIDDLE,
    )

    # =========================================================================
    # SLIDE 3 — Hardware & 3-Node Architecture
    # =========================================================================
    s = prs.slides.add_slide(blank)
    add_chrome(
        s,
        3,
        "02 · 整体系统架构",
        "三节点分工协作与物理安全边界",
        "算力、存储与控制彻底解耦；所有管理与推理流量严格收敛在 LAN 与 Tailscale 私有加密网内",
        BLUE,
    )

    add_picture_fit(s, DIAGRAMS_DIR / "01_three_node_architecture.png", 0.55, 1.40, 12.23, 4.48, frame=True)

    # Bottom 3 hardware spec cards
    specs = [
        ("办公笔记本（控制端）", "Windows · Tailscale 便携终端", "零本地大模型算力负担；通过 SSH 隧道访问 127.0.0.1:8788 / 11435，每周一 11:00 执行健康抽检。", DARK, SLATE_200),
        ("UGREEN NAS DXP4800（数据调度）", "4 vCPU · 7.5 GiB RAM · /volume1 3.6 TB (~1.6 TB 可用)", "工作日 10:00–23:00 / 周末 12:00–23:00 运行；负责原始语料归档、Artifact 冷备与每周一 10:30 采集。", GREEN, GREEN_BDR),
        ("GPU 主机（推理与训练算力）", "i7-14700KF · 15.72 GB RAM · RTX 4060 Ti 8188 MiB", "WSL2 Ubuntu 24.04 迁至 D 盘，限额 10 GB RAM + 12 GB Swap；本地 SSD 缓存加速 RAG 与 QLoRA 训练。", BLUE, BLUE_BDR),
    ]
    for i, (t, m, d, acc, bdr) in enumerate(specs):
        cx = 0.55 + i * 4.16
        add_rect(s, cx, 6.00, 3.91, 0.92, WHITE, bdr, 0.9, False)
        add_rect(s, cx, 6.00, 0.08, 0.92, acc, None, 0, rounded=False)
        add_text(s, cx + 0.16, 6.06, 3.66, 0.24, t, size=10.5, bold=True, color=acc)
        add_text(s, cx + 0.16, 6.30, 3.66, 0.20, m, size=8.3, bold=True, color=SLATE_500, font_name=FONT_MONO)
        add_text(s, cx + 0.16, 6.50, 3.66, 0.36, d, size=8.3, color=SLATE_700, line_spacing=1.18)

    # =========================================================================
    # SLIDE 4 — Dual Domain Decoupling
    # =========================================================================
    s = prs.slides.add_slide(blank)
    add_chrome(
        s,
        4,
        "02 · 架构设计理念",
        "双业务解耦：「RAG 保事实 + QLoRA 保风格」",
        "共享单基座节省 8GB 显存与 D 盘空间；知识库集合与安全闸门严格物理隔离",
        GREEN,
    )

    add_picture_fit(s, DIAGRAMS_DIR / "02_dual_domain_decoupling.png", 0.55, 1.42, 12.23, 4.55, frame=True)

    # Bottom 2 insight cards
    add_rect(s, 0.55, 6.08, 5.95, 0.80, BLUE_LIGHT, BLUE_BDR, 0.9, True, 0.04)
    add_text(s, 0.75, 6.17, 5.55, 0.24, "关键决策：禁止直接将抓取网页裸喂微调", size=10.5, bold=True, color=BLUE)
    add_text(s, 0.75, 6.42, 5.55, 0.38, "事实与参数变化快，交由 CPU 端 bge-small-zh-v1.5 + BM25 混合 RAG 动态溯源；QLoRA 仅用于固化知乎结构、LaTeX 排版与工程表达风格，防止灾难性遗忘。", size=9.0, color=SLATE_700, line_spacing=1.22)

    add_rect(s, 6.83, 6.08, 5.95, 0.80, AMBER_LIGHT, AMBER_BDR, 0.9, True, 0.04)
    add_text(s, 7.03, 6.17, 5.55, 0.24, "运维安全红线：人工在环（HITL）确认制", size=10.5, bold=True, color=AMBER)
    add_text(s, 7.03, 6.42, 5.55, 0.38, "NAS 模式强制隔离至 kb_nas_ops，绝不赋予 4B/8B 本地模型自主 SSH 执行、sudo 提权或删除卷的权限；变更类命令必须附带风险说明与回滚步骤。", size=9.0, color=SLATE_700, line_spacing=1.22)

    # =========================================================================
    # SLIDE 5 — Remote Access & Host Resource Tuning
    # =========================================================================
    s = prs.slides.add_slide(blank)
    add_chrome(
        s,
        5,
        "03 · 远程接入与资源治理",
        "零公网暴露 SSH 隧道与 16GB 宿主机稳定性加固",
        "收口唯一 22/tcp 密钥入口；迁移 WSL2 至 D 盘并分离物理内存与虚拟交换分区",
        BLUE,
    )

    add_picture_fit(s, DIAGRAMS_DIR / "04_remote_ssh_tunnel.png", 0.55, 1.42, 12.23, 2.75, frame=True)
    add_picture_fit(s, DIAGRAMS_DIR / "05_disk_ram_before_after.png", 0.55, 4.28, 8.35, 2.60, frame=True)

    # Right status update card (Day 6 verified numbers!)
    add_rect(s, 9.10, 4.28, 3.68, 2.60, WHITE, GREEN_BDR, 1.0, False)
    add_rect(s, 9.10, 4.28, 3.68, 0.40, GREEN, None, 0, rounded=False)
    add_text(s, 9.28, 4.35, 3.32, 0.26, "最新验证状态（Day 6）", size=11, bold=True, color=WHITE)
    add_rich_bullets(
        s,
        9.28,
        4.78,
        3.32,
        1.98,
        [
            ("备份已迁 NAS：", "原 WSL2 备份归档 (34.45 GB) 已迁至 NAS，当前 C: 59.4 GB、D: 75.4 GB 可用。"),
            ("SSH 强加固：", "禁用密码登录（PasswordAuth no）；防火墙仅放行 <LAPTOP_TS_IP> 与局域网。"),
            ("防爆内存：", "WSL2 硬顶 10 GB RAM + D 盘 12 GB Swap，启用 autoMemoryReclaim=gradual。"),
        ],
        size=9.3,
        space_after=8,
        line_spacing=1.25,
        bullet_color=GREEN,
    )

    # =========================================================================
    # SLIDE 6 — Model Selection & 4060 Ti Benchmark
    # =========================================================================
    s = prs.slides.add_slide(blank)
    add_chrome(
        s,
        6,
        "04 · 推理引擎与模型选型",
        "RTX 4060 Ti 8GB 显存边界实测与模型自适应配置",
        "淘汰溢出显存的旧模型，升级 Ollama v0.40.25；部署无截断输出与自适应上下文窗口",
        BLUE,
    )

    add_picture_fit(s, DIAGRAMS_DIR / "06_vram_perf_benchmark.png", 0.55, 1.40, 12.23, 4.16, frame=True)

    # Bottom 3 adaptive model config cards (highlighting our newly deployed upgrade!)
    mcards = [
        ("qwen3.5:4b  ·  主力创作模型", "5134 / 8188 MiB  ·  余量 2816 MiB", "自适应 num_ctx = 16384\n稳态 76.9 tok/s（比 8B 快 ~51%）\n默认关闭 think 防吞正文", GREEN, GREEN_LIGHT, GREEN_BDR),
        ("qwen3:8b  ·  对照与复杂推理", "6830 / 8188 MiB  ·  余量 1120 MiB", "自适应 num_ctx = 6144\n稳态 50.8 tok/s · TTFT 0.04–0.12s\n用于深度对比与难例复核", BLUE, BLUE_LIGHT, BLUE_BDR),
        ("localai-pe-v1 + 双保险熔断", "1.7B QLoRA 微调  ·  num_ctx = 8192", "num_predict = -1（不人为截断长文）\n后端 HTTP 300s 超时熔断保护\n前端新增「停止生成」AbortController", AMBER, AMBER_LIGHT, AMBER_BDR),
    ]
    for i, (h, m, b, col, fill, bdr) in enumerate(mcards):
        mx = 0.55 + i * 4.16
        add_rect(s, mx, 5.72, 3.91, 1.18, fill, bdr, 0.95, True, 0.04)
        add_text(s, mx + 0.16, 5.81, 3.6, 0.24, h, size=10.5, bold=True, color=col)
        add_text(s, mx + 0.16, 6.06, 3.6, 0.20, m, size=8.4, bold=True, color=SLATE_700, font_name=FONT_MONO)
        add_text(s, mx + 0.16, 6.29, 3.6, 0.56, b, size=8.7, color=SLATE_700, line_spacing=1.24)

    # =========================================================================
    # SLIDE 7 — Data Pipeline & Anti-Leakage
    # =========================================================================
    s = prs.slides.add_slide(blank)
    add_chrome(
        s,
        7,
        "05 · 数据管道与防泄漏",
        "零依赖采集、幂等去重与三路物理分流",
        "全部清洗与归档运行在 NAS /volume1 上，通过 tar/SSH 同步至 GPU 主机本地 SSD 极速检索",
        GREEN,
    )

    add_picture_fit(s, DIAGRAMS_DIR / "08_data_pipeline_day3.png", 0.55, 1.44, 12.23, 4.46, frame=True)

    stats = [
        ("42 篇", "精选 arXiv 电力电子前沿", "强关键词过滤剪枝 8 篇误召噪音", BLUE),
        ("141 chunks", "4 大隔离向量知识库（Day 6）", "基础 7 · 前沿 85 · 仿真 29 · NAS 20", GREEN),
        ("24 题", "冻结评估集（零泄漏）", "leakage = 0 · secrets = 0 门禁校验", AMBER),
        ("5 类投递箱", "长期演进 Inbox 机制", "支持 PDF/MD/TXT SHA256 自动去重", PURPLE),
    ]
    for i, (num, lbl, sub, col) in enumerate(stats):
        sx = 0.55 + i * 3.12
        add_rect(s, sx, 6.02, 2.90, 0.86, WHITE, SLATE_200, 0.9, False)
        add_rect(s, sx, 6.02, 2.90, 0.06, col, None, 0, rounded=False)
        add_text(s, sx + 0.14, 6.14, 2.62, 0.28, num, size=16.5, bold=True, color=col)
        add_text(s, sx + 0.14, 6.44, 2.62, 0.20, lbl, size=9.2, bold=True, color=DARK)
        add_text(s, sx + 0.14, 6.64, 2.62, 0.18, sub, size=8.0, color=SLATE_500)

    # =========================================================================
    # SLIDE 8 — Day 4 Eval Matrix (RAG vs QLoRA)
    # =========================================================================
    s = prs.slides.add_slide(blank)
    add_chrome(
        s,
        8,
        "06 · 核心实验验证",
        "四组严格对照：证明 RAG 是消除领域幻觉的核心引擎",
        "24 题冻结评估集量化对比；1.7B 小模型挂载 RAG 即可逼近 4B+RAG 且速度更快",
        BLUE,
    )

    add_picture_fit(s, DIAGRAMS_DIR / "09_day4_rag_qlora_results.png", 0.55, 1.44, 12.23, 4.46, frame=True)

    # Progression bar across Day 2 -> Day 4 -> Day 5 -> Day 6
    add_rect(s, 0.55, 6.02, 12.23, 0.88, WHITE, SLATE_200, 0.9, True, 0.04)
    add_text(s, 0.78, 6.10, 11.8, 0.22, "迭代跃迁轨迹（严格自动门禁 · qwen3.5:4b · 24 题冻结集）", size=9.8, bold=True, color=DARK)
    steps_prog = [
        ("Day 2 基座", "20.8% (5/24)", "幻觉 3 条", SLATE_500, BG_LIGHT),
        ("Day 4 初版 RAG", "70.8% (17/24)", "人工复核 79.2%", BLUE, BLUE_LIGHT),
        ("Day 5 门禁晋升 ★", "83.3% (20/24)", "hit 90.6% · 幻觉 0", GREEN, GREEN_LIGHT),
        ("Day 6 候选拦截", "87.5% (21/24)", "违例 1 条自动阻断", AMBER, AMBER_LIGHT),
    ]
    for i, (stage, score, note, col, fill) in enumerate(steps_prog):
        px = 0.78 + i * 3.00
        add_rect(s, px, 6.35, 2.66, 0.46, fill, col, 0.9, True, 0.08)
        add_text(s, px + 0.12, 6.39, 1.25, 0.36, stage, size=8.6, bold=True, color=col, valign=MSO_ANCHOR.MIDDLE)
        add_text(s, px + 1.32, 6.37, 1.24, 0.22, score, size=9.5, bold=True, color=DARK, align=PP_ALIGN.RIGHT)
        add_text(s, px + 1.32, 6.58, 1.24, 0.19, note, size=7.6, color=SLATE_500, align=PP_ALIGN.RIGHT)
        if i < 3:
            add_text(s, px + 2.68, 6.39, 0.30, 0.36, "→", size=14, bold=True, color=SLATE_500, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)

    # =========================================================================
    # SLIDE 9 — Automation Pipeline & Weekly Schedule
    # =========================================================================
    s = prs.slides.add_slide(blank)
    add_chrome(
        s,
        9,
        "07 · 全自动无人值守闭环",
        "周一零笔记本介入自动化流水线、质量门禁与一键回滚",
        "调度时刻精准对齐 NAS 工作日开机时段（10:00–23:00）；新版本不达标自动丢弃并保留旧版快照",
        GREEN,
    )

    add_picture_fit(s, DIAGRAMS_DIR / "10_day5_automation_gate.png", 0.55, 1.42, 12.23, 3.88, frame=True)

    # Bottom horizontal Monday timeline strip
    add_rect(s, 0.55, 5.42, 12.23, 1.48, WHITE, SLATE_200, 0.95, True, 0.04)
    add_text(s, 0.78, 5.51, 11.7, 0.26, "每周一三节点自动联动时间轴（Asia/Shanghai）", size=11, bold=True, color=DARK)

    # Connector line
    add_rect(s, 1.75, 6.08, 9.8, 0.04, SLATE_300, None, 0, rounded=False)

    timeline = [
        ("10:30", "NAS · 采集与去重", "/etc/cron.d/local-ai-collect\n以非 root 用户执行 /usr/local/sbin\n落盘 /volume1 并 SQLite 去重", GREEN),
        ("10:45", "GPU 主机 · 拉取与门禁", "任务计划 LocalAI-WeeklySync\nLAN 只读私钥拉取 + curation_agent\n24 题评估：达标晋升 / 违例拦截", BLUE),
        ("11:00", "办公本 · 健康抽检", "local-ai-weekly-audit (自动任务)\n8 题漂移与幻觉抽检（基线 GREEN 8/8）\n归档 JSON 至 NAS 与本地 audits/", AMBER),
    ]
    for i, (tm, title_t, desc, col) in enumerate(timeline):
        tx = 0.80 + i * 4.02
        add_pill(s, tx, 5.84, 1.05, 0.36, tm, col, WHITE, None, size=11, bold=True)
        add_rect(s, tx + 1.15, 5.80, 2.68, 0.95, BG_LIGHT, col, 0.85, True, 0.05)
        add_text(s, tx + 1.28, 5.86, 2.44, 0.24, title_t, size=9.8, bold=True, color=col)
        add_text(s, tx + 1.28, 6.10, 2.44, 0.58, desc, size=8.0, color=SLATE_700, line_spacing=1.22)

    # =========================================================================
    # SLIDE 10 — Real Working Result Showcase
    # =========================================================================
    s = prs.slides.add_slide(blank)
    add_chrome(
        s,
        10,
        "08 · 当前阶段成果展示",
        "实机运行效果：Local_AI 双专家工作台与知乎草稿生成",
        "基于 qwen3.5:4b + 四库混合 RAG 实测生成 SiC MOSFET 硬核技术回答（已裁剪浏览器标签栏）",
        BLUE,
    )

    # Left: Real cropped screenshot inside subtle browser-like bezel
    add_rect(s, 0.55, 1.44, 8.15, 4.92, WHITE, SLATE_300, 1.1, False)
    add_rect(s, 0.55, 1.44, 8.15, 0.30, RGBColor(0xE2, 0xE8, 0xF0), None, 0, rounded=False)
    for j, c_dot in enumerate([RGBColor(0xEF, 0x44, 0x44), RGBColor(0xF5, 0x9E, 0x0B), RGBColor(0x10, 0xB9, 0x81)]):
        dot = s.shapes.add_shape(MSO_SHAPE.OVAL, Inches(0.70 + j * 0.20), Inches(1.53), Inches(0.11), Inches(0.11))
        dot.fill.solid()
        dot.fill.fore_color.rgb = c_dot
        dot.line.fill.background()
    add_text(s, 1.40, 1.47, 5.8, 0.24, "http://127.0.0.1:8788  ·  SSH 隧道本地访问（仅本机回环）", size=8.5, color=SLATE_500, font_name=FONT_MONO)

    add_picture_fit(s, shot_path, 0.63, 1.79, 7.99, 4.49, frame=False)

    # Caption under screenshot
    add_rect(s, 0.55, 6.44, 8.15, 0.44, GREEN_LIGHT, GREEN_BDR, 0.8, True, 0.04)
    add_text(
        s,
        0.72,
        6.50,
        7.82,
        0.32,
        "实测亮点：正确输出同耐压下 SiC 的 C_oss / C_rss / Q_g 低于 Si、dv/dt 诱发米勒误导通与 Kelvin Source 对策，并附 [来源: pe_fund:sic_gan_physics#0] (dense=0.7072)。",
        size=8.6,
        color=GREEN,
        valign=MSO_ANCHOR.MIDDLE,
    )

    # Right: 4 outcome cards
    outcomes = [
        ("无截断长文体验（最新升级）", "取消 token 硬上限（num_predict=-1），按模型自适应 num_ctx（4B→16K / 1.7B→8K / 8B→6K），配 300s 熔断与前端「停止生成」。", BLUE),
        ("全链路溯源与自动归档", "右侧实时显示 RAG 命中卡片与 dense 得分；每次生成正文自动保存至 ~/local_ai/drafts/，支持一键复制全文。", DARK),
        ("数据质检 Agent 实战", "curation_agent 自动评审 15 篇新论文仅耗时 21.6s（保留 12、驳回 3），拦截低相关噪音进入生产库。", GREEN),
        ("基线健康抽检全绿", "health_audit 首轮 8/8 通过（100%）、幻觉违例 0、引用率 100%、平均响应 3.05s（max 6.51s）。", AMBER),
    ]
    for i, (t, d, col) in enumerate(outcomes):
        oy = 1.44 + i * 1.38
        add_rect(s, 8.95, oy, 3.83, 1.24, WHITE, SLATE_200, 0.95, False)
        add_rect(s, 8.95, oy, 0.09, 1.24, col, None, 0, rounded=False)
        add_text(s, 9.16, oy + 0.12, 3.46, 0.26, t, size=10.5, bold=True, color=col)
        add_text(s, 9.16, oy + 0.42, 3.46, 0.72, d, size=9.0, color=SLATE_700, line_spacing=1.28)

    # =========================================================================
    # SLIDE 11 — Engineering Pitfalls & Solutions
    # =========================================================================
    s = prs.slides.add_slide(blank)
    add_chrome(
        s,
        11,
        "09 · 踩坑与工程复盘",
        "实战踩坑清单与已验证的根治方案",
        "记录 Windows / WSL2 / Ollama / UGOS Pro 跨平台联调中最具代表性的 6 个工程陷阱",
        AMBER,
    )

    pitfalls = [
        ("01", "WSL2 代理 502 与下载掉速", "环境坑", "现象：访问 127.0.0.1:11434 报 502，拉取模型掉速至 0.1 MB/s。", "根治：代码强制 ProxyHandler({}) 绕过代理；用 aria2c 走国内源直连达 30 MiB/s。", BLUE),
        ("02", "WSL2 空闲休眠杀进程", "稳定性", "现象：无交互窗口数分钟后 /tmp 清空、Ollama 停止响应。", "根治：工具迁入 ~/local_ai/tools/；SSH 隧道前台保活 + 后端自动拉起 Ollama。", GREEN),
        ("03", "Ollama Linux 不支持 MLX 量化", "训练坑", "现象：ollama create -q int4 报错 MLX runtime is not available。", "根治：稀疏克隆 llama.cpp 转换脚本与匹配 gguf-py，导出 F16 GGUF 成功导入。", DARK),
        ("04", "think 模式耗尽预算致正文空白", "推理坑", "现象：qwen3.5:4b 把 3200 tokens 全写在 thinking 里，正文区为空。", "根治：默认关闭 think + 折叠展示思考过程 + 升级 num_predict=-1 与停止按钮。", ROSE),
        ("05", "UGOS Pro cron 与开机时段陷阱", "NAS 坑", "现象：普通用户 crontab 权限拒绝且 Linger=no；早期 04:00 定时与关机冲突。", "根治：root 安装 /usr/local/sbin 脚本 + /etc/cron.d 降权执行，改至周一 10:30。", AMBER),
        ("06", "评估门禁「否定句」误判幻觉", "质检坑", "现象：模型正确写「禁止使用 time.sleep / 非容性区」反而触发黑名单。", "根治：引入否定窗口正则判断；后续运行精准拦截 eval_pef_04 真实违例。", PURPLE),
    ]
    for idx, (num, title_p, tag, prob, fix, col) in enumerate(pitfalls):
        col_i = idx % 3
        row_i = idx // 3
        px = 0.55 + col_i * 4.16
        py = 1.52 + row_i * 2.66
        add_rect(s, px, py, 3.91, 2.40, WHITE, SLATE_200, 0.95, False)
        add_rect(s, px, py, 3.91, 0.07, col, None, 0, rounded=False)
        add_pill(s, px + 0.18, py + 0.20, 0.46, 0.28, num, col, WHITE, None, size=9.5, bold=True)
        add_pill(s, px + 0.72, py + 0.20, 0.85, 0.28, tag, BG_LIGHT, col, col, size=8.5, bold=True)
        add_text(s, px + 0.18, py + 0.58, 3.55, 0.40, title_p, size=11.5, bold=True, color=DARK)
        add_rect(s, px + 0.18, py + 1.00, 3.55, 0.012, SLATE_200, None, 0, rounded=False)
        add_text(s, px + 0.18, py + 1.12, 3.55, 0.56, prob, size=9.0, color=SLATE_700, line_spacing=1.28)
        add_rect(s, px + 0.18, py + 1.72, 3.55, 0.54, BG_LIGHT, SLATE_200, 0.6, True, 0.05)
        add_text(s, px + 0.28, py + 1.78, 3.35, 0.44, fix, size=8.7, bold=True, color=col, line_spacing=1.24, valign=MSO_ANCHOR.MIDDLE)

    # =========================================================================
    # SLIDE 12 — Current Limitations & Text+Image Multimodal Upgrade
    # =========================================================================
    s = prs.slides.add_slide(blank)
    add_chrome(
        s,
        12,
        "10 · 局限与核心优化方向",
        "从「纯文字输出」迈向「图文结合」的技术创作流水线",
        "坦诚剖析当前短板，重点规划下一阶段自动配图、专项语料补齐与排版闭环能力",
        PURPLE,
    )

    # Left: Current limitations
    add_rect(s, 0.55, 1.50, 4.55, 5.32, WHITE, ROSE_BDR, 1.0, False)
    add_rect(s, 0.55, 1.50, 4.55, 0.44, ROSE, None, 0, rounded=False)
    add_text(s, 0.75, 1.58, 4.15, 0.28, "当前阶段主要局限", size=12, bold=True, color=WHITE)

    lims = [
        ("仅限纯文本与公式", "工作台当前仅生成 Markdown + LaTeX 文本，缺少电路拓扑图、仿真波形对比图与封面配图，知乎读者直观理解成本高。"),
        ("垂直专项语料缺口", "实测「Fab 厂谐波治理 / APF / IEEE 519」综述时，RAG 退回 LLC/Buck 通用卡片，需补充真实工程 PDF 语料。"),
        ("微调风格样本偏少", "localai-pe-v1 仅用 4 条种子范例完成闭环验证，尚未形成稳定可复刻的个人知乎行文腔调。"),
        ("多模态与算力边界", "尚未接入视觉模型（VLM）解析论文中的复杂图表；GPU 主机休眠唤醒仍偏手动。"),
    ]
    for i, (t, d) in enumerate(lims):
        ly = 2.12 + i * 1.15
        add_rect(s, 0.74, ly, 4.17, 1.00, ROSE_LIGHT, ROSE_BDR, 0.7, True, 0.04)
        add_text(s, 0.90, ly + 0.10, 3.85, 0.24, f"×  {t}", size=10.2, bold=True, color=ROSE)
        add_text(s, 0.90, ly + 0.36, 3.85, 0.56, d, size=8.6, color=SLATE_700, line_spacing=1.24)

    # Right: Visual Text+Image Pipeline Design
    add_rect(s, 5.38, 1.50, 7.40, 5.32, WHITE, PURPLE_BDR, 1.0, False)
    add_rect(s, 5.38, 1.50, 7.40, 0.44, PURPLE, None, 0, rounded=False)
    add_text(s, 5.58, 1.58, 7.0, 0.28, "下一阶段核心突破：图文结合自动生成架构（计划）", size=12, bold=True, color=WHITE)

    # 4-step pipeline boxes with arrows (generous whitespace for arrows)
    pipe = [
        ("Step 1", "文本与公式生成", "本地 4B + RAG 输出\n结构化草稿与配图锚点\n<!-- fig: sic_ring -->", BLUE, BLUE_LIGHT),
        ("Step 2", "配图规划 Agent", "自动判断图型与数据\n仅提取有依据参数\n杜绝凭空编造数值", PURPLE, PURPLE_LIGHT),
        ("Step 3", "确定性代码渲染", "Python Matplotlib\nCircuitikz / Schemdraw\nHTML+SVG → 2× PNG", GREEN, GREEN_LIGHT),
        ("Step 4", "图文排版与 QA", "自动插入 Markdown\n图片零重叠/防脱敏检查\n导出知乎直发包", AMBER, AMBER_LIGHT),
    ]
    for i, (st, tt, dd, col, fill) in enumerate(pipe):
        bx = 5.58 + i * 1.80
        add_rect(s, bx, 2.20, 1.54, 1.70, fill, col, 0.95, True, 0.05)
        add_pill(s, bx + 0.12, 2.34, 0.72, 0.24, st, col, WHITE, None, size=8.0, bold=True)
        add_text(s, bx + 0.10, 2.66, 1.34, 0.30, tt, size=9.4, bold=True, color=col)
        add_text(s, bx + 0.10, 3.00, 1.34, 0.78, dd, size=7.6, color=SLATE_700, line_spacing=1.28)
        if i < 3:
            add_text(s, bx + 1.54, 2.86, 0.26, 0.36, "▸", size=13, bold=True, color=SLATE_500, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)

    # Why code-rendered instead of pure diffusion
    add_rect(s, 5.60, 4.10, 6.96, 0.62, AMBER_LIGHT, AMBER_BDR, 0.85, True, 0.04)
    add_text(
        s,
        5.78,
        4.17,
        6.62,
        0.48,
        "核心选型原则：硬核电力电子拒绝「文生图抽卡」（易画错电路符号与坐标轴），坚持用确定性代码渲染（Matplotlib / Schemdraw / SVG），确保每条曲线、公式与连线 100% 物理准确。",
        size=8.8,
        bold=True,
        color=AMBER,
        valign=MSO_ANCHOR.MIDDLE,
        line_spacing=1.25,
    )

    # 3 concrete visual asset cards
    assets = [
        ("电路拓扑与模态图", "Schemdraw / Circuitikz\n自动绘制 Buck/LLC/DAB 等\n开关导通路径与寄生参数", BLUE),
        ("仿真波形与频谱图", "Matplotlib / NumPy\nTHD 频谱、Bode 环路增益\nSi vs SiC 开关损耗对比", GREEN),
        ("架构图与知乎封面", "HTML + 内联 SVG → PNG\n沿用本系统无衬线工程美学\n输出清晰 16:9 / 竖版图解", PURPLE),
    ]
    for i, (t, d, col) in enumerate(assets):
        ax = 5.60 + i * 2.36
        add_rect(s, ax, 4.94, 2.24, 1.64, BG_LIGHT, col, 0.9, False)
        add_rect(s, ax, 4.94, 2.24, 0.07, col, None, 0, rounded=False)
        add_text(s, ax + 0.14, 5.14, 1.96, 0.28, t, size=10.2, bold=True, color=col)
        add_text(s, ax + 0.14, 5.50, 1.96, 0.94, d, size=8.5, color=SLATE_700, line_spacing=1.32)

    # =========================================================================
    # SLIDE 13 — Medium / Long-Term Optimization Roadmap
    # =========================================================================
    s = prs.slides.add_slide(blank)
    add_chrome(
        s,
        13,
        "11 · 后续演进规划",
        "四阶段工程迭代路线图（按真实收益排序）",
        "坚持数据与评测驱动，不盲目堆叠模型参数量或引入重型集群组件",
        GREEN,
    )

    phases = [
        ("P1 · 近期优先", "专项语料与图文闭环", "1–2 周", BLUE, BLUE_LIGHT, [
            ("补齐 Fab 语料：", "投递谐波治理 / APF / SVG / IEEE 519 PDF 进 Inbox，消除当前知识盲区。"),
            ("接入代码配图：", "在工作台落地 Matplotlib + SVG 渲染钩子，产出首批图文结合知乎草稿。"),
            ("门禁精细化：", "复核并修复 eval_pef_04 违例项，保持 0 幻觉晋升标准。"),
        ]),
        ("P2 · 能力深化", "个人风格微调升级", "2–4 周", GREEN, GREEN_LIGHT, [
            ("积累终稿样本：", "沉淀 30–50 篇人工润色的优质知乎成稿作为高质量 SFT 训练集。"),
            ("升级 Adapter：", "在主力 qwen3.5:4b 上训练 adapter_zhihu_v2，保留 RAG 负责事实。"),
            ("独立风格评测：", "新增可读性、结构完整度与公式规范性评分维度。"),
        ]),
        ("P3 · 性能优化", "量化、蒸馏与推理加速", "1–2 月", AMBER, AMBER_LIGHT, [
            ("按需量化对比：", "系统测试 Q4_K_M / Q5_K_M / AWQ 在 8GB 显存下的速度与精度折衷。"),
            ("长上下文调优：", "优化 KV Cache 量化与分块重排，进一步降低多文档检索延迟。"),
            ("小模型蒸馏：", "探索用高质量教师样本蒸馏 1.7B 极速专用写作模型。"),
        ]),
        ("P4 · 生态扩展", "多模态视觉与低功耗", "长期", PURPLE, PURPLE_LIGHT, [
            ("VLM 读论文图表：", "按需引入轻量视觉模型提取 PDF 中的效率曲线与波形截图信息。"),
            ("Wake-on-LAN：", "NAS 仅在周一同步前自动唤醒 GPU 主机，完活休眠降能耗。"),
            ("OneNote 自动联动：", "将高质量问答与排障结论自动归档至长期技术知识库。"),
        ]),
    ]
    for i, (tag, title_r, eta, col, fill, items) in enumerate(phases):
        rx = 0.55 + i * 3.12
        add_rect(s, rx, 1.56, 2.90, 5.20, WHITE, col, 1.0, False)
        add_rect(s, rx, 1.56, 2.90, 0.88, fill, None, 0, rounded=False)
        add_pill(s, rx + 0.16, 1.70, 1.25, 0.25, tag, col, WHITE, None, size=8.5, bold=True)
        add_text(s, rx + 1.50, 1.71, 1.22, 0.25, eta, size=8.5, bold=True, color=col, align=PP_ALIGN.RIGHT, valign=MSO_ANCHOR.MIDDLE)
        add_text(s, rx + 0.16, 2.04, 2.58, 0.30, title_r, size=11.5, bold=True, color=DARK)

        for j, (lead, body) in enumerate(items):
            iy = 2.66 + j * 1.32
            add_rect(s, rx + 0.16, iy, 2.58, 1.15, BG_LIGHT, SLATE_200, 0.7, True, 0.04)
            add_text(s, rx + 0.28, iy + 0.10, 2.34, 0.24, lead, size=9.4, bold=True, color=col)
            add_text(s, rx + 0.28, iy + 0.36, 2.34, 0.72, body, size=8.4, color=SLATE_700, line_spacing=1.28)

    # =========================================================================
    # SLIDE 14 — Milestone Roadmap & Summary
    # =========================================================================
    s = prs.slides.add_slide(blank)
    add_chrome(
        s,
        14,
        "12 · 进度总览与结语",
        "Day 0–6 全部闭环落地，正式进入长期演进期",
        "每一步均经实机验证、定量评测、脱敏归档与 OneNote 长期追踪",
        GREEN,
    )

    add_picture_fit(s, DIAGRAMS_DIR / "03_roadmap_pipeline.png", 0.55, 1.48, 12.23, 3.35, frame=True)

    # Bottom dark executive takeaway block
    add_rect(s, 0.55, 5.05, 12.23, 1.82, NAVY, None, 0, True, 0.04)
    add_text(s, 0.85, 5.20, 11.6, 0.32, "核心结论与下一步行动", size=14, bold=True, color=WHITE)

    summary_cols = [
        ("01  架构可行性已充分验证", "消费级 4060 Ti 8GB + UGREEN NAS 完全可支撑高质量双专家本地系统，无需堆砌重型向量库或云端算力；RAG 贡献了主要准确率跃迁。", RGBColor(0x60, 0xA5, 0xFA)),
        ("02  工程闭环与安全底线就绪", "全链路私钥加密、LAN/Tailscale 隔离、NAS 人工在环确认、周一三节点无人值守调度、原子晋升与一键回滚均已上线运行。", RGBColor(0x34, 0xD3, 0x99)),
        ("03  下一阶段聚焦「图文 + 语料」", "补齐 Fab 谐波等垂直 PDF 语料，并落地代码驱动的确定性图文生成流水线，让本地小模型真正服务于高质量知乎硬核专栏。", RGBColor(0xC4, 0xB5, 0xFD)),
    ]
    for i, (h, b, col) in enumerate(summary_cols):
        scx = 0.85 + i * 3.92
        add_rect(s, scx, 5.64, 3.68, 1.02, RGBColor(0x1E, 0x29, 0x3B), RGBColor(0x33, 0x41, 0x55), 0.8, True, 0.05)
        add_text(s, scx + 0.16, 5.74, 3.36, 0.24, h, size=10.2, bold=True, color=col)
        add_text(s, scx + 0.16, 6.02, 3.36, 0.56, b, size=8.4, color=RGBColor(0xE2, 0xE8, 0xF0), line_spacing=1.25)

    prs.save(OUT_PPTX)
    print(f"PPTX_SAVED {OUT_PPTX} slides={len(prs.slides)} size={OUT_PPTX.stat().st_size}")
    return OUT_PPTX


if __name__ == "__main__":
    build_deck()
