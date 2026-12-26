# `inbox/` 投递说明（电力电子 + NAS 运维长期语料入口）

把你的文档直接放入对应子目录，运行 `python pipeline/ingest_docs.py --data-dir <目录>` 即可自动完成：文本提取、SHA256 去重、密钥/私网 IP 安全扫描，并输出至 `cleaned/` 或待审风格草稿队列。

| 子目录 | 放入内容 | 目标集合 |
| :--- | :--- | :--- |
| `pe_fundamentals/` | TI / Infineon / ST / ADI / ROHM 应用笔记 PDF、教科书笔记 Markdown、器件手册摘录 | `kb_pe_fundamentals` |
| `pe_frontier/` | 关注的会议/期刊论文 PDF（APEC/TPEL/JESTPE/arXiv）与综述笔记 | `kb_pe_frontier` |
| `pe_sim_code/` | PLECS / Simulink / LTspice 教程与仿真记录、TI C2000 / STM32 HRTIM / Python 电力电子源码 | `kb_pe_sim_code` |
| `nas_ops/` | 个人 UGOS Pro / Docker / KVM 排障记录（**务必脱敏，不含密码/真实 IP**） | `kb_nas_ops` |
| `zhihu_style/` | 你本人历史发布的知乎高质量回答（Markdown/TXT），经人工审阅后合入 `dataset_vN.jsonl` | 待审风格草稿队列 |

> 提示：解析 PDF 需在对应 Python 环境安装 `pypdf`（`uv pip install pypdf`）。
