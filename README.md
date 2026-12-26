# Local_AI — 消费级硬件上的双专家本地大模型与自动化系统

> **A reproducible, zero-cloud, three-node local LLM engineering stack** running on a consumer **RTX 4060 Ti 8GB** GPU host + **UGREEN NAS (UGOS Pro)** + portable Windows laptop — featuring 4-collection Hybrid RAG (`BAAI/bge-small-zh-v1.5` CPU + BM25 RRF), 4-bit QLoRA fine-tuning, automated quality gates with atomic rollback, AI data curation, a dual-expert local web workbench, and weekly zero-laptop automation.

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB.svg)](https://www.python.org/)
[![Ollama v0.40+](https://img.shields.io/badge/Ollama-v0.40%2B-111827.svg)](https://ollama.com/)

---

## 核心特性 / Highlights

- **三节点解耦架构（全链路私有）**：办公本（控制端）+ NAS（数据归档/调度）+ RTX 4060 Ti 8GB 主机（WSL2 推理与微调），所有流量严格收敛在局域网 / Tailscale + SSH 密钥隧道内，不向公网暴露任何推理或管理端口。
- **双业务物理隔离（「RAG 保事实 + QLoRA 保风格」）**：
  - **业务域 A（电力电子专家）**：`kb_pe_fundamentals` / `kb_pe_frontier` / `kb_pe_sim_code`，覆盖拓扑公式、宽禁带器件（SiC/GaN）、arXiv 前沿论文、PLECS/LTspice 仿真排坑与 C2000/Python 编程。
  - **业务域 B（NAS 运维与数据质检助手）**：`kb_nas_ops`，严格遵循 **HITL（人工在环确认）** 安全边界，仅输出只读诊断命令与带回滚说明的草稿，并驱动 `curation_agent.py` 对新文献自动筛选打分。
- **轻量化零框架依赖**：数据采集、文档摄入、混合 RAG、评估门禁、Web 工作台均以极简依赖实现（无需 Chroma/Qdrant、Airflow 或重型 Web 框架），在 `7.5 GiB` 内存 NAS 和 `16 GB` 内存宿主机上稳定运行。
- **自动化质量门禁与原子回滚**：24 题冻结评估集（`leakage=0, secrets=0`）配合否定窗口幻觉检测；新索引仅在「通过率不低于当前版本 **且** 幻觉违例为 `0`」时原子晋升，否则自动丢弃；支持 `--rollback` 一键回滚。
- **无截断双专家工作台**：`workbench_server.py` 支持 `num_predict=-1`、按模型自适应 `num_ctx`（`qwen3.5:4b -> 16384` / `localai-pe-v1 -> 8192` / `qwen3:8b -> 6144`）、后端 `300s` 超时熔断与前端 **`停止生成`**（`AbortController`）、草稿自动归档及 RAG 引用卡片溯源。

---

## 系统架构与实测效果

### 三节点整体架构
![三节点整体架构](docs/diagrams/01_three_node_architecture.png)

### 双业务解耦与安全边界
![双业务解耦架构](docs/diagrams/02_dual_domain_decoupling.png)

### 四组对照实验（24 题冻结评估集）
![RAG 与 QLoRA 四组实验矩阵](docs/diagrams/09_day4_rag_qlora_results.png)

| 阶段 / 实验组 | 模型与配置 | 严格通过率 | 关键点平均命中率 | 幻觉违例 | 备注 |
| :--- | :--- | :---: | :---: | :---: | :--- |
| Day 2 基座 | `qwen3.5:4b`（无 RAG） | `20.8%` (5/24) | `50.4%` | `3` | SiC / UGOS Pro 明显幻觉 |
| Day 4 A/B | `qwen3.5:4b + 四库混合 RAG` | `70.8%` (17/24) | `84.7%` | `0`（人工复核） | 复核排除 2 条否定句误判后 `79.2%` |
| Day 4 C | `Qwen3-1.7B QLoRA`（无 RAG） | `4.2%` (1/24) | `29.4%` | — | 风格微调不替代事实检索 |
| Day 4 D | `Qwen3-1.7B QLoRA + RAG` | `66.7%` (16/24) | `81.0%` | — | 小模型挂 RAG 即可逼近 4B+RAG |
| **Day 5 晋升 ★** | `qwen3.5:4b + 剪枝/否定窗口门禁` | **`83.3%` (20/24)** | **`90.6%`** | **`0`** | 当前生产版本（前沿 `25% -> 100%`） |
| Day 6 候选拦截 | `qwen3.5:4b` 自动化周更候选 | `87.5%` (21/24) | `94.1%` | `1` | 门禁精准阻断（`promoted=false`） |

**RTX 4060 Ti 8GB 推理实测**（Ollama `v0.40.25`，`num_ctx=4096`，`think=False`）：
- `qwen3.5:4b`：`5134 / 8188 MiB`（100% GPU，余量 `2816 MiB`），稳态 **`76.9 tok/s`**（`TTFT 0.13–0.19s`）
- `qwen3:8b`：`6830 / 8188 MiB`（100% GPU，余量 `1120 MiB`），稳态 **`50.8 tok/s`**（`TTFT 0.04–0.12s`）
- `4-bit QLoRA`（`Qwen3-1.7B`, `r=16`, `17.43M` 可训练参数）：峰值显存 `3532 MiB`、内存 `5029 MiB`、训练耗时 `26.3s`、`loss 3.67 -> 1.82`、Adapter 仅 `78 MB`

### 自动化流水线与质量门禁
![自动化流水线与一键回滚](docs/diagrams/10_day5_automation_gate.png)

### 双专家工作台实机效果
![双专家工作台 SiC MOSFET 实测草稿](docs/diagrams/workbench_demo_cropped.png)

> 完整 14 页宽屏汇报 PPT 见 [`docs/Local_AI_Project_Showcase.pptx`](docs/Local_AI_Project_Showcase.pptx)（已脱敏，含实测基准、踩坑复盘与图文结合演进规划）。

---

## 目录结构

```text
local-ai-dual-expert/
├── app/
│   ├── workbench_server.py       # 零框架双专家 Web 工作台（127.0.0.1:8788）
│   └── start_workbench.ps1       # 前台 SSH 隧道保活启动脚本（防 WSL2 休眠）
├── pipeline/
│   ├── collect_arxiv_pe.py       # 零依赖 arXiv 电力电子采集与 SQLite 幂等去重
│   ├── build_curated_kbs.py      # 基础/前沿综述/仿真编程/NAS 运维权威卡片构建
│   ├── build_eval_and_sft.py     # 冻结 24 题评估集与 SFT 风格种子（含防泄漏校验）
│   ├── ingest_docs.py            # inbox/ 文档摄入（PDF/MD/TXT、SHA256 去重、脱敏扫描）
│   ├── rag_engine.py             # CPU bge-small-zh-v1.5 + BM25 RRF 四库混合检索
│   ├── eval_runner.py            # 否定窗口幻觉检测与自动评分引擎
│   ├── train_qlora.py            # 4-bit NF4 QLoRA 训练、合并与 GGUF 导出脚本
│   ├── curation_agent.py         # 基于本地模型的论文相关性自动质检 Agent
│   ├── run_pipeline.py           # 端到端编排器（采集 → 同步 → 建库 → 门禁晋升 / --rollback）
│   ├── health_audit.py           # 双专家分层抽样健康巡检与漂移告警（GREEN/YELLOW/RED）
│   ├── gpu_weekly_sync.sh        # GPU 主机 WSL2 周一无人值守同步脚本
│   └── .nas_env.example          # GPU 主机私有连接配置模板
├── data/
│   ├── cleaned/                  # 脱敏后的开源样例知识库（含 4 套通用 UGOS Pro 手册）
│   └── datasets/                 # 冻结评估集（eval_set.jsonl）与风格种子（dataset_v1.jsonl）
├── inbox/
│   └── README.md                 # 五类长期语料投递说明（实际文件已被 .gitignore 排除）
├── docs/
│   ├── diagrams/                 # HTML/SVG 源码、render_diagrams.py 与 2x PNG 架构图
│   ├── benchmarks/               # 脱敏基线健康巡检报告样例（GREEN 8/8）
│   ├── build_showcase_pptx.py    # 14 页项目展示 PPT 生成脚本
│   └── Local_AI_Project_Showcase.pptx
├── .env.example                  # 控制端 SSH 别名配置模板
├── .gitattributes                # 跨平台换行符规范（py/sh LF, ps1 CRLF）
├── .gitignore                    # 密钥、日志、模型权重、本地数据与私有变更保护
├── CONTRIBUTING.md
└── LICENSE                       # MIT
```

---

## 快速复现指南

### 1. 前置环境与占位符

| 占位符 | 含义 |
| :--- | :--- |
| `<NAS_HOST>` / `nas-host` | NAS 局域网 IP 或 `~/.ssh/config` 别名（UGOS Pro / Debian 12，Python 3） |
| `<GPU_HOST>` / `gpu-host` | GPU 主机 Tailscale/LAN IP 或 `~/.ssh/config` 别名（WSL2 Ubuntu 24.04 + CUDA） |
| `<LAPTOP_TS_IP>` | 控制端办公笔记本的 Tailscale IP（防火墙白名单仅放行此 IP 与局域网） |
| `<NAS_USER>` | NAS 非 root 运维/采集账户 |

在控制端复制配置模板并填写你自己的本机别名（`.env.local` 已被 `.gitignore` 忽略）：

```bash
cp .env.example .env.local
```

### 2. 数据构建与本地 RAG / 评测

```bash
# 1) 在 NAS 上采集 arXiv 并构建知识库与评估集
python3 pipeline/build_curated_kbs.py --data-dir ~/local_ai_data
python3 pipeline/build_eval_and_sft.py --data-dir ~/local_ai_data
python3 pipeline/collect_arxiv_pe.py --data-dir ~/local_ai_data --delay 3.5

# 2) 在 GPU 主机 WSL2 构建四库混合 RAG（CPU 运行，0 显存占用）
~/local_ai/.venv/bin/python pipeline/rag_engine.py build \
  --data-dir ~/local_ai/active_data \
  --store-dir ~/local_ai/rag_store \
  --model-dir ~/local_ai/models/bge-small-zh-v1.5

# 3) 运行 24 题冻结评估门禁
~/local_ai/.venv/bin/python pipeline/eval_runner.py \
  --model qwen3.5:4b --mode rag \
  --eval-file ~/local_ai/active_data/datasets/eval_set.jsonl \
  --store-dir ~/local_ai/rag_store \
  --embed-dir ~/local_ai/models/bge-small-zh-v1.5 \
  --out ~/local_ai/runs/eval_rag.json
```

### 3. 一键端到端流水线 / 回滚 / 健康巡检

```bash
# 全流程同步 + 建库 + 门禁晋升
python pipeline/run_pipeline.py --model qwen3.5:4b

# 一键原子回滚至上一版 RAG 索引
python pipeline/run_pipeline.py --rollback

# 双专家分层抽样健康巡检（输出 GREEN / YELLOW / RED）
python pipeline/health_audit.py --model qwen3.5:4b --per-domain 2
```

### 4. 启动双专家 Web 工作台

在 Windows 控制端运行（前台 SSH 隧道同时承担端口转发与 WSL2 保活）：

```powershell
powershell -ExecutionPolicy Bypass -File .\app\start_workbench.ps1 -GpuHost gpu-host
```

浏览器自动打开 `http://127.0.0.1:8788`。关闭终端窗口即可优雅停止服务并释放内存。

### 5. 周一零笔记本自动化参考（对齐 NAS 工作日开机时段）

- **`10:30`（NAS）**：`/etc/cron.d/local-ai-collect` 以非 root 用户执行安装于 `/usr/local/sbin/local-ai-collect.py`（`root:root 0755`）的采集脚本。
- **`10:45`（GPU 主机）**：Windows 任务计划调用 `pipeline/gpu_weekly_sync.sh`（读取 `chmod 600` 的 `pipeline/.nas_env`），通过受限 LAN 只读私钥拉取数据、解析 `inbox/`、执行 `curation_agent.py` 质检与 24 题门禁晋升。
- **`11:00`（控制端）**：定时运行 `pipeline/health_audit.py` 抽样监测幻觉与延迟漂移。

---

## 安全与隐私设计

- **严格内网 / Tailscale 隔离**：Ollama（`11434`）与工作台（`8788`）均仅绑定 `127.0.0.1`，仅经 SSH 密钥隧道访问；禁用 SSH 密码登录。
- **最小权限与 root 脚本安全**：NAS 上由 `cron` / `systemd` 调度的脚本须放置于 `root:root 0755` 的 `/usr/local/sbin/` 下，避免普通用户篡改提权；GPU 主机拉取 NAS 数据使用独立只读受限公钥。
- **NAS 运维 HITL 红线**：绝不赋予 4B/8B 本地模型自主 SSH 执行、`sudo` 提权或删除数据卷权限。
- **开源脱敏承诺**：本仓库所有代码、示例数据、架构图与展示 PPT 均经过深度隐私与密钥扫描，不包含任何真实 IP、用户名、私密变更日志或凭证。

---

## 当前局限与演进路线图

| 阶段 | 目标 | 核心内容 |
| :--- | :--- | :--- |
| **P1 近期** | 语料补齐与图文结合 | 补充 Fab 厂谐波治理 / APF / IEEE 519 等专项 PDF 语料；落地「**文本与公式 → 配图规划 Agent → 确定性代码渲染（Matplotlib / Schemdraw / HTML+SVG）→ 排版与 QA**」流水线，解决当前仅输出纯文字的短板 |
| **P2 深化** | 个人写作风格微调 | 沉淀 30–50 篇人工润色终稿，在主力 `qwen3.5:4b` 上训练 `adapter_zhihu_v2`，保持 RAG 负责事实 |
| **P3 性能** | 量化与蒸馏优化 | 评测 `Q4_K_M` / `Q5_K_M` / `AWQ` 与 KV Cache 量化，探索轻量教师蒸馏极速写作模型 |
| **P4 扩展** | 多模态与节能 | 按需引入轻量 VLM 解析论文图表，配置 Wake-on-LAN 实现周一同步前自动唤醒休眠 |

---

## 数据声明与开源协议

- `data/cleaned/kb_pe_frontier.jsonl` 与 `data/cleaned/kb_pe_sim_code_papers.jsonl` 中的论文标题、作者、摘要与链接均采自 [arXiv 公开 API](https://info.arxiv.org/help/api/index.html)（遵守礼貌限速 `>=3.5s`），版权归原作者与 arXiv 所有，仅作学术检索研究参考。
- 本项目源代码与自制文档采用 [MIT License](LICENSE) 开源。
