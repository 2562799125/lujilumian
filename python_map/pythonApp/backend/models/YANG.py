import numpy as np
from math import pi, log, sqrt, tan, sin, cos, exp
import warnings
from backend.utils.model_utils import get_curve_style

# Clear warnings
warnings.filterwarnings('ignore')

def YANG(parameters=None):
    """
    YANG Model Calculation
    
    Args:
        parameters (dict): Input parameters
        
    Returns:
        dict: Calculation results
    """
    if parameters is None:
        return {'error': 'No parameters provided'}

    try:
        # Extract parameters with defaults
        Cd = float(parameters.get('Cd', 0.6))
        Hw0 = float(parameters.get('Hw0', 28.0))
        Z0 = float(parameters.get('Z0', 0.0))
        B0 = float(parameters.get('B0', 10.0))
        Db = float(parameters.get('Db', 0.0))
        Dt = float(parameters.get('Dt', 30.0)) # 初始总高
        H0 = Dt - Z0
        
        # Coefficients
        fica = float(parameters.get('fica', 1.0))
        ficb = float(parameters.get('ficb', 0.0))
        ficc = float(parameters.get('ficc', 0.0))
        m = float(parameters.get('m', 1.0))
        pw = float(parameters.get('pw', 1000.0))
        c_cohesion = float(parameters.get('c', 0.0)) # 粘聚力
        UC = float(parameters.get('UC', 1.0)) # 不确定性系数
        
        # Time step and duration
        step = float(parameters.get('step', 1.0))
        duration = float(parameters.get('duration', 100))
        n = int(duration / step) if step > 0 else 100
        dt = float(parameters.get('dt', 1.0))
        g = float(parameters.get('g', 9.81))
        v = float(parameters.get('v', 1.14e-6))
        
        # Stages and State
        stage1 = float(parameters.get('stage1', 10.0))
        stage2 = float(parameters.get('stage2', 20.0))
        stage3 = float(parameters.get('stage3', 30.0))
        Z_end = float(parameters.get('Z_end', 0.0))
        state = float(parameters.get('state', 888))
        d90 = float(parameters.get('d90', 0.02))
        bt_0 = float(parameters.get('bt_0', 1.0))
        bt_end = float(parameters.get('bt_end', 0.5))
        bt_up = float(parameters.get('bt_up', 1.0))
        L_1 = float(parameters.get('L_1', 50.0))
        
        # Handle array parameters
        def parse_array(key, default_val, length=4):
            val = parameters.get(key)
            if isinstance(val, list):
                return np.array(val)
            if isinstance(val, str):
                try:
                    parts = [float(x) for x in val.split(',')]
                    if len(parts) >= length:
                        return np.array(parts[:length])
                    return np.array(parts + [parts[-1]] * (length - len(parts)))
                except:
                    pass
            return np.ones(length) * float(val if val is not None else default_val)

        Por0 = parse_array('Por0', 0.3)
        d50 = parse_array('D50', 0.01)
        ps = parse_array('Ps', 2650)
        FAI = parse_array('FAI', 0.5)
        
        MI = d50[1] ** (1 / 6) / 12  # Manning coefficient
        
        # QIN (Inflow)
        qin_val = parameters.get('QIN', 0.0)
        if isinstance(qin_val, (list, np.ndarray)):
             QIN = np.array(qin_val)
             if len(QIN) < n:
                 QIN = np.pad(QIN, (0, n - len(QIN)), 'edge')
        else:
             QIN = np.ones(n+100) * float(qin_val)

        # Initialize arrays
        Hw = np.ones(n+1) * Hw0
        Z = np.ones(n+1) * Z0
        B = np.ones(n+1) * B0
        B1 = np.ones(n+1) * B0
        H = np.ones(n+1) * H0
        Qb = np.zeros(n+1) # Changed to n+1 to match Hw size
        t = np.zeros(n+1) # Changed to n+1
        seita = np.ones(n+1) * (pi / 2)
        
        # Initial loop
        i = 1
        Shields = 0.0
        Shields_c = 1.0
        max_iter = n
        
        while Shields < Shields_c and i < max_iter:
            if state == 888:
                if H[i-1] < stage1:
                    D50_val = d50[0]
                    Por_val = Por0[0]
                    Ps_val = ps[0]
                    fai_val = FAI[0]
                elif stage1 <= H[i-1] < stage2:
                    D50_val = d50[1]
                    Por_val = Por0[1]
                    Ps_val = ps[1]
                    fai_val = FAI[1]
                elif stage2 <= H[i-1] < stage3:
                    D50_val = d50[2]
                    Por_val = Por0[2]
                    Ps_val = ps[2]
                    fai_val = FAI[2]
                else:
                    D50_val = d50[3]
                    Por_val = Por0[3]
                    Ps_val = ps[3]
                    fai_val = FAI[3]
            else:
                D50_val = d50[1]
                Por_val = Por0[0]
                Ps_val = ps[0]
                fai_val = FAI[0]

            t[i] = dt * step * i
            y_val = m * (Hw[i-1] - Z0)
            if y_val < 0: y_val = 0
            
            val_base = Hw[i-1] - Z0
            if val_base < 0: val_base = 0
            Qb[i] = Cd * B0 * val_base ** 1.5
            
            As_val = fica * ((Hw[i-1] + Db) ** 2) - ficb * (Hw[i-1] + Db) + ficc
            if As_val == 0: As_val = 0.001
            
            dl_H = (t[i] - t[i-1]) / As_val * (QIN[0] - Qb[i])
            Hw[i] = Hw[i-1] + dl_H
            
            val_root = Hw[i] - Z0
            if val_root < 0: val_root = 0
            u_val = Cd * m ** (-1) * val_root ** 0.5
            
            if y_val > 0 and d90 > 0:
                c_ = 5.75 * sqrt(g) * log(12 * y_val / (3 * d90))
            else:
                c_ = 1.0
            if c_ == 0: c_ = 0.001
            
            taob = pw * g * (u_val / c_) ** 2
            
            denom = (Ps_val - pw) * g * D50_val
            if denom == 0: denom = 1.0
            Shields = taob / denom
            
            taoc = 2 / 3 * g * D50_val * (Ps_val - pw) * tan(fai_val)
            denom_c = (2650 - pw) * g * D50_val
            if denom_c == 0: denom_c = 1.0
            Shields_c = taoc / denom_c
            
            i += 1
            nn = i

        # Variables for main loop
        N = np.zeros(n+1)
        Qin = np.zeros(n+1)
        U = np.zeros(n+1)
        h = np.zeros(n+1)
        wm = np.zeros(n+1)
        S = np.zeros(n+1)
        U_ = np.zeros(n+1)
        Critical_C = np.zeros(n+1)
        Vcr = np.zeros(n+1)
        ct = np.zeros(n+1)
        bt = np.zeros(n+1)
        L = np.zeros(n+1)
        sr = np.zeros(n+1)
        E1 = np.zeros(n+1)
        
        # Main Loop
        for i in range(nn, n):
            t[i] = i * step * dt
            
            if state == 888:
                if H[i] < stage1:
                    D50_val = d50[0]
                    e = Por0[0]
                    Ps_val = ps[0]
                    fai_val = FAI[0]
                elif stage1 <= H[i] < stage2:
                    D50_val = d50[1]
                    e = Por0[1]
                    Ps_val = ps[1]
                    fai_val = FAI[1]
                elif stage2 <= H[i] < stage3:
                    D50_val = d50[2]
                    e = Por0[2]
                    Ps_val = ps[2]
                    fai_val = FAI[2]
                else:
                    D50_val = d50[3]
                    e = Por0[3]
                    Ps_val = ps[3]
                    fai_val = FAI[3]
            else:
                D50_val = d50[1]
                e = Por0[0]
                Ps_val = ps[0]
                fai_val = FAI[0]

            N[i] = round((t[i] + dt) / dt)
            idx = int(N[i]) - 1
            idx_next = int(N[i])
            if idx < 0: idx = 0
            if idx_next >= len(QIN): idx_next = len(QIN) - 1
            if idx >= len(QIN): idx = len(QIN) - 1
            
            denom_qin = (step * (i + 2) - t[i] / dt)
            if denom_qin == 0: denom_qin = 0.001
            
            Qin[i] = QIN[idx] + (QIN[idx_next] - QIN[idx]) * \
                    (t[i] / dt - step * (i + 1)) / denom_qin
            
            c1 = 1.7
            c2 = 1.3
            val_h = Hw[i] - Z[i]
            if val_h < 0: val_h = 0
            
            Qb[i] = c1 * B[i] * val_h ** 1.5 + c2 * tan(pi / 2 - seita[i]) * val_h ** 2.5
            if Qb[i-1] < 0: Qb[i-1] = 0
            
            h[i] = val_h * m
            DD50 = D50_val
            gg = g
            vv = v
            
            if D50_val <= 1e-4:
                wm[i] = (2650 / pw - 1) * gg * DD50 ** 2 / (18 * vv)
            elif 1e-4 < D50_val <= 1e-3:
                D_ = ((2650 / pw - 1) * gg / vv ** 2) ** (1/3) * DD50
                if D_ == 0: D_ = 0.001
                wm[i] = 10 * vv / DD50 * (sqrt(1 + 0.01 * D_ ** 3) - 1)
            else:
                wm[i] = 1.1 * sqrt((2650 / pw - 1) * gg * DD50)
                
            U[i] = Cd * sqrt(val_h) if val_h > 0 else 0
            
            if h[i] > 0:
                S[i] = (MI * U[i] / (h[i] ** (2/3))) ** 2
                U_[i] = sqrt(g * h[i] * S[i])
                Critical_C[i] = U_[i] * DD50 / v
            else:
                S[i] = 0
                U_[i] = 0
                Critical_C[i] = 0
                
            if 1.2 < Critical_C[i] < 70:
                denom_log = U_[i] * DD50 / v
                if denom_log <= 0: denom_log = 0.001
                val_log = log(denom_log) - 0.06
                if val_log == 0: val_log = 0.001
                Vcr[i] = (2.5 * val_log ** (-1) + 0.66) * wm[i]
            else:
                Vcr[i] = 2.05 * wm[i]
                
            term1_log = wm[i] * DD50 / v
            term2_log = U_[i] / wm[i] if wm[i] != 0 else 0
            
            if term1_log <= 0: term1_log = 0.001
            if term2_log <= 0: term2_log = 0.001
            
            ct[i] = exp(5.435 - 0.286 * log(term1_log) - 0.457 * log(term2_log) +
                        (1.799 - 0.409 * log(term1_log) - 0.314 * log(term2_log)) * log(S[i] if S[i]>0 else 0.001))
            
            if ct[i] > 0.1: ct[i] = 0.1
            
            bt[i] = bt_0 - (Z0 - Z[i]) / (Z0 - Z_end) * (bt_0 - bt_end) if (Z0 - Z_end) != 0 else bt_0
            if bt[i] < bt_end: bt[i] = bt_end
            
            L[i] = L_1 - (Z[i] - Z_end) / tan(bt[i]) - (Z[i] - Z_end) / tan(bt_up) if tan(bt[i])!=0 and tan(bt_up)!=0 else L_1
            
            sr[i] = ct[i] * U[i] * h[i] if h[i] > 0 else 0
            
            E1[i] = sr[i] / (L[i] * (1 - e) * B[i]) * (t[i] - t[i-1]) if (L[i] * (1 - e) * B[i]) != 0 else 0
            
            Z[i+1] = Z[i] - E1[i]
            if Z[i+1] < 0: Z[i+1] = 0
            
            H[i+1] = Dt - Z[i+1]
            B[i+1] = B[i] + 2 * E1[i]
            
            As_val = fica * ((Hw[i] + Db) ** 2) - ficb * (Hw[i] + Db) + ficc
            if As_val == 0: As_val = 0.001
            
            Hw[i+1] = Hw[i] + (Qin[i] - Qb[i]) / As_val * (t[i] - t[i-1])

        # Results (slice to n)
        Qb_final = Qb[:n]
        t_final = t[:n]
        Hw_final = Hw[:n]
        Z_final = Z[:n]
        B_final = B[:n]
        
        peak_flow = np.max(Qb_final)
        breach_time = t_final[np.argmax(Qb_final)] / 3600.0 if np.argmax(Qb_final) > 0 else 0
        
        # Classification
        v_val = float(parameters.get('volume', 100000.0))
        mat_val = parameters.get('material', '土质为主')
        
        style = get_curve_style(Hw0, B0, v_val, mat_val)
        
        classification = {
            'cluster_id': style,
            'curve_style': style,
            'description': f'Type {style} Curve'
        }
        
        return {
            'model': 'YANG',
            'result': float(peak_flow),
            'peak_flow': float(peak_flow),
            'status': 'success',
            'time_series': t_final.tolist(),
            'flow_series': Qb_final.tolist(),
            'water_level_series': Hw_final.tolist(),
            'breach_depth_series': (Hw0 - Z_final).tolist(),
            'breach_time': breach_time,
            'cluster_id': classification['cluster_id'],
            'curve_style': classification['curve_style'],
            'description': classification['description'],
            'chart_data': {
                'x': t_final.tolist(),
                'y': Qb_final.tolist(),
                'datasets': {
                    'flow': Qb_final.tolist(),
                    'water_level': Hw_final.tolist(),
                    'bottom_elevation': Z_final.tolist(),
                    'breach_width': B_final.tolist()
                }
            }
        }

    except Exception as e:
        return {
            'model': 'YANG',
            'result': 0.0,
            'status': 'error',
            'error': str(e),
            'msg': f'计算失败: {str(e)}'
        }
