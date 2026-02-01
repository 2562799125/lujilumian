import numpy as np
import pandas as pd
from math import atan
from numpy import pi, tan, sqrt, sin, cos, log
import warnings

warnings.filterwarnings('ignore')

import sys
import os
# Add project root to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from utils.model_utils import get_curve_style

def VANRIJN(params=None):
    """
    VANRIJN模型计算函数
    
    Args:
        params (dict): 模型参数字典
        
    Returns:
        dict: 包含结果和图表数据的字典
    """
    if params is None:
        params = {}

    # 提取参数，如果不存在则使用默认值
    Cd = float(params.get('Cd', 1.6))        # 流量系数
    Hs = float(params.get('Hs', 56.5))       # 初始总高
    Hw0 = float(params.get('Hw0', 54.0))     # 湖水水位
    Z0 = float(params.get('Z0', 50.0))       # 溃口底部标高
    B0 = float(params.get('B0', 10.0))       # 溃口底部宽度
    
    # 数组参数处理
    # 孔隙率 Por0
    Por0_val = params.get('Por0', [0.25, 0.25, 0.25, 0.25])
    if isinstance(Por0_val, list):
        Por0 = np.array(Por0_val)
    else:
        Por0 = np.full(4, float(Por0_val))
        
    # 颗粒容重 Ps
    Ps_val = params.get('Ps', [2650, 2650, 2650, 2650])
    if isinstance(Ps_val, list):
        Ps = np.array(Ps_val)
    else:
        Ps = np.full(4, float(Ps_val))
        
    # 内摩擦角 FAI
    FAI_val = params.get('FAI', [0.5, 0.5, 0.5, 0.5]) # 弧度
    if isinstance(FAI_val, list):
        FAI = np.array(FAI_val)
    else:
        FAI = np.full(4, float(FAI_val))
    
    # D50
    D50_val = params.get('D50', [0.005, 0.005, 0.005, 0.005])
    if isinstance(D50_val, list):
        D50 = np.array(D50_val)
    else:
        D50 = np.full(4, float(D50_val))

    d30 = float(params.get('d30', 0.003))
    d90 = float(params.get('d90', 0.009))
    
    MI = D50[0] ** (1 / 6) / 12  # 曼宁粗糙系数
    
    bt_0 = float(params.get('bt_0', 0.5))    # 初始坝体背水坡斜坡倾角
    bt_end = float(params.get('bt_end', 0.1)) # 坝体背水坡临界倾角
    bt_up = float(params.get('bt_up', 0.5))   # 坝体迎水坡脚
    Z_end = float(params.get('Z_end', 10.0))  # 溃坝临界高度
    Z_1 = float(params.get('Z_1', 0.0))       # 坝体底部相对基岩高程
    Db = float(params.get('Db', 40.0))        # 基岩高度
    L_1 = float(params.get('L_1', 200.0))     # 坝体底部宽度
    
    step = float(params.get('step', 1.0))     # 时间步长
    duration = float(params.get('duration', 3600.0)) # 总模拟时长(秒)
    n = int(duration / step)  # 循环次数
    dt = float(params.get('dt', 1.0))         # 时间增量
    
    # 入流量 QIN
    QIN_val = float(params.get('QIN', 100.0))
    # 构造QIN数组，长度足够覆盖模拟时间
    # 假设QIN是恒定的，或者根据需要构造
    # 原代码逻辑：Qin[i - 1] = QIN[N[i - 2] - 1] + ... 插值
    # 这里简化处理，假设QIN是一个足够长的数组
    QIN_len = max(n + 100, 10000)
    QIN = np.full(QIN_len, QIN_val)
    
    fica = float(params.get('fica', 100.0))   # 方程中变量平方前系数
    ficb = float(params.get('ficb', 10.0))    # 方程中变量前系数
    ficc = float(params.get('ficc', 1000.0))  # 方程中常数
    m = float(params.get('m', 2.0))           # 转换系数
    
    stage1 = float(params.get('stage1', 50.0))
    stage2 = float(params.get('stage2', 40.0))
    stage3 = float(params.get('stage3', 30.0))
    state = int(params.get('state', 888))
    
    pw = float(params.get('pw', 1000.0))      # 水容重
    C = float(params.get('C', 0.0))           # 常量
    v = float(params.get('v', 1.1400e-06))  # 运动粘度系数
    g = float(params.get('g', 9.81))        # 重力加速度

    # 初始化
    As0 = fica * ((Hw0 + Db) ** 2) - ficb * (Hw0 + Db) + ficc
    Hm0 = Hs - Z0
    
    # 确保n至少为3，避免索引错误
    if n < 3: n = 3
    
    a = np.ones(n + 1) * pi / 2
    Hm = np.ones(n) * Hm0
    t = np.zeros(n)
    Qb = np.zeros(n)
    Z = np.ones(n) * Z0
    Hw = np.ones(n) * Hw0
    As = np.ones(n) * As0
    B = np.ones(n) * B0
    B1 = np.ones(n) * B0
    seita = np.ones(n + 1) * pi / 2
    seita_s = np.zeros(n)
    y = np.zeros(n)
    u = np.zeros(n)
    A = np.zeros(n)
    N = np.zeros(n, dtype=int)
    Qin = np.zeros(n)
    h = np.zeros(n)
    Fd = np.zeros(n)
    Fr = np.zeros(n)
    H = np.zeros(n + 1)
    Lx = np.zeros(n + 1)
    L = np.zeros(n + 1)
    bt = np.zeros(n + 1)
    E = np.zeros(n + 1)
    shields = np.zeros(n + 1)
    shields_c = np.zeros(n + 1)
    taob = np.zeros(n + 1)
    taoc = np.zeros(n + 1)
    c_ = np.zeros(n + 1)

    # while 循环预热
    i = 2
    Shields = 0.0
    Shields_c = 1.0
    
    # 避免无限循环
    max_iter = 1000
    iter_count = 0
    
    while Shields < Shields_c and i <= n and iter_count < max_iter:
        iter_count += 1
        if state == 888:
            if Hm[i - 1] < stage1:
                d50 = D50[0]; Por = Por0[0]; ps = Ps[0]; fai = FAI[0]
            elif stage1 <= Hm[i - 1] < stage2:
                d50 = D50[1]; Por = Por0[1]; ps = Ps[1]; fai = FAI[1]
            elif stage2 <= Hm[i - 1] < stage3:
                d50 = D50[2]; Por = Por0[2]; ps = Ps[2]; fai = FAI[2]
            else:
                d50 = D50[3]; Por = Por0[3]; ps = Ps[3]; fai = FAI[3]
        else:
            d50 = D50[1]; Por = Por0[0]; ps = Ps[0]; fai = FAI[1]

        t[i - 1] = dt * step * (i - 1)
        y[i - 2] = m * (Hw[i - 2] - Z0)
        Qb[i - 1] = Cd * B0 * (Hw[i - 2] - Z0) ** 1.5
        A[i - 2] = fica * ((Hw[i - 2] + Db) ** 2) - ficb * (Hw[i - 2] + Db) + ficc
        
        # 边界保护
        if A[i - 2] == 0: A[i - 2] = 1.0
            
        dl_H = (t[i - 1] - t[i - 2]) / A[i - 2] * (QIN[0] - Qb[i - 1])
        Hw[i - 1] = Hw[i - 2] + dl_H
        
        term = Hw[i - 1] - Z0
        if term < 0: term = 0
        u[i - 2] = Cd * m ** (-1) * term ** 0.5
        
        term_y = y[i - 2]
        if term_y <= 0: term_y = 0.001
        
        taob_ = g * pw * MI ** 2 * u[i - 2] ** 2 / (term_y ** (1 / 3))
        Shields = taob_ / ((ps - pw) * g * d50)
        taoc_ = 2 / 3 * g * d50 * (ps - pw) * tan(fai)
        Shields_c = taoc_ / ((2650 - pw) * g * d50)
        i += 1
        nn = i

    if nn > n: nn = n

    # 主循环
    for i in range(nn, n + 1):
        t[i - 1] = dt * (i - 1) * step
        if state == 888:
            if Hm[i - 2] < stage1:
                d50 = D50[0]; Por = Por0[0]; ps = Ps[0]; fai = FAI[0]
            elif stage1 <= Hm[i - 2] < stage2:
                d50 = D50[1]; Por = Por0[1]; ps = Ps[1]; fai = FAI[1]
            elif stage2 <= Hm[i - 2] < stage3:
                d50 = D50[2]; Por = Por0[2]; ps = Ps[2]; fai = FAI[2]
            else:
                d50 = D50[3]; Por = Por0[3]; ps = Ps[3]; fai = FAI[3]
        else:
            d50 = D50[1]; Por = Por0[0]; ps = Ps[0]; fai = FAI[0]

        idx = int(round((t[i - 1] + dt) / dt))
        if idx >= len(QIN): idx = len(QIN) - 1
        N[i - 2] = idx
        
        # 插值计算 Qin
        # 注意：这里的索引逻辑可能有点复杂，简化处理
        idx_prev = N[i - 2] - 1
        if idx_prev < 0: idx_prev = 0
        
        denom = (step * (i + 1) - t[i - 1] / dt)
        if denom == 0: denom = 1e-6
        
        Qin[i - 1] = QIN[idx_prev] + (QIN[N[i - 2]] - QIN[idx_prev]) * \
                     (t[i - 1] / dt - step * i) / denom
                     
        h[i - 2] = m * (Hw[i - 2] - Z[i - 2])

        if Hw[i - 2] <= Z[i - 2]:
            Qb[i - 2] = 0
        elif seita[i - 1] == pi / 2:
            Qb[i - 2] = Cd * B[i - 2] * (Hw[i - 2] - Z[i - 2]) ** 1.5
            if Qb[i - 2] < 0:
                Qb[i - 2] = 0
        else:
            term = Hw[i - 2] - Z[i - 2]
            if term < 0: term = 0
            Qb[i - 2] = 1.7 * B[i - 2] * term ** 1.5 + \
                        1.3 * tan(seita[i - 1]) * term ** 2.5
            if Qb[i - 2] < 0:
                Qb[i - 2] = 0

        dl_Hw = (Qin[i - 2] - Qb[i - 2]) / As[i - 2] * (t[i - 1] - t[i - 2])
        Hw[i - 1] = Hw[i - 2] + dl_Hw
        if Hw[i - 1] <= 0:
            Hw[i - 1] = 0
        As[i - 1] = fica * ((Hw[i - 1] + Db) ** 2) - ficb * (Hw[i - 1] + Db) + ficc
        
        denom_bt = (Z0 - Z_end)
        if denom_bt == 0: denom_bt = 1.0
        
        bt[i - 2] = bt_0 - ((Z0 - Z[i - 2]) / denom_bt) * (bt_0 - bt_end)
        if bt[i - 2] <= bt_end:
            bt[i - 2] = bt_end
            
        term_u = Hw[i - 2] - Z[i - 2]
        if term_u < 0: term_u = 0
        u[i - 2] = Cd * m ** (-1) * term_u ** 0.5
        
        term_h = h[i - 2]
        if term_h <= 0: term_h = 0.001
        
        c_[i - 2] = 5.75 * sqrt(g) * log(12 * term_h / (3 * d90))
        if c_[i - 2] == 0: c_[i - 2] = 0.001
            
        taob[i - 2] = pw * g * (u[i - 2] / c_[i - 2]) ** 2
        shields[i - 2] = taob[i - 2] / ((ps - pw) * g * d50)
        taoc[i - 2] = 2 / 3 * g * d50 * (ps - pw) * tan(fai)
        shields_c[i - 2] = taoc[i - 2] / ((2650 - pw) * g * d50)
        
        bt[i - 1] = bt_0 - ((Z0 - Z[i - 2]) / denom_bt) * (bt_0 - bt_end)
        if bt[i - 1] <= bt_end:
            bt[i - 1] = bt_end
            
        Lx[i - 2] = Z[i - 2] / sin(bt[i - 1])
        L[i - 2] = 320 + 2 * (Z0 - Z[i - 2]) / tan(bt_0)

        if shields[i - 2] > 1:
            fd = 1 / shields[i - 2]
        else:
            fd = 1

        D_ = d50 * ((ps / pw - 1) * g / v ** 2) ** (1 / 3)

        if shields[i - 2] > shields_c[i - 2]:
            if shields_c[i - 2] == 0: shields_c[i - 2] = 0.001
            E[i - 1] = 0.00033 * ps * ((ps / pw - 1) * g * d50) ** 0.5 * (D_) ** 0.3 * fd * \
                       ((shields[i - 2] - shields_c[i - 2]) / shields_c[i - 2]) ** 1.5
        else:
            E[i - 1] = 0

        if E[i - 1] > 0:
            dl_Z = E[i - 1] * (t[i - 1] - t[i - 2]) / (2650 * (1 - Por))
        else:
            dl_Z = 0

        Z[i - 1] = Z[i - 2] - dl_Z
        if Z[i - 1] < 0:
            Z[i - 1] = 0

        # 计算 Fd, Fr
        term_tan_a = tan(a[i - 1])
        if term_tan_a == 0: term_tan_a = 0.001
        term_tan_seita = tan(seita[i - 1])
        if term_tan_seita == 0: term_tan_seita = 0.001
        
        Fd[i - 1] = 0.5 * ps * g * (Hs - Z[i - 1]) ** 2 * (1 / term_tan_a - 1 / term_tan_seita) * sin(a[i - 1])
        Fr[i - 1] = 0.5 * ps * g * (Hs - Z[i - 1]) ** 2 * (1 / term_tan_a - 1 / term_tan_seita) * cos(a[i - 1]) * tan(fai) + \
                    (C * (Hs - Z[i - 1])) / sin(a[i - 1])

        H[i] = Hs - Z[i - 1]
        
        # 避免 H[i] 为 0
        H_val = H[i]
        if H_val <= 0: H_val = 0.001

        # 计算 sqrt 内部项
        sqrt_term = (16 * C ** 2) / (ps * H_val) ** 2 + 8 * C / (ps * H_val) * tan(fai)
        if sqrt_term < 0: sqrt_term = 0
        
        denom_seita = tan(fai) + (4 * C / (ps * H_val) - sqrt(sqrt_term) * (1 + tan(fai) ** 2))
        if denom_seita == 0: denom_seita = 0.001

        if Fd[i - 1] > Fr[i - 1]:
            B[i - 1] = B[i - 2] + 2 * dl_Z * (1 / sin(seita[i - 1]) - 1 / tan(seita[i - 1])) + \
                       ((Hs - Z[i - 1]) - (Hs - Z[i - 2])) / tan(seita[i - 1])
            B1[i - 1] = B1[i - 2] + 2 * dl_Z * 1 / sin(seita[i - 1]) + \
                        ((Hs - Z[i - 1]) - (Hs - Z[i - 2])) / tan(seita[i - 1])
            
            seita_s[i - 1] = atan((tan(fai) ** 2) / denom_seita)
            
            denom_a = (2 * C / (ps * H_val) + 1 / tan(seita[i - 1]))
            if denom_a == 0: denom_a = 0.001
            
            a[i] = atan(0.5 * (1 + tan(fai) / tan(seita[i - 1])) / denom_a)
            seita[i] = (seita_s[i - 1] + a[i]) / 2
        else:
            B[i - 1] = B[i - 2] + 2 * dl_Z * (1 / sin(seita[i - 1]) - 1 / tan(seita[i - 1]))
            B1[i - 1] = B1[i - 2] + 2 * dl_Z * 1 / sin(seita[i - 1])
            
            seita_s[i - 1] = atan((tan(fai) ** 2) / denom_seita)
            
            denom_a = (2 * C / (ps * H_val) + 1 / tan(seita[i - 1]))
            if denom_a == 0: denom_a = 0.001
            
            a[i] = atan(0.5 * (1 + tan(fai) / tan(seita[i - 1])) / denom_a)
            seita[i] = seita[i - 1]

        Hm[i - 1] = Hs - Z[i - 1]

    # 返回结果
    # 过滤掉 NaN 和 Inf
    Qb = np.nan_to_num(Qb)
    max_flow = float(np.max(Qb))
    
    # 计算曲风分类
    style = get_curve_style(Hs, B0, 100000.0, '土质为主') # 使用默认值或从params获取
    # 尝试从params获取更准确的值
    vol_val = float(params.get('volume', 100000.0))
    mat_val = params.get('material', '土质为主')
    style = get_curve_style(Hs, B0, vol_val, mat_val)

    # 构造图表数据
    chart_x = (t / dt).tolist()
    chart_y = (Qb).tolist() # 不除以35，保持原始单位
    
    return {
        "status": "success",
        "model": "VANRIJN",
        "peak_flow": max_flow,
        "curve_style": style,
        "result": max_flow, # For compatibility
        "chart_data": {
            "x": chart_x,
            "y": chart_y,
            "datasets": {
                "flow": chart_y,
                "water_level": Hw.tolist(),
                "bottom_elevation": Z.tolist(),
                "breach_width": B.tolist()
            }
        }
    }

if __name__ == "__main__":
    # 测试代码
    result = VANRIJN()
    print(f"Max Flow: {result['result']}")
