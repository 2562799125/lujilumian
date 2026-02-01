import numpy as np
import warnings
from backend.utils.model_utils import get_curve_style

# Clear warnings
warnings.filterwarnings('ignore')

def SMART(parameters=None):
    """
    SMART Model Calculation
    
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
        Hs = float(parameters.get('Hs', 30.0))
        Hw0 = float(parameters.get('Hw0', 28.0))
        Z0 = float(parameters.get('Z0', 0.0))
        B0 = float(parameters.get('B0', 10.0))
        d30 = float(parameters.get('d30', 0.005))
        d90 = float(parameters.get('d90', 0.02))
        
        # Handle array parameters (D50, Por0, Ps, FAI)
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
        D50 = parse_array('D50', 0.01)
        Ps = parse_array('Ps', 2650)
        FAI = parse_array('FAI', 0.5) # radians? check original
        
        # Other scalars
        bt_0 = float(parameters.get('bt_0', 1.0))
        bt_end = float(parameters.get('bt_end', 0.5))
        bt_up = float(parameters.get('bt_up', 1.0))
        Z_end = float(parameters.get('Z_end', 0.0))
        Z_1 = float(parameters.get('Z_1', 0.0))
        Db = float(parameters.get('Db', 0.0))
        L_1 = float(parameters.get('L_1', 50.0))
        
        step = float(parameters.get('step', 1.0))
        duration = float(parameters.get('duration', 100)) # Was n/step
        n = int(duration / step) if step > 0 else 100
        dt = float(parameters.get('dt', 1.0))
        
        fica = float(parameters.get('fica', 1.0))
        ficb = float(parameters.get('ficb', 0.0))
        ficc = float(parameters.get('ficc', 0.0))
        m = float(parameters.get('m', 1.0))
        
        stage1 = float(parameters.get('stage1', 10.0))
        stage2 = float(parameters.get('stage2', 20.0))
        stage3 = float(parameters.get('stage3', 30.0))
        state = float(parameters.get('state', 888))
        
        pw = float(parameters.get('pw', 1000.0))
        v = float(parameters.get('v', 1.14e-6))
        g = float(parameters.get('g', 9.81))
        
        # QIN (Inflow)
        qin_val = parameters.get('QIN', 0.0)
        if isinstance(qin_val, (list, np.ndarray)):
             QIN = np.array(qin_val)
             if len(QIN) < n:
                 QIN = np.pad(QIN, (0, n - len(QIN)), 'edge')
        else:
             QIN = np.ones(n+100) * float(qin_val)

        MI = D50[0] ** (1/6) / 8

        # Initialization
        As0 = fica * ((Hw0 + Db) ** 2) - ficb * (Hw0 + Db) + ficc
        Hm0 = Hs - Z0
        Hm = np.ones(n) * Hm0
        U = np.zeros(n)
        rr = np.zeros(n)
        t = np.zeros(n)
        Qb = np.zeros(n)
        Z = np.ones(n) * Z0
        Hw = np.ones(n) * Hw0
        As = np.ones(n) * As0
        B = np.ones(n) * B0
        y = np.zeros(n)
        A = np.zeros(n)
        u = np.zeros(n)
        
        # Initial Check Loop
        i = 1
        Shields = 0.0
        Shields_c = 1.0
        nn = 1
        
        # Safety limit for while loop
        max_iter = n
        
        while Shields < Shields_c and i < n:
            if state == 888:
                if Hm[i-1] < stage1:
                    d50_val = D50[0]
                    Por_val = Por0[0]
                    ps_val = Ps[0]
                    fai_val = FAI[0]
                elif stage1 <= Hm[i-1] < stage2:
                    d50_val = D50[1]
                    Por_val = Por0[1]
                    ps_val = Ps[1]
                    fai_val = FAI[1]
                elif stage2 <= Hm[i-1] < stage3:
                    d50_val = D50[2]
                    Por_val = Por0[2]
                    ps_val = Ps[2]
                    fai_val = FAI[2]
                else:
                    d50_val = D50[3]
                    Por_val = Por0[3]
                    ps_val = Ps[3]
                    fai_val = FAI[3]
            else:
                d50_val = D50[1]
                Por_val = Por0[0]
                ps_val = Ps[0]
                fai_val = FAI[0]

            t[i] = dt * step * i
            y[i-1] = m * (Hw[i-1] - Z0)
            Qb[i] = Cd * B0 * (Hw[i-1] - Z0) ** 1.5
            A[i-1] = fica * ((Hw[i-1] + Db) ** 2) - ficb * (Hw[i-1] + Db) + ficc
            
            if A[i-1] != 0:
                dl_H = (t[i] - t[i-1]) / A[i-1] * (QIN[0] - Qb[i])
            else:
                dl_H = 0
                
            Hw[i] = Hw[i-1] + dl_H
            
            val_root = Hw[i] - Z0
            if val_root < 0: val_root = 0
            u[i-1] = Cd * m ** (-1) * val_root ** 0.5
            
            if y[i-1] > 0:
                c_ = 5.75 * np.sqrt(9.81) * np.log(12 * y[i-1] / (3 * d90))
            else:
                c_ = 1.0 # Avoid div by zero
                
            if c_ == 0: c_ = 0.001
            
            taob_ = pw * 9.81 * (u[i-1] / c_) ** 2
            Shields = taob_ / ((ps_val - pw) * 9.81 * d50_val)
            taoc_ = (1 - Por_val) * d50_val * 9.81 * (np.tan(fai_val) * np.cos(bt_0) * (2650 - pw) - 2650 * np.sin(bt_0))
            Shields_c = taoc_ / ((2650 - pw) * g * d50_val)
            nn = i
            i += 1
        
        # Main Loop
        N_idx = np.zeros(n, dtype=int)
        Qin = np.zeros(n)
        rep = np.zeros(n)
        h = np.zeros(n)
        HH = np.zeros(n)
        bt = np.zeros(n)
        S = np.zeros(n)
        ct_b = np.zeros(n)
        ct = np.zeros(n)
        ct_c = np.zeros(n)
        Lx = np.zeros(n)
        L = np.zeros(n)
        P = np.zeros(n)
        C_val = np.zeros(n)
        Qs = np.zeros(n)
        taoc = np.zeros(n)
        taob = np.zeros(n)

        for i in range(nn, n):
            t[i] = dt * (i) * step
            
            # Parameter Selection
            if state == 888:
                if Hm[i-1] < stage1:
                    d50_val = D50[0]
                    Por_val = Por0[0]
                    ps_val = Ps[0]
                    fai_val = FAI[0]
                elif stage1 <= Hm[i-1] < stage2:
                    d50_val = D50[1]
                    Por_val = Por0[1]
                    ps_val = Ps[1]
                    fai_val = FAI[1]
                elif stage2 <= Hm[i-1] < stage3:
                    d50_val = D50[2]
                    Por_val = Por0[2]
                    ps_val = Ps[2]
                    fai_val = FAI[2]
                else:
                    d50_val = D50[3]
                    Por_val = Por0[3]
                    ps_val = Ps[3]
                    fai_val = FAI[3]
            else:
                d50_val = D50[1]
                Por_val = Por0[0]
                ps_val = Ps[0]
                fai_val = FAI[0]

            # Inflow interpolation
            N_idx[i-1] = int(round((t[i] + dt) / dt))
            idx = N_idx[i-1] - 1
            if idx >= len(QIN) - 1: idx = len(QIN) - 2
            if idx < 0: idx = 0
            
            Qin[i] = QIN[idx] # Simplified interpolation for safety

            rr[i-1] = Z[i-1] / Hs if Hs != 0 else 0
            if rr[i-1] <= 0: rr[i-1] = 0.001
            
            rep[i-1] = 2 * (-2.82 * np.log(rr[i-1]) + 0.351) * (Hs) ** 0.5
            B[i-1] = rep[i-1] * ((Hs - Z[i-1]) ** 0.5) / 4
            h[i-1] = m * (Hw[i-1] - Z[i-1])
            if h[i-1] < 0: h[i-1] = 0
            
            A[i-1] = (2/3) * rep[i-1] * h[i-1] ** (3/2)
            HH[i-1] = Z[i-1] + h[i-1] + U[i-1] ** 2 / (2 * g)
            
            Qb[i-1] = Cd * A[i-1] * HH[i-1] ** (1/2)
            if Qb[i-1] < 0: Qb[i-1] = 0
            
            if A[i-1] > 0:
                U[i] = Qb[i-1] / A[i-1]
            else:
                U[i] = 0
                
            dl_Hw = (Qin[i-1] - Qb[i-1]) / As[i-1] * (t[i] - t[i-1]) if As[i-1] != 0 else 0
            Hw[i] = Hw[i-1] + dl_Hw
            if Hw[i] <= 0: Hw[i] = 0
            
            As[i] = fica * ((Hw[i] + Db) ** 2) - ficb * (Hw[i] + Db) + ficc
            
            bt[i-1] = bt_0 - ((Z0 - Z[i-1]) / (Z0 - Z_end)) * (bt_0 - bt_end) if (Z0 - Z_end) != 0 else bt_0
            if bt[i-1] <= bt_end: bt[i-1] = bt_end
            
            if h[i-1] > 0:
                S[i-1] = (MI * U[i] / (h[i-1] ** (2/3))) ** 2
                ct_b[i-1] = (pw * g * MI ** 2 * (U[i] ** 2)) / h[i-1] ** (1/3)
            else:
                S[i-1] = 0
                ct_b[i-1] = 0
                
            ct[i-1] = ct_b[i-1] / ((ps_val - pw) * g * d50_val)
            
            if np.sin(bt[i-1]) != 0:
                Lx[i-1] = Z[i-1] / np.sin(bt[i-1])
            else:
                Lx[i-1] = 0
                
            if np.tan(bt[i-1]) != 0 and np.tan(bt_up) != 0:
                L[i-1] = L_1 - ((Z[i-1] - Z_1) / np.tan(bt[i-1])) - ((Z[i-1] - Z_1) / np.tan(bt_up))
            else:
                L[i-1] = L_1
                
            if L[i-1] <= 0: L[i-1] = Lx[i-1]
            
            taoc[i-1] = (1 - Por_val) * d50_val * g * (np.tan(fai_val) * np.cos(bt[i-1]) * (2650 - pw) - 2650 * np.sin(bt[i-1]))
            ct_c[i-1] = taoc[i-1] / ((2650 - pw) * 9.81 * d50_val)
            
            P[i-1] = 2 * h[i-1] + B[i-1]
            
            if h[i-1] > 0 and S[i-1] > 0:
                C_val[i-1] = U[i] / np.sqrt(g * h[i-1] * S[i-1])
            else:
                C_val[i-1] = 0
                
            Qs[i-1] = 4 * B[i-1] * (d90 / d30) ** 0.2 * C_val[i-1] * S[i-1] ** 0.6 * np.sqrt(ct[i-1]) * (ct[i-1] - ct_c[i-1]) * np.sqrt(((ps_val / pw - 1) * g * (d50_val) ** 3))
            
            if Qs[i-1] > 0:
                dl_Z = Qs[i-1] / (P[i-1] * L[i-1] * (1 - Por_val)) * (t[i] - t[i-1])
            else:
                dl_Z = 0
                
            Z[i] = Z[i-1] - dl_Z
            if Z[i] < 0: Z[i] = 0
            
            Hm[i] = Hs - Z[i]
            h[i] = m * (Hw[i] - Z[i])
            rr[i] = Z[i] / Hs if Hs != 0 else 0
            if rr[i] <= 0: rr[i] = 0.001
            
            rep[i] = 2 * (-2.82 * np.log(rr[i]) + 0.351) * (Hs) ** 0.5
            B[i] = rep[i] * ((Hs - Z[i]) ** 0.5) / 2
            
            if h[i] > 0:
                A[i] = (2/3) * rep[i] * h[i] ** (3/2)
            else:
                A[i] = 0
                
            HH[i] = Z[i] + h[i] + U[i] ** 2 / (2 * g)
            Qb[i] = Cd * A[i] * HH[i] ** (1/2)
            
            if Qb[i] < 0: Qb[i] = Qin[i]
            
            if A[i] > 0:
                U[i] = Qb[i] / A[i]
            else:
                U[i] = 0

        # Results
        peak_flow = np.max(Qb)
        breach_time = t[np.argmax(Qb)] / 3600.0 if np.argmax(Qb) > 0 else 0
        
        # Classification
        # Using get_curve_style from model_utils
        v_val = float(parameters.get('volume', 100000.0))
        mat_val = parameters.get('material', '土质为主')
        
        style = get_curve_style(Hs, B0, v_val, mat_val)
        
        classification = {
            'cluster_id': style,
            'curve_style': style,
            'description': f'Type {style} Curve'
        }
        
        return {
            'model': 'SMART',
            'result': float(peak_flow),
            'peak_flow': float(peak_flow),
            'status': 'success',
            'time_series': t.tolist(),
            'flow_series': Qb.tolist(),
            'water_level_series': Hw.tolist(),
            'breach_depth_series': (Hs - Z).tolist(),
            'breach_time': breach_time,
            'cluster_id': classification['cluster_id'],
            'curve_style': classification['curve_style'],
            'description': classification['description'],
            'chart_data': {
                'x': t.tolist(),
                'y': Qb.tolist(),
                'datasets': {
                    'flow': Qb.tolist(),
                    'water_level': Hw.tolist(),
                    'bottom_elevation': Z.tolist(),
                    'breach_width': B.tolist()
                }
            }
        }
        
    except Exception as e:
        return {
            'model': 'SMART',
            'result': 0.0,
            'status': 'error',
            'error': str(e),
            'msg': f'计算失败: {str(e)}'
        }
