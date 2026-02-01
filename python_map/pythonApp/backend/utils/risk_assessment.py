import pandas as pd
import re
import numpy as np

def dms_to_dd(dms_str):
    """
    Convert DMS string (e.g., 23°09'24"N) to Decimal Degrees.
    Returns None if parsing fails.
    """
    if not isinstance(dms_str, str):
        return None
    
    # Regex to capture Degrees, Minutes, Seconds, Direction
    # Support both 23°09'24"N and 120°38'18"E format
    # Sometimes seconds might be missing or decimal
    pattern = r"(\d+)°(\d+)'([\d\.]+)\"?([NSEW])"
    match = re.match(pattern, dms_str.strip())
    
    if match:
        d, m, s, direction = match.groups()
        dd = float(d) + float(m)/60 + float(s)/3600
        
        if direction in ['S', 'W']:
            dd *= -1
            
        return dd
    return None

def parse_coordinates(coord_str):
    """
    Parse coordinate string "Lat Long" to (lat, lon).
    Example: 23°09'24"N 120°38'18"E
    """
    if not isinstance(coord_str, str):
        return None, None
        
    parts = coord_str.split()
    if len(parts) != 2:
        return None, None
        
    lat = dms_to_dd(parts[0])
    lon = dms_to_dd(parts[1])
    
    return lat, lon

def classify_single_point(row):
    """
    Classify a single data point based on the table criteria.
    Returns: 'Low', 'Medium', 'High' (merging Extreme into High)
    """
    risks = [] # 0: Low, 1: Medium, 2: High, 3: Extreme
    
    # 1. Lake Volume (10^6 m^3 in file -> 10^8 m^3 for table)
    # Table: Extreme >= 1.0, High 0.1-1.0, Medium 0.01-0.1, Low <= 0.01
    try:
        vol_raw = float(row['堰塞湖库容（106m3）'])
        if not np.isnan(vol_raw):
            vol = vol_raw / 100.0 # Convert to 10^8 m^3
            if vol >= 1.0: risks.append(3)
            elif vol >= 0.1: risks.append(2)
            elif vol >= 0.01: risks.append(1)
            else: risks.append(0)
    except:
        pass

    # 2. Inflow (m^3/s)
    # Table: Extreme >= 150, High 50-150, Medium 10-50, Low <= 10
    try:
        inflow = float(row['上游流量（m3/s）'])
        if not np.isnan(inflow):
            if inflow >= 150: risks.append(3)
            elif inflow >= 50: risks.append(2)
            elif inflow >= 10: risks.append(1)
            else: risks.append(0)
    except:
        pass
        
    # 3. Geometry (H, L/H)
    # L assumed to be '坝宽' (Streamwise Length based on context), H is '坝高'
    try:
        H = float(row['坝高'])
        L = float(row['坝宽']) # Assuming '坝宽' is Streamwise Length (L)
        
        if not np.isnan(H) and not np.isnan(L) and H > 0:
            ratio = L / H
            
            # Logic from table
            geo_risk = 0
            
            # Extreme Logic
            if (H >= 70 and ratio < 20) or (70 > H >= 30 and ratio <= 5):
                geo_risk = 3
            # High Logic
            elif (H >= 70 and ratio >= 20) or (70 > H >= 30 and 20 > ratio > 5) or (30 > H >= 15 and ratio <= 5):
                geo_risk = 2
            # Medium Logic
            elif (70 > H >= 30 and ratio >= 20) or (30 > H >= 15 and 20 > ratio > 5) or (H < 15 and ratio <= 5):
                geo_risk = 1
            # Low Logic
            elif (30 > H >= 15 and ratio >= 20) or (H < 15 and ratio > 5):
                geo_risk = 0
                
            risks.append(geo_risk)
    except:
        pass
        
    # Final Decision: Max Risk
    if not risks:
        return 'Unknown'
        
    max_risk = max(risks)
    
    if max_risk >= 2: return 'High' # Merge Extreme (3) and High (2)
    if max_risk == 1: return 'Medium'
    return 'Low'

def process_risk_data(file_path):
    """
    Process the Excel file and return list of points with classification.
    """
    try:
        df = pd.read_excel(file_path)
    except Exception as e:
        return [], 0, str(e)
        
    points = []
    total_count = len(df)
    
    for _, row in df.iterrows():
        lat, lon = parse_coordinates(str(row['经纬度']))
        if lat is None or lon is None:
            continue
            
        risk = classify_single_point(row)
        if risk == 'Unknown':
            continue # Skip unknown risks or map to grey? User wants 3 colors. Skip for now or map to Low?
                     # Better to skip to keep map clean or default to Low. Let's skip.
        
        # Color Mapping
        color = 'green'
        if risk == 'Medium': color = 'yellow'
        if risk == 'High': color = 'red'
        
        points.append({
            'name': str(row.get('名称', 'Unknown')),
            'lat': lat,
            'lng': lon,
            'risk': risk,
            'color': color,
            'details': {
                'height': str(row.get('坝高', '-')),
                'width': str(row.get('坝宽', '-')),
                'volume': str(row.get('堰塞湖库容（106m3）', '-')),
                'inflow': str(row.get('上游流量（m3/s）', '-')),
                'dam_type': str(row.get('坝体结构', '-')),
                'time': str(row.get('形成或溃决时间', '-')),
                'location': str(row.get('坝址位置', '-')),
                'cause': str(row.get('溃决原因', '-'))
            }
        })
        
    return points, total_count, None
