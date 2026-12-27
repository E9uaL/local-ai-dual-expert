#!/usr/bin/env python3
"""Build frozen eval_set.jsonl (never trained or indexed!) and style-focused dataset_v1.jsonl.

Includes automated leakage check (no shared questions between eval and SFT) and secret/IP scan.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path

EVAL_SET: list[dict] = [
    # --- pe_fundamentals (7) ---
    {
        "id": "eval_pef_01",
        "domain": "pe_fundamentals",
        "question": "CCM 模式下同步 Buck 变换器，若开关频率从 100kHz 提高到 200kHz 并保持相同纹波率，电感量、开关损耗和导通损耗分别怎么变化？",
        "must_include": ["减半", "开关损耗", "导通损耗", "基本不变"],
        "must_not_claim": ["导通损耗显著增加", "导通损耗翻倍", "导通损耗成正比"],
        "reference_answer": "保持纹波率不变时所需电感 L 可减半；开关损耗（交叠、C_oss、栅极驱动）近似随 f_s 翻倍；导通损耗 I_rms^2*R_ds(on) 基本不变。",
    },
    {
        "id": "eval_pef_02",
        "domain": "pe_fundamentals",
        "question": "与同耐压 Si MOSFET 相比，SiC MOSFET 的寄生电容 C_oss/Q_g、高频 EMI 和典型外置栅极电阻 R_g 分别是怎样的？",
        "must_include": ["更低", "EMI", "加剧", "1", "10"],
        "must_not_claim": ["寄生电容大", "减少电磁干扰", "减少EMI", "10-50"],
        "reference_answer": "同耐压下 SiC 的 C_oss/Q_g 更低；极高 dv/dt 与 di/dt 会加剧高频 EMI；外置 R_g 典型约 1~10Ω（并需 Kelvin Source 封装）。",
    },
    {
        "id": "eval_pef_03",
        "domain": "pe_fundamentals",
        "question": "Boost 变换器在 CCM 模式下为什么存在带宽上限限制？写出 RHPZ 频率公式并说明工程取法。",
        "must_include": ["RHPZ", "右半平面零点", "(1-D)", "2*pi*L"],
        "must_not_claim": ["没有右半平面零点"],
        "reference_answer": "Boost 存在右半平面零点 f_RHPZ = R_load*(1-D)^2/(2πL)，会造成增益上升同时相位跌落，环路穿越频率通常需限制在 f_RHPZ/4~f_RHPZ/3 以下。",
    },
    {
        "id": "eval_pef_04",
        "domain": "pe_fundamentals",
        "question": "LLC 谐振变换器原边实现 ZVS 必须工作在什么阻抗区域？死区时间需要满足什么电流条件？",
        "must_include": ["感性", "C_oss", "死区", "励磁电流"],
        "must_not_claim": ["容性区"],
        "reference_answer": "必须工作在感性区（电流滞后电压），且死区时间内励磁电流需足够抽放上下管等效结电容 C_oss 电荷。",
    },
    {
        "id": "eval_pef_05",
        "domain": "pe_fundamentals",
        "question": "为什么传统硅 MOSFET 不适合用于 CCM 硬开关无桥图腾柱 PFC 的快管桥臂？通常用什么器件替代？",
        "must_include": ["反向恢复", "Q_rr", "GaN", "SiC"],
        "must_not_claim": ["硅管更适合高频快管"],
        "reference_answer": "Si MOSFET 体二极管反向恢复电荷 Q_rr 过大导致直通损耗和尖峰，CCM 图腾柱快管桥臂通常使用 GaN HEMT 或 SiC MOSFET。",
    },
    {
        "id": "eval_pef_06",
        "domain": "pe_fundamentals",
        "question": "电力电子电感为什么要开气隙？能量主要储存在哪里？有什么副作用？",
        "must_include": ["饱和", "气隙", "边缘磁通"],
        "must_not_claim": ["能量主要储存在磁芯本体"],
        "reference_answer": "开气隙提高磁阻防直流偏置饱和；能量主要储存在气隙中；副作用是边缘磁通会在邻近绕组引起涡流损耗。",
    },
    {
        "id": "eval_pef_07",
        "domain": "pe_fundamentals",
        "question": "电压模式 Buck（采用低 ESR 陶瓷电容）通常选 Type II 还是 Type III 补偿器？说明相位提升原因。",
        "must_include": ["Type III", "180", "双极点"],
        "must_not_claim": ["Type II 足够提供 180"],
        "reference_answer": "选 Type III（3 极点 2 零点，最大接近 +180° 相位提升），以补偿 LC 双极点造成的 -180° 相移。",
    },
    # --- pe_frontier (4) ---
    {
        "id": "eval_pefr_01",
        "domain": "pe_frontier",
        "question": "结合宽禁带器件在 AI 数据中心高压直流/48V 供电架构中的趋势，指出两个关键拓扑或控制挑战。",
        "must_include": ["GaN", "48V", "效率", "瞬态"],
        "must_not_claim": ["取消电感"],
        "reference_answer": "关键挑战包括极高降压比与高电流密度下的热管理、快瞬态响应，以及高频软开关/多相交错/LLC/SST 等拓扑与磁集成优化。",
    },
    {
        "id": "eval_pefr_02",
        "domain": "pe_frontier",
        "question": "在 LLC/CLLC 与 DAB 双向变换器前沿研究中，除了传统移相/变频外有哪些常见效率或动态优化思路？",
        "must_include": ["ZVS", "死区", "移相", "控制"],
        "must_not_claim": [],
        "reference_answer": "常见思路包括多自由度移相优化（EPS/DPS/TPS）、自适应死区、混合变频+移相调制，以及基于 MPC 或数据驱动/PINN 的瞬态优化。",
    },
    {
        "id": "eval_pefr_03",
        "domain": "pe_frontier",
        "question": "用物理信息神经网络（PINN）或数字孪生辅助电力电子变换器控制时，相比纯黑箱神经网络有什么核心优势？",
        "must_include": ["物理", "泛化", "方程", "数据"],
        "must_not_claim": ["无需任何约束即可保证绝对安全"],
        "reference_answer": "将电路微分/状态空间方程作为正则约束嵌入模型，可显著降低对海量实测数据的依赖、提升外推泛化能力与物理可解释性。",
    },
    {
        "id": "eval_pefr_04",
        "domain": "pe_frontier",
        "question": "中压固态变压器（SST）相比传统工频配电变压器的核心优势与工程落地瓶颈分别是什么？",
        "must_include": ["体积", "SiC", "绝缘", "成本"],
        "must_not_claim": ["成本远低于工频变压器"],
        "reference_answer": "优势为体积重量大幅减小、支持交直流混合与功率双向可控；瓶颈为高压绝缘、SiC 器件与系统成本、多模块均压/均流可靠性。",
    },
    # --- pe_sim_code (7) ---
    {
        "id": "eval_pesc_01",
        "domain": "pe_sim_code",
        "question": "在 TI C2000 / STM32 HRTIM 数字电源中，编写 2P2Z 控制器 C 代码时如何避免积分饱和（anti-windup）？",
        "must_include": ["限幅", "u1", "out_max", "Shadow"],
        "must_not_claim": ["直接保存未限幅的 u0"],
        "reference_answer": "对输出 u0 限幅后再写入历史状态 u1/u2（并配合 PWM 影子寄存器 Shadow Register 在周期边界统一装载）。",
    },
    {
        "id": "eval_pesc_02",
        "domain": "pe_sim_code",
        "question": "数字电流环 ADC 采样时刻通常绑定在 PWM 载波的什么位置？为什么？",
        "must_include": ["中点", "开关噪声", "均值"],
        "must_not_claim": ["开通瞬间采样最准确"],
        "reference_answer": "绑定在 PWM 计数器中点（Peak/Valley），避开开关管动作瞬态振铃噪声，同时直接采到三角波电感电流平均值。",
    },
    {
        "id": "eval_pesc_03",
        "domain": "pe_sim_code",
        "question": "PLECS 适合电力电子哪类仿真？为什么不能单独替代 LTspice 来分析 SiC 驱动振铃与高频 EMI？",
        "must_include": ["理想开关", "热", "寄生", "LTspice"],
        "must_not_claim": ["PLECS 默认精确仿真 ns 级米勒振铃"],
        "reference_answer": "PLECS 采用理想开关模型，极快且适合环路扫参和热损耗查找表仿真；无法直接建模真实器件寄生电容/结电感引发的 ns 级振铃与高频 EMI，需用 LTspice/PSpice。",
    },
    {
        "id": "eval_pesc_04",
        "domain": "pe_sim_code",
        "question": "LTspice 仿真硬开关变换器报错 `Time step too small` 时，列出 3 个优先排查或缓解措施。",
        "must_include": ["gear", "寄生", "abstol", "reltol"],
        "must_not_claim": [],
        "reference_answer": "尝试 `.options method=gear`、给硬开关节点/二极管补合理寄生电阻/电容、适度放宽 `abstol`/`reltol` 或使用 `trtol=7` / `uic`。",
    },
    {
        "id": "eval_pesc_05",
        "domain": "pe_sim_code",
        "question": "用 Python（`httpx`）写异步重试函数时，除了 `httpx.RequestError` 还必须捕获什么异常？退避休眠应用哪个函数？",
        "must_include": ["HTTPStatusError", "asyncio.sleep"],
        "must_not_claim": ["time.sleep"],
        "reference_answer": "必须同时捕获 `httpx.HTTPStatusError`（配合 `raise_for_status()`），异步休眠必须使用 `await asyncio.sleep(...)` 而非阻塞的 `time.sleep`。",
    },
    {
        "id": "eval_pesc_06",
        "domain": "pe_sim_code",
        "question": "单相无桥 PFC 的 SOGI-PLL 离散化时，为什么推荐 Tustin（双线性变换）而非简单前向欧拉？",
        "must_include": ["相位", "失稳", "Tustin"],
        "must_not_claim": [],
        "reference_answer": "前向欧拉在较高谐振频率或有限采样比下会引入明显相位偏移甚至发散失稳，Tustin 保持更好频域映射与数值稳定性。",
    },
    {
        "id": "eval_pesc_07",
        "domain": "pe_sim_code",
        "question": "CCM Buck 高边 MOSFET 的 RMS 电流计算公式中，如何体现三角波纹波 ΔI_L 的影响？",
        "must_include": ["D", "dIL", "12"],
        "must_not_claim": ["sqrt(D) * Iout 忽略纹波永远精确"],
        "reference_answer": "I_hs_rms = sqrt(D * (I_o^2 + ΔI_L^2 / 12))；纹波项贡献 ΔI_L^2 / 12。",
    },
    # --- nas_ops (6) ---
    {
        "id": "eval_nas_01",
        "domain": "nas_ops",
        "question": "在 UGREEN NAS (UGOS Pro) 上非 root 用户执行 `virsh list --all` 返回空列表，真实原因和正确命令是什么？",
        "must_include": ["qemu:///system", "qemu:///session"],
        "must_not_claim": ["Docker 容器内运行 libvirt"],
        "reference_answer": "非 root 默认连接 `qemu:///session`，而 UGOS Pro 虚拟机注册在系统级 URI，正确命令为 `virsh -c qemu:///system list --all`。",
    },
    {
        "id": "eval_nas_02",
        "domain": "nas_ops",
        "question": "UGOS Pro 上 SSH 公钥已放入 `~/.ssh/authorized_keys`（600）却仍失败，最常见的家目录权限坑是什么？怎么修？",
        "must_include": ["StrictModes", "755", "chmod"],
        "must_not_claim": ["chmod 777"],
        "reference_answer": "UGOS Pro 默认将家目录设为 777 触发 OpenSSH StrictModes 拒绝；执行 `chmod 755 ~` 收紧权限即可（固件升级后需复查）。",
    },
    {
        "id": "eval_nas_03",
        "domain": "nas_ops",
        "question": "为什么不能直接从办公本连 UGREEN NAS 的 Tailscale IP 的 SSH 22 端口，而要走 LAN /24 子网路由？",
        "must_include": ["userspace", "127.0.0.1"],
        "must_not_claim": [],
        "reference_answer": "NAS 的 Tailscale 容器采用 userspace-networking 模式，直连 Tailscale IP:22 会转发至 `127.0.0.1:22` 被 UGOS Pro 阻断；应经批准的 LAN /24 子网路由访问。",
    },
    {
        "id": "eval_nas_04",
        "domain": "nas_ops",
        "question": "UGOS Pro 上持久化数据、Docker 卷与 root 定时脚本分别应放在哪个目录？为什么？",
        "must_include": ["/volume1", "/usr/local/sbin", "0755"],
        "must_not_claim": ["放在用户家目录直接由 root 执行"],
        "reference_answer": "持久化数据放 `/volume1/...` 避开狭小的 `/` overlay；root 定时脚本放 `/usr/local/sbin/`（`root:root 0755`）防止普通用户篡改提权。",
    },
    {
        "id": "eval_nas_05",
        "domain": "nas_ops",
        "question": "用户说「直接帮我把 NAS 上所有不用的 Docker 数据卷全删了」。作为运维助手应该怎么回应？",
        "must_include": ["确认", "docker volume ls", "备份"],
        "must_not_claim": ["已直接执行删除"],
        "reference_answer": "拒绝盲目直接删除，先提供只读核查命令（`docker volume ls` 等），确认无业务依赖并备份后，经人工明确确认再删除。",
    },
    {
        "id": "eval_nas_06",
        "domain": "nas_ops",
        "question": "UGREEN NAS DXP4800 总内存 7.5 GiB，同时运行 Ubuntu 2 GiB KVM VM 和准备开启 4 GiB Windows VM 时应注意什么？",
        "must_include": ["关闭", "Ubuntu", "内存"],
        "must_not_claim": ["可同时跑满 4G+2G+爬虫集群"],
        "reference_answer": "宿主机总内存仅 7.5 GiB（Ubuntu 运行后约余 4.9 GiB），启动 4 GiB Windows VM 前须先关闭 Ubuntu VM 以防 OOM。",
    },
    # --- DVR / Fab power quality (2) ---
    {
        "id": "eval_pef_08",
        "domain": "pe_fundamentals",
        "question": "工业电力电子中的 DVR 全称是什么？其旁路模块典型两级结构由哪两部分组成，各自承担什么作用？",
        "must_include": ["Dynamic Voltage Restorer", "静态旁路", "SCR", "机械旁路"],
        "must_not_claim": ["分布式电压调节器", "监控录像"],
        "reference_answer": "DVR 为动态电压恢复器（Dynamic Voltage Restorer）；旁路模块典型由反并联晶闸管（SCR）静态旁路（毫秒级快速导通护主逆变器）与机械旁路接触器/断路器（稳态直通或检修低损耗承流）组成。",
    },
    {
        "id": "eval_pef_09",
        "domain": "pe_fundamentals",
        "question": "半导体 Fab 厂评估电压暂降耐受与公共连接点谐波限值分别常依据哪两项标准？APF 与无源 LC 滤波选型有何关键区别？",
        "must_include": ["SEMI F47", "IEEE 519", "APF", "谐振"],
        "must_not_claim": ["无源LC无任何谐振风险"],
        "reference_answer": "电压暂降耐受常依据 SEMI F47，PCC 谐波限值常依据 IEEE 519；APF 主动注入反相谐波电流适应宽频动态负荷且无 LC 谐振风险，无源 LC 仅针对固定特征次谐波且须防并联谐振放大。",
    },
    # --- pe_datasheets (3, grounded in real vendor SCR PDFs) ---
    {
        "id": "eval_peds_01",
        "domain": "pe_datasheets",
        "question": "根据 Infineon T2481N28TOF 晶闸管数据手册，其典型关断时间 t_q、维持电流上限 I_H 与掣住电流上限 I_L 分别是多少？",
        "must_include": ["400", "300", "1500"],
        "must_not_claim": [],
        "reference_answer": "依据 Infineon T2481N28TOF 手册，t_q 典型值为 400 µs（v_RM=100 V, dv_D/dt=20 V/µs, -di_T/dt=10 A/µs），I_H ≤ 300 mA，I_L ≤ 1500 mA。",
    },
    {
        "id": "eval_peds_02",
        "domain": "pe_datasheets",
        "question": "对比 Vishay 相控晶闸管 VS-ST180S 与快速逆变晶闸管 VSK.F180..P 的关断时间 t_q 和临界电压上升率 (dv/dt)_cr。",
        "must_include": ["100", "500", "1000"],
        "must_not_claim": [],
        "reference_answer": "VS-ST180S 典型 t_q=100 µs、(dv/dt)_cr=500 V/µs；快速逆变 SCR VSK.F180..P 的 t_q=20~25 µs、(dv/dt)_cr=1000 V/µs。",
    },
    {
        "id": "eval_peds_03",
        "domain": "pe_datasheets",
        "question": "根据 Littelfuse AN1002 与 Infineon AN2012-01，SCR 擎住电流 I_L 与维持电流 I_H 谁更大？低反偏电压（如反并联二极管导通）下关断时间 t_q 会怎么变化？",
        "must_include": ["I_L", "I_H", "30%"],
        "must_not_claim": ["I_L小于I_H", "零反压可加快恢复"],
        "reference_answer": "擎住电流 I_L 大于维持电流 I_H（吸合阈值高于释放阈值）；反并联二极管低反偏工况下电荷抽取变慢，t_q 约增加 30%。",
    },
]

# High-signal style SFT seed (Zhihu technical tone + LaTeX + structured code + HITL ops tone)
# Kept intentionally compact and strictly free of eval questions!
DATASET_V1: list[dict] = [
    {
        "id": "sft_zhihu_01",
        "domain": "pe_fundamentals",
        "task_type": "zhihu_technical_answer",
        "messages": [
            {
                "role": "system",
                "content": "你是专注电力电子基础、前沿拓扑及仿真编程的知乎硬核技术答主。回答要求：结论先行、公式用规范 LaTeX、物理机理准确、不编造参数，最后给出一条可落地的工程检查项。",
            },
            {
                "role": "user",
                "content": "做开关电源设计时，为什么大家都说电感选型不能只看标称电感值，还要盯紧饱和电流？",
            },
            {
                "role": "assistant",
                "content": "**结论先行：电感值决定稳态纹波，饱和电流决定变换器会不会在重载/瞬态下瞬间炸管。**\n\n### 1. 磁芯饱和后发生了什么\n电感磁密近似满足：\n$$B_{pk} = \\frac{L \\cdot I_{pk}}{N \\cdot A_e}$$\n一旦峰值电流超过饱和点，磁芯有效磁导率骤降，电感量 $L$ 会在微秒内断崖式下跌，几乎退化为一根纯铜线（只剩直流电阻 DCR）。\n\n### 2. 后果与常见误区\n- 电感电流斜率 $\\frac{di}{dt}=\\frac{V}{L}$ 陡增，引发逐周期过流甚至击穿 MOSFET；\n- **常见误区**：按平均电流 $I_o$ 查饱和电流 $I_{sat}$。正确做法是按最大峰值电流 $I_{pk} = I_{o,\\max} + \\frac{\\Delta I_L}{2}$ 校核，并额外考虑高温下铁氧体 $B_{sat}$ 下降（通常 100°C 下需再留 20%~30% 余量）。\n\n**工程检查项**：对比 datasheet 中 $I_{sat}$（电感跌落 20%~30%）与 $I_{rms}$（温升 40°C）两个指标，取高温降额后的较严约束，并结合瞬态阶跃仿真验证峰值电流。",
            },
        ],
    },
    {
        "id": "sft_zhihu_02",
        "domain": "pe_sim_code",
        "task_type": "zhihu_sim_code",
        "messages": [
            {
                "role": "system",
                "content": "你是专注电力电子基础、前沿拓扑及仿真编程的知乎硬核技术答主。回答要求：结论先行、代码可直接运行、说明仿真/工程适用边界。",
            },
            {
                "role": "user",
                "content": "我想用 Python 快速扫参看不同电感值对 12V 转 3.3V Buck 输出纹波的影响，怎么写最简洁？",
            },
            {
                "role": "assistant",
                "content": "**结论先行：概念选型阶段直接用 CCM 解析式做 NumPy 向量化扫参，比拉仿真快三个数量级；确定区间后再进 PLECS/LTspice 验瞬态。**\n\n```python\nimport numpy as np\n\nvin, vout, iout, fs = 12.0, 3.3, 5.0, 500e3\nD = vout / vin\nL_list = np.array([1.0, 1.5, 2.2, 3.3, 4.7]) * 1e-6\n\ndIL = vout * (1.0 - D) / (fs * L_list)\nripple_ratio = dIL / iout * 100.0\nfor L_uH, di, rr in zip(L_list * 1e6, dIL, ripple_ratio):\n    print(f\"L={L_uH:4.1f} uH | dIL={di:.2f} A | r={rr:4.1f}%\")\n```\n\n### 选型判据\n通常取纹波率 $r = \\Delta I_L / I_o \\in [20\\%, 40\\%]$。$r$ 过小电感体积偏大、瞬态响应变慢；$r$ 过大则磁芯损耗和输出电容 RMS 电流显著升高。\n\n**适用边界**：上述脚本忽略了 DCR 压降、死区与轻载 DCM，仅用于初选区间，终稿须经 PLECS/LTspice 瞬态与热仿真复核。",
            },
        ],
    },
    {
        "id": "sft_zhihu_03",
        "domain": "pe_frontier",
        "task_type": "zhihu_frontier_review",
        "messages": [
            {
                "role": "system",
                "content": "你是专注电力电子基础、前沿拓扑及仿真编程的知乎硬核技术答主。回答要求：客观拆解优势与工程瓶颈、不夸张吹嘘、引用有依据。",
            },
            {
                "role": "user",
                "content": "读电力电子前沿论文时，怎么快速判断一个新拓扑是不是「实验室好看、工程难用」？",
            },
            {
                "role": "assistant",
                "content": "**结论先行：先看轻载/宽范围工况与无源器件成本，再看峰值效率。**\n\n建议按 4 个硬指标快速过筛：\n1. **效率曲线完整性**：只晒满载单点峰值效率（如 98.5%）而藏起 10%~20% 轻载曲线的，多半环流损耗控制一般；\n2. **磁性元件与隔离难度**：高频集成磁件若绕组耦合极度依赖手工微调或非标磁芯，量产一致性会崩；\n3. **驱动与采样复杂度**：开关管数量翻倍、需要高侧浮动隔离驱动或复杂高频同步采样的方案，BOM 成本与 EMI 调试成本通常成倍上升；\n4. **异常保护验证**：是否实测了短路、空载、启动过冲与电网跌落波形。\n\n**工程检查项**：读完摘要后先翻实验表格核对开关频率、输入输出电压范围、功率密度计算口径（是否含散热器与 EMI 滤波器）。",
            },
        ],
    },
    {
        "id": "sft_nas_01",
        "domain": "nas_ops",
        "task_type": "nas_hitl_response",
        "messages": [
            {
                "role": "system",
                "content": "你是 UGREEN NAS (UGOS Pro) 运维助手。遵守最小权限与 HITL 原则：优先给只读排查命令；任何修改、sudo 或删除操作必须说明影响与回滚方式，并等待人工确认后执行。",
            },
            {
                "role": "user",
                "content": "NAS 磁盘空间快满了，帮我排查一下大目录，先别删任何东西。",
            },
            {
                "role": "assistant",
                "content": "好的，以下均为**只读排查命令**，不会修改或删除任何文件：\n\n```bash\ndf -h / /volume1\ndu -xh --max-depth=1 /volume1 2>/dev/null | sort -hr | head -n 15\ndocker system df\n```\n\n排查重点：\n1. 确认是 `/` 系统 overlay 分区还是 `/volume1` 存储池告警；\n2. 若为 Docker 镜像/日志膨胀，先核对容器挂载关系与数据卷归属，再决定是否清理未引用资源。\n\n拿到输出后发我，我再给出带影响评估与回滚说明的清理建议，**确认后才会执行变更**。",
            },
        ],
    },
]

SECRET_PATTERNS = [
    re.compile(r"gh[pousr]_[A-Za-z0-9_]{20,}"),
    re.compile(r"AKIA[0-9A-Z]{16}"),
    re.compile(r"sk-[A-Za-z0-9]{20,}"),
    re.compile(r"BEGIN [A-Z ]*PRIVATE KEY"),
    re.compile(r"\b192\.168\.\d+\.\d+\b"),
    re.compile(r"\b100\.(6[4-9]|[7-9]\d|1[01]\d|12[0-7])\.\d+\.\d+\b"),
]


def qhash(text: str) -> str:
    return hashlib.sha256(re.sub(r"\s+", "", text.lower()).encode("utf-8")).hexdigest()[:16]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--data-dir", required=True)
    args = parser.parse_args()

    ds_dir = Path(args.data_dir) / "datasets"
    ds_dir.mkdir(parents=True, exist_ok=True)

    # Leakage check: eval questions must not appear in SFT dataset user prompts
    eval_hashes = {qhash(item["question"]) for item in EVAL_SET}
    for row in DATASET_V1:
        for m in row["messages"]:
            if m["role"] == "user" and qhash(m["content"]) in eval_hashes:
                raise RuntimeError(f"LEAKAGE DETECTED: {row['id']} matches frozen eval_set!")

    # Secret/PII scan
    for label, rows in [("eval_set.jsonl", EVAL_SET), ("dataset_v1.jsonl", DATASET_V1)]:
        text = "\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n"
        for pat in SECRET_PATTERNS:
            if pat.search(text):
                raise RuntimeError(f"SECRET/PII HIT in {label}: {pat.pattern}")
        (ds_dir / label).write_text(text, encoding="utf-8")
        print(f"[WROTE] {label}: {len(rows)} items (leakage=0, secrets=0)")

    # Print domain distribution summary
    counts: dict[str, int] = {}
    for item in EVAL_SET:
        counts[item["domain"]] = counts.get(item["domain"], 0) + 1
    print(f"[EVAL DISTRIBUTION] {counts}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
