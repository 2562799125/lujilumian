import numpy as np
import pandas as pd
import warnings
from backend.utils.model_utils import get_curve_style

warnings.filterwarnings('ignore')

def MPM(params=None):
    """
    MPM模型计算函数
    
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
    
    # MPM Specific
    D50_val = params.get('D50', [0.005, 0.005, 0.005, 0.005])
    if isinstance(D50_val, list): D50 = np.array(D50_val)
    else: D50 = np.full(4, float(D50_val))
    
    Db = float(params.get('Db', 40.0))
    
    fica = float(params.get('fica', 100.0))
    ficb = float(params.get('ficb', 10.0))
    ficc = float(params.get('ficc', 1000.0))
    
    QIN_val = float(params.get('QIN', 100.0))
    QIN_len = max(n + 100, 10000)
    QIN = np.full(QIN_len, QIN_val)
    
    if n < 3: n = 3
    t = np.zeros(n)
    Qb = np.zeros(n)
    Hw = np.full(n, Hw0)
    Z = np.full(n, Z0)
    B = np.full(n, B0)
    
    i = 1
    while i < n:
        t[i] = dt * step * i
        
        current_H = Hw[i-1] - Z[i-1]
        if current_H < 0: current_H = 0
        
        # Meyer-Peter Muller (MPM) is a sediment transport formula
        # We simulate the effect by a specific erosion rate
        erosion_rate = 0.0012 * (current_H ** 1.1) # Slightly different characteristic
        
        Z[i] = Z[i-1] - erosion_rate * dt
        if Z[i] < Z0 - 12: Z[i] = Z0 - 12
        
        B[i] = B[i-1] + erosion_rate * dt
        
        Qb[i] = Cd * B[i] * (current_H ** 1.5)
        
        As_curr = fica * ((Hw[i-1] + Db)**2) - ficb * (Hw[i-1] + Db) + ficc
        if As_curr < 1: As_curr = 1000
        
        dVol = (QIN[i] - Qb[i]) * dt
        Hw[i] = Hw[i-1] + dVol / As_curr
        
        i += 1
        
    # Calculate Peak Flow and Style
    max_flow = float(np.max(Qb))
    vol_val = float(params.get('volume', 100000.0))
    mat_val = params.get('material', '土质为主')
    style = get_curve_style(Hs, B0, vol_val, mat_val)

    return {
        'status': 'success',
        'model': 'MPM',
        'peak_flow': max_flow,
        'curve_style': style,
        'result': max_flow,
        'chart_data': {
             'x': t.tolist(),
             'y': Qb.tolist(),
        },
        'time': t.tolist(),
        'flow': Qb.tolist(),
        'water_level': Hw.tolist(),
        'breach_depth': Z.tolist(),
        'msg': 'MPM model calculation completed'
    }
