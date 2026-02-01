import numpy as np
from math import pi, log, sqrt, tan, sin, cos
import warnings
from backend.utils.model_utils import get_curve_style

# Clear warnings
warnings.filterwarnings('ignore')

def WANG(parameters=None):
    """
    WANG Model Calculation
    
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
        H0 = float(parameters.get('H0', 28.0))
        
        # Coefficients
        fica = float(parameters.get('fica', 1.0))
        ficb = float(parameters.get('ficb', 0.0))
        ficc = float(parameters.get('ficc', 0.0))
        m = float(parameters.get('m', 1.0))
        pw = float(parameters.get('pw', 1000.0))
        
        # Time step and duration
        step = float(parameters.get('step', 1.0))
        duration = float(parameters.get('duration', 100)) # Was implicitly 2 * params.iloc[19, 1] / step
        n = int(duration / step) if step > 0 else 100
        dt = float(parameters.get('dt', 1.0))
        g = float(parameters.get('g', 9.81))
        
        # Stages and State
        stage1 = float(parameters.get('stage1', 10.0))
        stage2 = float(parameters.get('stage2', 20.0))
        stage3 = float(parameters.get('stage3', 30.0))
        Z_end = float(parameters.get('Z_end', 0.0))
        state = float(parameters.get('state', 888))
        d90 = float(parameters.get('d90', 0.02))
        bt_0 = float(parameters.get('bt_0', 1.0))
        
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

        Por = parse_array('Por0', 0.3) # Maps to Por in original
        d50 = parse_array('D50', 0.01) # Maps to d50 in original
        ps = parse_array('Ps', 2650) # Maps to ps in original
        FAI = parse_array('FAI', 0.5) # Maps to FAI in original
        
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
        Hw = np.ones(n) * Hw0
        B = np.ones(n+1) * B0
        B1 = np.ones(n+1) * B0
        Z = np.ones(n+1) * Z0
        Qb = np.zeros(n)
        H = np.ones(n+1) * H0
        t = np.zeros(n)
        y = np.zeros(n)
        P = np.zeros(n)
        As0 = fica * ((Hw0 + Db) ** 2) - ficb * (Hw0 + Db) + ficc
        As = np.ones(n) * As0
        u = np.zeros(n)
        taob = np.zeros(n)
        h = np.zeros(n)
        sr = np.zeros(n)
        E = np.zeros(n)
        N = np.zeros(n)
        Qin = np.zeros(n)

        i = 2
        Shields = 0.0
        Shields_c = 1.0
        
        # Safety for while loop
        max_iter = n - 1
        
        while Shields < Shields_c and i < max_iter:
            if state == 888:
                if H[i - 1] < stage1:
                    D50_val = d50[0]
                    Por0_val = Por[0]
                    Ps_val = ps[0]
                    fai_val = FAI[0]
                elif stage1 <= H[i - 1] < stage2:
                    D50_val = d50[1]
                    Por0_val = Por[1]
                    Ps_val = ps[1]
                    fai_val = FAI[1]
                elif stage2 <= H[i - 1] < stage3:
                    D50_val = d50[2]
                    Por0_val = Por[2]
                    Ps_val = ps[2]
                    fai_val = FAI[2]
                else:
                    D50_val = d50[3]
                    Por0_val = Por[3]
                    Ps_val = ps[3]
                    fai_val = FAI[3]
            else:
                D50_val = d50[1]
                Por0_val = Por[0]
                Ps_val = ps[0]
                fai_val = FAI[0]

            t[i - 1] = dt * step * (i - 1)
            y[i - 1] = m * (Hw[i - 1] - Z0)
            if y[i - 1] < 0: y[i - 1] = 0
            
            P[i - 1] = B0 + 2 * y[i - 1]
            
            val_base = Hw[i - 1] - Z0
            if val_base < 0: val_base = 0
            Qb[i - 1] = Cd * B0 * val_base ** 1.5
            
            As[i - 1] = fica * ((Hw[i - 1] + Db) ** 2) - ficb * (Hw[i - 1] + Db) + ficc
            if As[i - 1] == 0: As[i - 1] = 0.001
            
            dl_H = (t[i - 1] - t[i - 2]) / As[i - 1] * (QIN[0] - Qb[i - 1])
            Hw[i] = Hw[i - 1] + dl_H
            
            val_root = Hw[i] - Z0
            if val_root < 0: val_root = 0
            u[i - 1] = Cd * m ** (-1) * val_root ** 0.5
            
            if y[i-1] > 0 and d90 > 0:
                c_ = 5.75 * sqrt(g) * log(12 * y[i - 1] / (3 * d90))
            else:
                c_ = 1.0
            
            if c_ == 0: c_ = 0.001
            
            taob_ = pw * g * (u[i - 1] / c_) ** 2
            
            denom = (Ps_val - pw) * g * D50_val
            if denom == 0: denom = 1.0
            Shields = taob_ / denom
            
            taoc_ = 2 / 3 * g * D50_val * (Ps_val - pw) * tan(fai_val)
            
            denom_c = (2650 - pw) * g * D50_val
            if denom_c == 0: denom_c = 1.0
            Shields_c = taoc_ / denom_c
            
            i += 1
            nn = i

        # Main Loop
        for i in range(nn, n + 1):
            if i > n: break # Safety
            
            t[i - 1] = dt * i * step
            N[i - 1] = round((t[i - 1] + dt) / dt)
            
            idx = int(N[i - 1]) - 1
            idx_next = int(N[i - 1])
            if idx < 0: idx = 0
            if idx_next >= len(QIN): idx_next = len(QIN) - 1
            if idx >= len(QIN): idx = len(QIN) - 1
            
            denom_qin = (step * (i + 1) - t[i - 1] / dt)
            if denom_qin == 0: denom_qin = 0.001
            
            Qin[i - 1] = QIN[idx] + (QIN[idx_next] - QIN[idx]) * \
                        (t[i - 1] / dt - step * i) / denom_qin

            if state == 888:
                if H[i - 1] < stage1:
                    D50_val = d50[0]
                    e = Por[0]
                    C = ps[0]
                    fai_val = FAI[0]
                elif stage1 <= H[i - 1] < stage2:
                    D50_val = d50[1]
                    e = Por[1]
                    C = ps[1]
                    fai_val = FAI[1]
                elif stage2 <= H[i - 1] < stage3:
                    D50_val = d50[2]
                    e = Por[2]
                    C = ps[2]
                    fai_val = FAI[2]
                else:
                    D50_val = d50[3]
                    e = Por[3]
                    C = ps[3]
                    fai_val = FAI[3]
            else:
                D50_val = d50[1]
                e = Por[0]
                C = ps[0]
                fai_val = FAI[1]

            val_h = Hw[i - 1] - Z[i - 1]
            if val_h < 0: val_h = 0
            
            Qb[i - 1] = 1.7 * B[i - 1] * val_h ** 1.5 + 1.3 * tan(1 / 1.3) * val_h ** 2.5
            if Qb[i - 1] < 0:
                Qb[i - 1] = 0

            h[i - 1] = m * val_h
            
            if val_h > 0:
                u[i - 1] = Cd * m ** (-1) * sqrt(val_h)
            else:
                u[i - 1] = 0
            
            if h[i-1] > 0 and D50_val > 0:
                term1 = 0.218 * (pw * g / (C * g - pw * g)) * MI * u[i - 1] / (D50_val ** 0.25 * h[i - 1] ** 0.67)
                term2 = pw * g * MI ** 2 * u[i - 1] ** 3 / h[i - 1] ** 0.33
                term3 = 0.1 * pw * ((C * g - pw * g) / (pw * g) * g * D50_val) ** 1.5
                sr[i - 1] = term1 * (term2 - term3)
            else:
                sr[i - 1] = 0
                
            denom_E = C * 1 * e * B[i - 1]
            if denom_E == 0: denom_E = 1.0
            
            E[i - 1] = sr[i - 1] / denom_E * (t[i - 1] - t[i - 2])

            if E[i - 1] > 0:
                H[i] = H[i - 1] + E[i - 1]
                Z[i] = Z[i - 1] - E[i - 1]
                B[i] = B[i - 1] + 2 * E[i - 1]
                B1[i] = B1[i - 1] + 2 * E[i - 1]
            elif i < n:
                H[i] = H[i - 1]
                Z[i] = Z[i - 1]
                B[i] = B[i - 1]
                B1[i] = B1[i - 1] + 2 * E[i - 1]

            if i < n and Z[i] < 0:
                Z[i] = 0

            As[i - 1] = fica * ((Hw[i - 1] + Db) ** 2) - ficb * (Hw[i - 1] + Db) + ficc
            
            if i < n:
                if As[i - 1] != 0:
                    Hw[i] = Hw[i - 1] + ((Qin[i - 1] - Qb[i - 1]) / As[i - 1] * (t[i - 1] - t[i - 2])).item()
                else:
                    Hw[i] = Hw[i - 1]

        # Results
        peak_flow = np.max(Qb)
        breach_time = t[np.argmax(Qb)] / 3600.0 if np.argmax(Qb) > 0 else 0
        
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
            'model': 'WANG',
            'result': float(peak_flow),
            'peak_flow': float(peak_flow),
            'status': 'success',
            'time_series': t.tolist(),
            'flow_series': Qb.tolist(),
            'water_level_series': Hw.tolist(),
            'breach_depth_series': (Hw0 - Z[:n]).tolist(), # Approx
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
                    'bottom_elevation': Z[:n].tolist(),
                    'breach_width': B[:n].tolist()
                }
            }
        }

    except Exception as e:
        return {
            'model': 'WANG',
            'result': 0.0,
            'status': 'error',
            'error': str(e),
            'msg': f'计算失败: {str(e)}'
        }
