#!/usr/bin/env python3
"""Build curated, formula-verified RAG source cards for:
  - kb_pe_fundamentals (power electronics theory, topologies, WBG, magnetics, control, EMI)
  - kb_pe_sim_code     (PLECS / Simulink / LTspice / Python / TI C2000 & STM32 HRTIM)
  - kb_nas_ops         (UGREEN NAS UGOS Pro runbooks + desensitized NAS_CHANGELOG.md)
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

PE_FUNDAMENTALS: list[dict] = [
    {
        "id": "pe_fund:buck_ccm_dcm",
        "collection": "kb_pe_fundamentals",
        "source_type": "curated_reference",
        "topic": "topologies",
        "title": "Buck 变换器 CCM/DCM 稳态公式与频率权衡",
        "url": "internal://kb_pe_fundamentals/buck_ccm_dcm",
        "text": (
            "【Buck 变换器稳态与频率权衡】\n"
            "1. CCM 稳态电压增益与电感纹波：理想占空比 D = V_out / V_in；电感电流峰峰值纹波\n"
            "   ΔI_L = (V_in - V_out) * D / (f_s * L) = V_out * (1 - D) / (f_s * L)。\n"
            "   临界电感 L_crit = (1 - D) * R_load / (2 * f_s)。电感值通常取使 ΔI_L 为满载电流 I_o 的 20%~40%。\n"
            "2. 输出电容纹波（忽略 ESL）：ΔV_C ≈ ΔI_L / (8 * f_s * C) + ΔI_L * ESR。\n"
            "3. 开关频率 f_s 翻倍（如 100kHz -> 200kHz）的准确权衡：\n"
            "   - 维持相同纹波率时，所需电感 L 与电容 C 容值可减半，无源器件体积与储能下降。\n"
            "   - **开关损耗（导通/关断交叠损耗、C_oss 充放电损耗、栅极驱动损耗）近似正比于 f_s 显著增加**。\n"
            "   - **导通损耗 P_cond = I_rms^2 * R_ds(on) 在相同纹波率下基本不变（不随 f_s 成正比增长）**。\n"
            "   - 磁芯高频损耗与 EMI 高频谐波分量上升，需重新评估磁材与滤波。"
        ),
    },
    {
        "id": "pe_fund:boost_flyback",
        "collection": "kb_pe_fundamentals",
        "source_type": "curated_reference",
        "topic": "topologies",
        "title": "Boost 与反激（Flyback）关键特征与右半平面零点（RHPZ）",
        "url": "internal://kb_pe_fundamentals/boost_flyback",
        "text": (
            "【Boost 与 Flyback 关键约束】\n"
            "1. Boost（CCM）：V_out / V_in = 1 / (1 - D)；ΔI_L = V_in * D / (f_s * L)。"
            "输出电流为脉动电流，输出电容需承受高 RMS 纹波电流。存在右半平面零点（RHPZ）：\n"
            "   f_RHPZ = R_load * (1 - D)^2 / (2 * pi * L)。\n"
            "   控制环路穿越频率 f_c 通常须限制在 f_RHPZ / 4 ~ f_RHPZ / 3 以下以防相位跌落振荡。\n"
            "2. Flyback（CCM/DCM）：本质为带隔离耦合电感的 Buck-Boost，储能于励磁电感 L_m。"
            "理想增益 V_out / V_in = (N_s / N_p) * D / (1 - D)。漏感 L_lk 会在关断瞬间在原边产生尖峰电压，需配置 RCD 钳位或有源钳位（ACF）。\n"
            "   CCM Flyback 同样存在 RHPZ，重负载低压输入时最为严重。"
        ),
    },
    {
        "id": "pe_fund:sic_gan_physics",
        "collection": "kb_pe_fundamentals",
        "source_type": "curated_reference",
        "topic": "wbg_devices",
        "title": "SiC MOSFET 与 GaN HEMT 物理特性、驱动与 EMI 工程规则",
        "url": "internal://kb_pe_fundamentals/sic_gan_physics",
        "text": (
            "【SiC / GaN 宽禁带器件对比 Si 的准确工程结论】\n"
            "1. 材料优势：禁带宽度更大（SiC ~3.26 eV, GaN ~3.4 eV vs Si ~1.12 eV），击穿场强高约 10 倍，热导率方面 SiC 极高（~3.7–4.9 W/cm·K，远高于 Si）。\n"
            "2. 寄生电容与品质因数：**同耐压等级下，SiC/GaN 的寄生电容（C_oss、C_rss）和栅极电荷 Q_g 显著低于 Si MOSFET**（并非更大！），从而大幅降低开关损耗与驱动功耗。\n"
            "3. **EMI 影响（常见误区纠正）**：SiC/GaN 极高的 dv/dt（可达 50–100+ V/ns）和 di/dt 会**加剧高频共模/差模 EMI**（而非减少 EMI！）。设计必须优化换流功率回路最小化寄生电感 L_p，使用共模电感/Y 电容与 Kelvin 源极。\n"
            "4. 栅极驱动参数：\n"
            "   - SiC MOSFET 典型推荐 V_gs = +15~+18V 开通、-3~-5V 关断（抑制米勒效应误导通）；外置开通栅极电阻 R_g 典型仅 **1~10 Ω**（10~50 Ω 过大，会拖慢开关并丧失 SiC 高频优势；具体依 datasheet 与振荡/EMI 权衡）。\n"
            "   - 必须使用 **4 引脚 Kelvin Source** 封装分离功率回路与驱动回路，缩短驱动走线抑制 L_s * di/dt 负反馈与振荡。\n"
            "   - GaN HEMT 栅极耐压窄（e-mode 常见推荐 V_gs ≈ +5~+6V，极限约 7V），极易过压损坏，驱动回路需严控寄生电感并尽量集成驱动器。"
        ),
    },
    {
        "id": "pe_fund:llc_resonant",
        "collection": "kb_pe_fundamentals",
        "source_type": "curated_reference",
        "topic": "resonant_topologies",
        "title": "LLC 谐振变换器核心参数、FHA 增益与 ZVS 条件",
        "url": "internal://kb_pe_fundamentals/llc_resonant",
        "text": (
            "【LLC 谐振变换器核心设计基础】\n"
            "1. 两个谐振频率：串联合谐振频率 f_r = 1 / (2 * pi * sqrt(L_r * C_r))；"
            "空载谐振频率 f_m = 1 / (2 * pi * sqrt((L_r + L_m) * C_r))。\n"
            "2. 关键归一化参数：电感比 L_n = L_m / L_r（常见 4~8，越小增益调节范围越宽但励磁环流损耗越大）；"
            "品质因数 Q = sqrt(L_r / C_r) / R_ac，其中全桥整流折算交流等效负载 R_ac = (8 / pi^2) * n^2 * R_load。\n"
            "3. 软开关区间：原边 MOSFET 实现 ZVS 需工作在**感性区**（谐振腔输入阻抗呈感性，电流滞后电压），且死区时间 t_dead 内的励磁电流峰值须足够抽放上下管 C_oss 电荷：I_m_pk * t_dead >= 2 * C_oss_eq * V_in。\n"
            "4. f_s = f_r 点特性：电压增益近似与负载无关（等于 1，忽略损耗），副边二极管/同步整流可近似实现 ZCS 关断，通常设为额定工况最佳效率点。\n"
            "5. 注意：FHA（基波近似）在远离 f_r、尤其 f_s < f_r（DCM/容性边界附近）误差明显，终稿设计须配合时域仿真（PLECS/LTspice）核验。"
        ),
    },
    {
        "id": "pe_fund:totem_pole_pfc",
        "collection": "kb_pe_fundamentals",
        "source_type": "curated_reference",
        "topic": "pfc_acdc",
        "title": "无桥图腾柱 PFC（Totem-Pole PFC）拓扑与过零电流尖峰",
        "url": "internal://kb_pe_fundamentals/totem_pole_pfc",
        "text": (
            "【Totem-Pole PFC 核心要点】\n"
            "1. 拓扑结构：快管桥臂（高频 PWM，通常采用 GaN HEMT 或 SiC MOSFET，因为 CCM 下体二极管反向恢复 Q_rr 是硬伤，传统 Si MOSFET 不宜用于 CCM 硬开关图腾柱）+ 工频慢管桥臂（低 R_ds(on) Si MOSFET 同步整流，大幅消除二极管桥压降损耗）。\n"
            "2. 控制要点：典型采用电压外环（低带宽 ~10–20Hz，抑制 2 次工频母线纹波对输入电流 THD 的污染）+ 电流内环（SOGI-PLL 锁相获取同相正弦基准）。\n"
            "3. 经典坑点——交流过零点电流尖峰：工频换相瞬间，由于快/慢管结电容放电与占空比突变，需引入过零软启动（soft-start / zero-crossing blanking & duty ramp）策略抑制电流畸变与过流误保护。"
        ),
    },
    {
        "id": "pe_fund:magnetics_loss",
        "collection": "kb_pe_fundamentals",
        "source_type": "curated_reference",
        "topic": "magnetics",
        "title": "磁性元件损耗（Steinmetz）、气隙作用与集肤/邻近效应",
        "url": "internal://kb_pe_fundamentals/magnetics_loss",
        "text": (
            "【电力电子磁性元件基础】\n"
            "1. 伏秒平衡与防饱和：B_pk = (V * D * T_s) / (N * A_e) 或 L * I_pk / (N * A_e)。铁氧体（如 PC95）饱和磁密 B_sat 在高温（100°C）会显著下降（常见仅 ~0.35–0.39 T），设计须留余量。\n"
            "2. 气隙的本质作用：能量主要储存在**气隙**中而非磁芯本体；开气隙提高磁阻、大幅降低等效磁导率，从而提高抗直流偏置饱和能力（并降低温漂敏感度），但需防范气隙边缘磁通（fringing flux）在临近绕组上引起额外涡流损耗。\n"
            "3. 磁芯损耗（Steinmetz 经验公式）：P_v = k * f^α * B_ac^β（注意非正弦波需用 iGSE 修正）。\n"
            "4. 绕组高频损耗：集肤深度 δ = sqrt(rho / (pi * f * mu_0))（100kHz 铜线约 0.21 mm）；高频变压器/电感需选用利兹线（Litz wire）或合理控制铜箔厚度并采用原副边**交错绕法（interleaving）**降低漏感与邻近效应（Dowell 效应）。"
        ),
    },
    {
        "id": "pe_fund:loop_control",
        "collection": "kb_pe_fundamentals",
        "source_type": "curated_reference",
        "topic": "control",
        "title": "开关电源环路补偿：Type II / Type III 与稳定裕度基准",
        "url": "internal://kb_pe_fundamentals/loop_control",
        "text": (
            "【开关电源闭环控制稳定判据与补偿选型】\n"
            "1. 常用稳定性指标：穿越频率 f_c（无 RHPZ 时常取 f_s/10 ~ f_s/5）；相位裕度 PM >= 45°~60°；增益裕度 GM >= 6~10 dB。\n"
            "2. Type II 补偿器（2 极点 1 零点，含原点积分）：可提供最大接近 +90° 相位提升，适合电流模式控制（PCM）降为一阶系统或带明显 ESR 零点的电容输出级。\n"
            "3. Type III 补偿器（3 极点 2 零点，含原点积分）：可提供最大接近 +180° 相位提升，适合电压模式控制（VMC）Buck 等存在 LC 双极点（-180° 相移、-40 dB/dec）且低 ESR 陶瓷电容的系统。\n"
            "4. 数字控制额外相位滞后：ADC 采样 + 计算 + PWM 更新（ZOH）引入约 0.5~1.5 个开关周期纯滞后，φ_delay = -360° * f_c * T_delay，须在模拟带宽预算中扣除。"
        ),
    },
    {
        "id": "pe_fund:dvr_bypass_module",
        "collection": "kb_pe_fundamentals",
        "source_type": "curated_reference",
        "topic": "power_quality_dvr",
        "title": "DVR 动态电压恢复器与旁路模块（静态 SCR + 机械旁路）工程原理",
        "url": "internal://kb_pe_fundamentals/dvr_bypass_module",
        "text": (
            "【DVR 动态电压恢复器与旁路模块准确工程定义】\n"
            "1. 缩写与定位：DVR = Dynamic Voltage Restorer（动态电压恢复器），串联在配电电网与敏感负荷（如半导体 Fab 设备）之间，用于在电压暂降/暂升（Voltage Sag/Swell）时快速串联注入补偿电压，维持负荷端电压稳定。严禁混淆为“分布式电压调节器”或监控录像设备。\n"
            "2. 主体组成：直流储能单元（电容组/超级电容/蓄电池或网侧整流）+ 电压源逆变器（VSI，多为 IGBT/SiC 三相或三单相桥）+ LC 滤波 + 串联注入/耦合变压器 + **旁路模块（Bypass Module）**。\n"
            "3. 旁路模块典型两级结构（工业主流）：\n"
            "   - **静态旁路（Static Bypass）**：多采用反并联晶闸管（SCR / Thyristor）构成电子旁路开关，并联在耦合变压器原/副边或逆变器交流端口，可在 **毫秒级（通常 <2 ms 或亚半波内）** 导通旁路，在正常供电、逆变器故障或下游短路过流时迅速短接注入支路，避免主逆变器过流损坏与电压跌落中断；\n"
            "   - **机械旁路（Mechanical Bypass）**：真空接触器/断路器或旁路隔离开关，与静态旁路并联；在长期稳态直通或检修维护时承载连续负荷电流以降低 SCR 导通损耗与温升，动作时间通常为数十毫秒，切换时须由静态旁路先行承流并闭锁逆变器 PWM。\n"
            "4. 关键保护与时序边界：短路/过流故障下必须先封锁逆变器脉冲并触发静态 SCR 旁路，确认旁路导通且电流转移完成后再闭合机械旁路；须校核 SCR 浪涌电流（I^2*t）、di/dt 与 dv/dt 吸收（RC Snubber）、防反接/防环流互锁及散热校验。\n"
            "5. 资料边界：本文为通用工程原理卡片；编写具体产品型号的正式《技术说明书》时，额定电压/电流、切换时间实测值、端子定义、通讯协议、散热风道与安规认证必须以对应厂商手册/图纸为准，严禁编造参数。"
        ),
    },
    {
        "id": "pe_fund:fab_power_quality",
        "collection": "kb_pe_fundamentals",
        "source_type": "curated_reference",
        "topic": "power_quality_fab",
        "title": "半导体 Fab 厂电能质量、谐波治理与暂降标准（SEMI F47 / IEEE 519 / APF / SVG）",
        "url": "internal://kb_pe_fundamentals/fab_power_quality",
        "text": (
            "【半导体 Fab 厂电能质量与谐波治理基础】\n"
            "1. 电压暂降耐受核心标准：**SEMI F47**（半导体设备电压暂降抗扰度规范）——规定设备须承受标称电压 50%（持续 0.2s）、70%（持续 0.5s）、80%（持续 1.0s）等暂降工况不宕机；DVR 与静态旁路切换须在此时间窗口内完成能量支撑。\n"
            "2. 谐波治理核心标准：**IEEE 519** —— 在公共连接点（PCC）处按短路比（I_sc / I_L）分级约束总需求畸变率（TDD）及各奇次谐波电流限值，同时约束 PCC 电压总谐波畸变率（THD_V）。\n"
            "3. 治理设备选型边界：\n"
            "   - **APF（有源电力滤波器）**：并联注入反相谐波电流，适合宽频谱、动态变化的非线性负荷（如变频器、直流电源、光刻/蚀刻设备），无传统无源 LC 与电网阻抗发生串联/并联谐振的风险；\n"
            "   - **SVG / STATCOM（静止无功发生器）**：主要用于动态无功补偿、稳压与功率因数治理，对特定低次谐波抑制能力不如专用 APF；\n"
            "   - **无源 LC 滤波器**：成本低但仅针对固定特征次谐波（如 5/7/11 次），且须严防与电网及电容器组发生并联谐振放大。\n"
            "4. 资料边界：具体晶圆厂 PCC 限值、负荷谐波实测谱与治理容量选型必须依据现场电能质量分析仪录波报告与最新标准全文核定。"
        ),
    },
]

PE_SIM_CODE: list[dict] = [
    {
        "id": "pe_sim:python_buck_calc",
        "collection": "kb_pe_sim_code",
        "source_type": "curated_reference",
        "topic": "python_pe",
        "title": "Python 电力电子参数计算与损耗拆解模板（NumPy）",
        "url": "internal://kb_pe_sim_code/python_buck_calc",
        "text": (
            "【Python 电力电子 Buck 损耗与纹波快速评估】\n"
            "适用场景：在仿真前批量扫参（f_s、L、MOSFET R_ds(on)、Q_g、t_r/t_f），对比效率与电感电流纹波：\n"
            "```python\n"
            "import numpy as np\n"
            "\n"
            "def buck_loss_estimate(vin, vout, iout, fs, L, rds_on, tr, tf, coss, qg, vdrv=12.0):\n"
            "    D = vout / vin\n"
            "    dIL = vout * (1.0 - D) / (fs * L)\n"
            "    # 高边管 RMS 电流（CCM 三角纹波）\n"
            "    i_hs_rms = np.sqrt(D * (iout**2 + (dIL**2) / 12.0))\n"
            "    p_cond_hs = (i_hs_rms**2) * rds_on\n"
            "    p_cond_ls = (1.0 - D) * (iout**2 + (dIL**2) / 12.0) * rds_on\n"
            "    # 开关损耗（仅高边硬开关估算，正比于 fs）\n"
            "    p_sw = 0.5 * vin * iout * (tr + tf) * fs\n"
            "    p_coss = 0.5 * coss * (vin**2) * fs\n"
            "    p_gate = 2.0 * qg * vdrv * fs\n"
            "    p_total = p_cond_hs + p_cond_ls + p_sw + p_coss + p_gate\n"
            "    eta = (vout * iout) / (vout * iout + p_total)\n"
            "    return {'D': D, 'dIL': dIL, 'p_cond': p_cond_hs + p_cond_ls,\n"
            "            'p_sw_total': p_sw + p_coss + p_gate, 'eta': eta}\n"
            "```\n"
            "工程提示：实际还应补充体二极管死区导通损耗、反向恢复 Q_rr（若非同步/Si）及电感铜损+铁损（Steinmetz）。"
        ),
    },
    {
        "id": "pe_sim:c2000_2p2z",
        "collection": "kb_pe_sim_code",
        "source_type": "curated_reference",
        "topic": "embedded_c2000_stm32",
        "title": "数字电源 2P2Z（Type II）差分方程 C 实现与防饱和模板（TI C2000 / STM32）",
        "url": "internal://kb_pe_sim_code/c2000_2p2z",
        "text": (
            "【数字电源 2P2Z 控制器 C 语言实现（抗积分饱和）】\n"
            "双线性变换（Tustin）离散化后的 Type II 差分方程：\n"
            "u[k] = a1*u[k-1] + a2*u[k-2] + b0*e[k] + b1*e[k-1] + b2*e[k-2]\n"
            "```c\n"
            "typedef struct {\n"
            "    float b0, b1, b2;\n"
            "    float a1, a2;\n"
            "    float e1, e2;\n"
            "    float u1, u2;\n"
            "    float out_min, out_max;\n"
            "} Comp2P2Z_t;\n"
            "\n"
            "static inline float comp_2p2z_step(Comp2P2Z_t *c, float ref, float fb) {\n"
            "    float e0 = ref - fb;\n"
            "    float u0 = c->a1 * c->u1 + c->a2 * c->u2\n"
            "             + c->b0 * e0 + c->b1 * c->e1 + c->b2 * c->e2;\n"
            "    if (u0 > c->out_max) u0 = c->out_max;\n"
            "    if (u0 < c->out_min) u0 = c->out_min;\n"
            "    c->e2 = c->e1; c->e1 = e0;\n"
            "    c->u2 = c->u1; c->u1 = u0;  // 保存限幅后输出实现 anti-windup\n"
            "    return u0;\n"
            "}\n"
            "```\n"
            "TI C2000 / STM32 HRTIM 实操约束：\n"
            "- ADC 采样触发点须绑定在 PWM 计数器中点（Valley/Peak）以避开开关管动作噪声，测得电流均值。\n"
            "- 系数更新与占空比 CMPA/CMP1 写入必须开启 **Shadow Register（影子寄存器）** 并在 ZERO/PRD 时刻统一装载，严禁即时重载产生半周期毛刺。\n"
            "- 若使用定点/CLA/FPU：C2000 F28003x/F2837x 优先放 RAM（`ramfunc`）并用 CLA 或高优先级 EPWM 中断运行。"
        ),
    },
    {
        "id": "pe_sim:sogi_pll",
        "collection": "kb_pe_sim_code",
        "source_type": "curated_reference",
        "topic": "embedded_control",
        "title": "单相并网 / PFC SOGI-PLL 锁相环与 Clark/Park 关键要点",
        "url": "internal://kb_pe_sim_code/sogi_pll",
        "text": (
            "【单相 PFC / 逆变器 SOGI-PLL 离散化要点】\n"
            "1. SOGI（二阶广义积分器）将单相电压 v_grid 构造出正交分量 v_α（同相滤波）和 v_β（滞后 90°）。\n"
            "   阻尼系数 k 常取 sqrt(2) ≈ 1.414（平衡动态响应与谐波抑制）。\n"
            "2. 离散化建议采用 **Tustin（双线性变换）** 或带频率预畸变方案，避免前向欧拉在高频/低采样比下出现相位偏移与失稳。\n"
            "3. Park 变换后对 v_q 经 PI 环驱动角频率 ω = ω_0 + Δω，积分得电网相位 θ（注意对 θ 执行 [0, 2π)  wrap，并对 ω 限幅防止电网掉电发散）。"
        ),
    },
    {
        "id": "pe_sim:plecs_ltspice_debug",
        "collection": "kb_pe_sim_code",
        "source_type": "curated_reference",
        "topic": "simulation_tools",
        "title": "PLECS / LTspice / Simulink 仿真不收敛与热仿真排查指南",
        "url": "internal://kb_pe_sim_code/plecs_ltspice_debug",
        "text": (
            "【电力电子仿真典型踩坑与收敛修复】\n"
            "1. **PLECS**（系统级与热仿真首选）：\n"
            "   - 采用理想开关模型，仿真速度远快于 SPICE，适合闭环扫参、LLC 增益曲线与长期热损耗评估（导入厂商 `.xml` 热损耗查找表 E_on/E_off/V_f）。\n"
            "   - 遇代数环或奇异矩阵：在电容支路加微小 ESR（如 1–5 mΩ）或在开关并联高阻吸收（Snubber）。\n"
            "   - **注意**：PLECS 理想开关无法直接观察真实 ns 级振铃、米勒尖峰与高频 EMI；此类器件级波形须切回 LTspice/PSpice。\n"
            "2. **LTspice**（器件级/寄生参数/驱动仿真）：\n"
            "   - 遇 `Time step too small` 报错：优先尝试 (a) `.options method=gear` 或 `trtol=7`；(b) 给硬开关节点/二极管加合理寄生电阻/结电容（如 `Rser`、`Cpar`）；(c) 启用 `uic` 或改用 `.options abstol=1e-10 reltol=0.003`。\n"
            "   - 使用 `.step param L list 10u 22u 47u` + `.meas TRAN i_rms RMS I(L1) FROM 2m TO 3m` 自动批量提取稳态指标，避免人工拉光标。\n"
            "3. **MATLAB Simulink (Simscape Electrical)**：离散控制仿真务必对齐 MCU 采样率（固定步长 Solver 如 `ode1`/`ode4` 或离散状态），将 PWM 死区、ADC 量化位数与计算拍延迟显式建模。"
        ),
    },
    {
        "id": "pe_sim:httpx_arxiv_pattern",
        "collection": "kb_pe_sim_code",
        "source_type": "curated_reference",
        "topic": "python_automation",
        "title": "Python 异步 httpx 指数退避重试规范写法（修复 Day 2 常见错误）",
        "url": "internal://kb_pe_sim_code/httpx_arxiv_pattern",
        "text": (
            "【Python httpx 异步重试规范写法】\n"
            "避免 Day 2 基线模型出现的两个经典错误：（1）在 async 函数里误用 `time.sleep` 阻塞事件循环（应用 `asyncio.sleep`）；（2）只捕获 `httpx.RequestError` 漏捕 `raise_for_status()` 抛出的 `httpx.HTTPStatusError`。\n"
            "```python\n"
            "import asyncio\n"
            "import httpx\n"
            "\n"
            "async def fetch_with_retry(url: str, retries: int = 3, timeout: float = 10.0) -> str:\n"
            "    async with httpx.AsyncClient(timeout=timeout) as client:\n"
            "        for attempt in range(retries):\n"
            "            try:\n"
            "                resp = await client.get(url)\n"
            "                resp.raise_for_status()\n"
            "                return resp.text\n"
            "            except (httpx.RequestError, httpx.HTTPStatusError):\n"
            "                if attempt == retries - 1:\n"
            "                    raise  # 不吞异常，最后一次原样抛出\n"
            "                await asyncio.sleep(2 ** attempt)\n"
            "    raise RuntimeError('unreachable')\n"
            "```"
        ),
    },
]

NAS_STATIC_CARDS: list[dict] = [
    {
        "id": "nas_ops:ugos_kvm_gotcha",
        "collection": "kb_nas_ops",
        "source_type": "curated_runbook",
        "topic": "kvm_libvirt",
        "title": "UGREEN NAS (UGOS Pro) virsh list --all 为空的原因与正确查询",
        "url": "internal://kb_nas_ops/ugos_kvm_gotcha",
        "text": (
            "【UGOS Pro KVM/libvirt 专有坑位】\n"
            "现象：非 root 用户在 UGREEN NAS (UGOS Pro / Debian 12) 上执行 `virsh list --all` 返回空列表，但 Web 管理界面明明有虚拟机。\n"
            "根因：非 root 用户执行 `virsh` 默认连接 `qemu:///session`，而 UGOS Pro 管理的虚拟机全部注册在系统级 `qemu:///system` 中（并非跑在 Docker 容器里！）。\n"
            "正确只读查询命令：\n"
            "```bash\n"
            "virsh -c qemu:///system list --all\n"
            "virsh -c qemu:///system domifaddr <VM_UUID> --source agent\n"
            "```\n"
            "前提：当前用户需已加入 `libvirt` 组（注意 `libvirt` / `docker` 组均具备 root 等价高权限，撤销用 `sudo gpasswd -d <user> libvirt`）。"
        ),
    },
    {
        "id": "nas_ops:ugos_ssh_strictmodes",
        "collection": "kb_nas_ops",
        "source_type": "curated_runbook",
        "topic": "ssh_access",
        "title": "UGOS Pro OpenSSH StrictModes 导致密钥登录失败修复",
        "url": "internal://kb_nas_ops/ugos_ssh_strictmodes",
        "text": (
            "【UGOS Pro SSH 密钥登录失败常见根因】\n"
            "现象：公钥已写入 `~/.ssh/authorized_keys`（600），但 SSH 仍提示输入密码或拒绝密钥。\n"
            "根因：UGOS Pro 默认将用户家目录设为 `drwxrwxrwx+`（777），触发 OpenSSH `StrictModes` 安全拒绝。\n"
            "修复命令（仅在确认安全后执行）：\n"
            "```bash\n"
            "chmod 755 ~ && chmod 700 ~/.ssh && chmod 600 ~/.ssh/authorized_keys\n"
            "```\n"
            "提示：固件升级或重启后家目录权限可能被重置回 777，若日后密钥失效优先检查 `ls -ld ~`。"
        ),
    },
    {
        "id": "nas_ops:storage_and_root_script",
        "collection": "kb_nas_ops",
        "source_type": "curated_runbook",
        "topic": "storage_security",
        "title": "UGOS Pro 存储路径与 root 定时脚本安全边界",
        "url": "internal://kb_nas_ops/storage_and_root_script",
        "text": (
            "【UGOS Pro 存储与自动化脚本安全规范】\n"
            "1. 持久化数据、Docker 卷、模型仓库、备份与日志必须放在 `/volume1/...`（3.6T 存储池），禁止写入狭小的 `/` overlay 系统分区。\n"
            "2. 任何由 `root` 执行的定时脚本（`systemd timer` 或 `cron`）必须安装在 root 所有且普通用户不可写的目录，如 `/usr/local/sbin/`（`root:root 0755`），严禁直接从用户家目录执行。\n"
            "3. 涉及删除容器卷、修改 VM、编辑 `/volume1/@appstore/` 下 root 文件或重启系统服务的操作，必须先做只读核查（如 `docker volume ls`、`ls -la`），并经人工明确确认后执行（HITL）。\n"
            "4. 内存上限意识：DXP4800 总物理内存为 7.5 GiB（开启 Ubuntu 2 GiB KVM VM 后可用约 4.9 GiB），启动 4 GiB Windows VM 前须先关闭 Ubuntu VM；禁止在 NAS 上运行重型浏览器爬虫或大模型推理。"
        ),
    },
    {
        "id": "nas_ops:tailscale_userspace_grants",
        "collection": "kb_nas_ops",
        "source_type": "curated_runbook",
        "topic": "tailscale_network",
        "title": "UGREEN NAS Tailscale userspace-networking 与共享节点隔离",
        "url": "internal://kb_nas_ops/tailscale_userspace_grants",
        "text": (
            "【NAS Tailscale 容器运行特性】\n"
            "1. 该 NAS 上 Tailscale Docker 容器运行在 `host` 网络 + `userspace-networking` 模式，并通告 LAN `/24` 子网路由。\n"
            "2. 直接连 NAS Tailscale IP 的 SSH 端口 22 会超时（userspace 模式转发至 `127.0.0.1:22`，在 UGOS Pro 上被阻断），应通过已批准的 **LAN `/24` 子网路由** 访问 NAS 与 KVM 虚拟机。\n"
            "3. 安全隔离：外部 `autogroup:shared` 共享节点在 Tailscale `grants` 中须严格限制仅能访问明确放行的业务容器端口，管理端口、SMB `445`、数据库与 VM VNC 端口必须阻断。"
        ),
    },
]

PE_FRONTIER_CARDS: list[dict] = [
    {
        "id": "pe_front:ai_dc_48v_800v",
        "collection": "kb_pe_frontier",
        "source_type": "curated_synthesis",
        "topic": "ai_datacenter_power",
        "title": "AI 数据中心 48V/800V DC 供电架构演进与拓扑挑战",
        "url": "internal://kb_pe_frontier/ai_dc_48v_800v",
        "text": (
            "【AI 数据中心 48V/800V 高压直流供电趋势】\n"
            "1. 传统 12V 母线在千瓦级 GPU 机架下导通损耗（I^2*R）剧增，行业加速向 48V 甚至 800V DC 机架母线演进，降低配电电流与铜耗。\n"
            "2. 核心拓扑挑战：48V->0.8V~1V 的极高降压比与高电流密度下，须兼顾**高效率、快瞬态响应（di/dt 极高）与热管理**。\n"
            "3. 前沿方案：采用 **GaN HEMT** 高频开关结合两级架构（如 STC/LLC/IBC 固定变比中间总线变换器 + 多相交错垂直供电 Buck/VRM）及平面磁集成优化体积与寄生损耗。"
        ),
    },
    {
        "id": "pe_front:dab_llc_opt",
        "collection": "kb_pe_frontier",
        "source_type": "curated_synthesis",
        "topic": "resonant_dab_opt",
        "title": "LLC/CLLC 与 DAB 双向变换器前沿效率与动态优化综述",
        "url": "internal://kb_pe_frontier/dab_llc_opt",
        "text": (
            "【DAB / LLC / CLLC 双向变换器优化方向】\n"
            "1. 多自由度移相控制：DAB 从单移相（SPS）拓展至扩展/双/三移相（EPS/DPS/TPS），在宽电压范围下最小化回流功率与 RMS 电流、拓宽 **ZVS** 软开关边界。\n"
            "2. 混合调制与死区优化：LLC/CLLC 在极端增益区结合变频 + 移相调制及**自适应死区时间控制**，降低轻载环流与体二极管导通损耗。\n"
            "3. 高频磁件与动态控制：采用平面磁集成与模型预测控制（MPC）/ 软启动策略抑制负载突跳电压过冲与浪涌电流。"
        ),
    },
    {
        "id": "pe_front:pinn_sst_review",
        "collection": "kb_pe_frontier",
        "source_type": "curated_synthesis",
        "topic": "pinn_and_sst",
        "title": "物理信息神经网络（PINN）与中压固态变压器（SST）综述",
        "url": "internal://kb_pe_frontier/pinn_sst_review",
        "text": (
            "【PINN 数字孪生与固态变压器 SST 要点】\n"
            "1. PINN / 物理约束数字孪生：相比纯黑箱神经网络，PINN 将电路**状态空间/微分方程作为正则物理约束**嵌入损失函数，显著降低对海量实测数据的依赖，提升外推泛化能力与可解释性。\n"
            "2. 中压固态变压器（SST）优势：高频隔离替代工频铁芯，大幅减小**体积与重量**，原生支持交直流混合接口、潮流双向可控与电能质量治理。\n"
            "3. SST 工程落地瓶颈：高压高频**绝缘设计**、**SiC** 器件与多级联模块**成本**远高于传统工频变压器，以及多模块均压/均流与故障隔离可靠性。"
        ),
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


def parse_nas_changelog(changelog_path: Path) -> list[dict]:
    if not changelog_path.exists():
        return []
    raw = changelog_path.read_text(encoding="utf-8")
    sections = re.split(r"(?m)^## ", raw)
    docs: list[dict] = []
    for sec in sections[1:]:
        lines = sec.strip().splitlines()
        if not lines:
            continue
        header = lines[0].strip()
        if header.startswith("Entry Template"):
            continue
        body = "\n".join(lines).strip()
        if len(body) < 80:
            continue
        slug = re.sub(r"[^a-zA-Z0-9]+", "_", header.lower()).strip("_")[:48]
        docs.append(
            {
                "id": f"nas_changelog:{slug}",
                "collection": "kb_nas_ops",
                "source_type": "nas_changelog",
                "topic": "change_history",
                "title": header,
                "url": "internal://NAS_CHANGELOG.md",
                "text": f"【NAS 变更记录】{header}\n{body}",
            }
        )
    return docs


def assert_clean(docs: list[dict]) -> None:
    for d in docs:
        blob = json.dumps(d, ensure_ascii=False)
        for pat in SECRET_PATTERNS:
            if pat.search(blob):
                raise RuntimeError(f"Secret/PII pattern {pat.pattern!r} matched in doc {d['id']}")


def write_jsonl(path: Path, docs: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(json.dumps(d, ensure_ascii=False) for d in docs) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--data-dir", required=True)
    parser.add_argument("--nas-changelog", default="")
    args = parser.parse_args()

    cleaned = Path(args.data_dir) / "cleaned"
    nas_docs = list(NAS_STATIC_CARDS)
    if args.nas_changelog:
        nas_docs.extend(parse_nas_changelog(Path(args.nas_changelog)))

    for name, docs in [
        ("kb_pe_fundamentals.jsonl", PE_FUNDAMENTALS),
        ("kb_pe_frontier_cards.jsonl", PE_FRONTIER_CARDS),
        ("kb_pe_sim_code.jsonl", PE_SIM_CODE),
        ("kb_nas_ops.jsonl", nas_docs),
    ]:
        assert_clean(docs)
        write_jsonl(cleaned / name, docs)
        print(f"[WROTE] {name}: {len(docs)} docs")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
