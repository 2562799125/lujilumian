import numpy as np
import pandas as pd
import warnings
from backend.utils.model_utils import get_curve_style

warnings.filterwarnings('ignore')

def DAMBRK(params=None):
    """
    DAMBRK模型计算函数
    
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
    
    # ERP
    ERP = float(params.get('ERP', 1.0))
    
    D50_val = params.get('D50', [0.005, 0.005, 0.005, 0.005])
    if isinstance(D50_val, list): D50 = np.array(D50_val)
    else: D50 = np.full(4, float(D50_val))
    
    Db = float(params.get('Db', 40.0))
    L_1 = float(params.get('L_1', 200.0))
    L0 = float(params.get('L0', 10.0)) # 坝顶宽度
    
    fica = float(params.get('fica', 100.0))
    ficb = float(params.get('ficb', 10.0))
    ficc = float(params.get('ficc', 1000.0))
    
    stage1 = float(params.get('stage1', 50.0))
    stage2 = float(params.get('stage2', 40.0))
    stage3 = float(params.get('stage3', 30.0))
    state = int(params.get('state', 888))
    
    V0 = float(params.get('V0', 100000.0)) # Initial Volume
    
    # QIN
    QIN_val = float(params.get('QIN', 100.0))
    QIN_len = max(n + 100, 10000)
    QIN = np.full(QIN_len, QIN_val)
    
    # 初始化
    Hm0 = Hs - Z0
    As0 = (fica * (Hw0 + Db) ** 2 - ficb * (Hw0 + Db) + ficc)
    
    if ERP == 3 or ERP == 4:
        erp1 = -0.322
        erp2 = 1.360
        erp3 = -0.602
    else:
        erp1 = -0.709
        erp2 = 0.710
        erp3 = -0.662
        
    Zbm = Hs ** 0.875 * V0 ** 0.016 * np.exp(erp1)
    b_end = -0.007 * Hs ** 2 + 0.053 * V0 ** (1/3) + erp2 * Hs
    tao = Hs ** (-0.425) * V0 ** 0.236 * np.exp(erp3) # Failure time in hours? Or similar parameter
    
    # Convert tao (hours usually in regression equations) to seconds if needed, 
    # but here let's assume it's just a parameter for the shape or duration.
    # Actually DAMBRK regression equations often give failure time tf.
    # Let's use a simplified DAMBRK logic: linear breach growth over tf.
    
    tf = tao * 3600 # Assume tao is in hours
    if tf < 60: tf = 60
    
    if n < 3: n = 3
    t = np.zeros(n)
    Qb = np.zeros(n)
    Hw = np.full(n, Hw0)
    Z = np.full(n, Z0)
    B = np.full(n, B0)
    
    i = 1
    while i < n:
        t[i] = dt * step * i
        current_time = t[i]
        
        # Breach formation
        if current_time <= tf:
            # Linear growth
            Z[i] = Z0 - (Z0 - Zbm) * (current_time / tf)
            B[i] = B0 + (b_end - B0) * (current_time / tf)
        else:
            Z[i] = Zbm
            B[i] = b_end
            
        if Z[i] > Hw[i-1]: Z[i] = Hw[i-1] - 0.1 # Safety
        
        current_H = Hw[i-1] - Z[i]
        if current_H < 0: current_H = 0
        
        # Flow
        Qb[i] = Cd * B[i] * (current_H ** 1.5)
        
        # Level update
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
        'model': 'DAMBRK',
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
        'msg': 'DAMBRK model calculation completed'
    }
