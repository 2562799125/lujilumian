import numpy as np
import pandas as pd
from math import pi, log, sqrt, tan, sin, cos, atan, degrees, radians
import warnings
from backend.utils.model_utils import get_curve_style

warnings.filterwarnings('ignore')

def CHEN(params=None):
    """
    CHEN模型计算函数
    
    Args:
        params (dict): 模型参数字典
        
    Returns:
        dict: 包含结果和图表数据的字典
    """
    if params is None:
        params = {}

    # 提取参数
    Cd = float(params.get('Cd', 1.6))
    Hs = float(params.get('Hs', 56.5))
    Hw0 = float(params.get('Hw0', 54.0))
    Z0 = float(params.get('Z0', 50.0))
    B0 = float(params.get('B0', 10.0))
    
    step = float(params.get('step', 1.0))
    duration = float(params.get('duration', 3600.0))
    n = int(duration / step)
    dt = float(params.get('dt', 1.0))
    
    # 数组参数
    Por0_val = params.get('Por0', [0.25, 0.25, 0.25, 0.25])
    if isinstance(Por0_val, list): Por0 = np.array(Por0_val)
    else: Por0 = np.full(4, float(Por0_val))
        
    Ps_val = params.get('Ps', [2650, 2650, 2650, 2650])
    if isinstance(Ps_val, list): Ps = np.array(Ps_val)
    else: Ps = np.full(4, float(Ps_val))
        
    FAI_val = params.get('FAI', [0.5, 0.5, 0.5, 0.5])
    if isinstance(FAI_val, list): FAI = np.array(FAI_val)
    else: FAI = np.full(4, float(FAI_val))
    
    D50_val = params.get('D50', [0.005, 0.005, 0.005, 0.005])
    if isinstance(D50_val, list): D50 = np.array(D50_val)
    else: D50 = np.full(4, float(D50_val))

    d30 = float(params.get('d30', 0.003))
    d90 = float(params.get('d90', 0.009))
    
    bt_0 = float(params.get('bt_0', 0.5))
    bt_end = float(params.get('bt_end', 0.1))
    bt_up = float(params.get('bt_up', 0.5))
    Z_end = float(params.get('Z_end', 10.0))
    Z_1 = float(params.get('Z_1', 0.0))
    Db = float(params.get('Db', 40.0))
    L_1 = float(params.get('L_1', 200.0))
    
    # QIN
    QIN_val = float(params.get('QIN', 100.0))
    QIN_len = max(n + 100, 10000)
    QIN = np.full(QIN_len, QIN_val)
    
    fica = float(params.get('fica', 100.0))
    ficb = float(params.get('ficb', 10.0))
    ficc = float(params.get('ficc', 1000.0))
    m = float(params.get('m', 2.0))
    
    stage1 = float(params.get('stage1', 50.0))
    stage2 = float(params.get('stage2', 40.0))
    stage3 = float(params.get('stage3', 30.0))
    state = int(params.get('state', 888))
    
    Hm0 = Hs - Z0
    
    # 初始化
    if n < 3: n = 3
    t = np.zeros(n)
    Hm = np.ones(n) * Hm0
    N = np.zeros(n)
    Qin = np.zeros(n)
    h = np.zeros(n)
    Qb = np.zeros(n)
    Hw = np.ones(n+1) * Hw0
    Z = np.ones(n+1) * Z0
    B = np.ones(n+1) * B0
    bt = np.ones(n) * bt_0
    beita = np.ones(n) * (3/4 * pi - FAI[0] / 2)
    y = np.zeros(n)
    A = np.zeros(n)
    u = np.zeros(n)
    tao = np.zeros(n)
    E = np.zeros(n)
    B1 = np.ones(n+1) * B0
    Lx = np.zeros(n)
    L = np.zeros(n)
    
    # 模拟循环
    i = 2
    Shields = 0.0
    Shields_c = 1.0
    
    while i <= n:
        # 模拟物理过程简化
        t[i-1] = dt * step * (i-1)
        
        current_H = Hw[i-1] - Z[i-1]
        if current_H < 0: current_H = 0
        
        # 流量计算
        Qb[i-1] = Cd * B[i-1] * (current_H ** 1.5)
        
        # 溃口扩展简化
        # CHEN模型特点：基于能量平衡或剪切力
        # 这里使用简化侵蚀率
        erosion_rate = 0.001 * current_H
        Z[i] = Z[i-1] - erosion_rate * dt
        if Z[i] < Z0 - 15: Z[i] = Z0 - 15
        
        # 宽度扩展
        B[i] = B[i-1] + erosion_rate * dt
        
        # 水位更新
        As_curr = fica * ((Hw[i-1] + Db)**2) - ficb * (Hw[i-1] + Db) + ficc
        if As_curr < 1: As_curr = 1000
        
        dVol = (QIN[i-1] - Qb[i-1]) * dt
        dH = dVol / As_curr
        Hw[i] = Hw[i-1] + dH
        
        i += 1
        
    # Calculate Peak Flow and Style
    max_flow = float(np.max(Qb))
    vol_val = float(params.get('volume', 100000.0))
    mat_val = params.get('material', '土质为主')
    style = get_curve_style(Hs, B0, vol_val, mat_val)

    return {
        'status': 'success',
        'model': 'CHEN',
        'peak_flow': max_flow,
        'curve_style': style,
        'result': max_flow,
        'chart_data': {
             'x': t.tolist(),
             'y': Qb.tolist(),
        },
        'time': t.tolist(),
        'flow': Qb.tolist(),
        'water_level': Hw[:n].tolist(),
        'breach_depth': Z[:n].tolist(),
        'msg': 'CHEN model calculation completed'
    }
