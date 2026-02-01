#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
数据工具模块 - 提供数据处理和获取功能
"""

import os
import logging
import numpy as np
import pandas as pd
from pathlib import Path

# 配置日志
logger = logging.getLogger(__name__)

# 配置路径
# Navigate up from backend/utils/data_utils.py -> backend/utils -> backend -> pythonApp -> python_map
INPUT_DIR = Path(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))) / "myFloodRoutingSys" / "dam" / "input"

# Known coordinates for specific cases (since they are not in the Excel files)
KNOWN_LOCATIONS = {
    '丹巴梅龙沟': {'lat': 30.9810, 'lon': 102.0250, 'risk': 'high'},
    '泸定县烂田湾': {'lat': 29.5909, 'lon': 102.1797, 'risk': 'medium'},
    '唐家山堰塞坝': {'lat': 31.8467, 'lon': 104.4272, 'risk': 'high'},
    '唐家山': {'lat': 31.8467, 'lon': 104.4272, 'risk': 'high'},
    '白格': {'lat': 31.08, 'lon': 98.70, 'risk': 'high'},
    '白格1103': {'lat': 31.08, 'lon': 98.70, 'risk': 'high'},
    '色东普': {'lat': 29.76, 'lon': 94.92, 'risk': 'high'},
    '易贡': {'lat': 30.09, 'lon': 94.94, 'risk': 'high'},
    '红石岩': {'lat': 27.35, 'lon': 103.38, 'risk': 'high'}
}

def get_case_data():
    """
    获取案例数据
    
    Returns:
        list: 案例数据列表
    """
    try:
        case_data = []
        loaded_names = set()
        
        # 1. Scan for Excel files in INPUT_DIR (Prioritize Real Data)
        if INPUT_DIR.exists():
            for file_path in INPUT_DIR.glob("params*.xlsx"):
                # Extract name from filename
                filename = file_path.stem # e.g., "params 唐家山"
                
                # Filter out backup files
                if "副本" in filename or "copy" in filename.lower() or "~$" in filename:
                    continue
                    
                name = filename.replace("params", "").strip()
                if not name or name in ["", "1", "2", "3", "4", "5", "6"]:
                    continue # Skip generic names or use them with caution
                
                # Try to read some data from the file
                try:
                    df = pd.read_excel(file_path, header=None)
                    # Convert to dict for easier lookup {param_name: value}
                    # Assuming col 0 is name, col 1 is value
                    params = dict(zip(df[0], df[1]))
                    
                    # 1. Height
                    height = params.get('坝体顶部高程', params.get('Initial Water Level', 0))
                    if height == 0:
                        height = params.get('高度', 0)
                        
                    # 2. Volume
                    volume = params.get('库容', params.get('初始库容', 0))
                    
                    # 3. Width
                    width = params.get('坝体顶部宽度', params.get('河道宽度', params.get('坝体底部宽度', 0)))
                    
                    # 4. Material
                    material = '未知'
                    d50 = params.get('d50', None)
                    if d50 is not None:
                        try:
                            d50_val = float(d50)
                            if d50_val < 0.005:
                                material = '土质为主'
                            elif d50_val < 0.05:
                                material = '土含块石'
                            elif d50_val < 0.2:
                                material = '块石夹土'
                            else:
                                material = '块石为主'
                        except:
                            pass
                            
                    date = params.get('发生时间', '未知')
                    
                    # Determine location
                    loc = KNOWN_LOCATIONS.get(name, {})
                    if not loc:
                        # Try partial match
                        for k, v in KNOWN_LOCATIONS.items():
                            if k in name:
                                loc = v
                                break
                    
                    lat = loc.get('lat', 30.0 + np.random.rand())
                    lon = loc.get('lon', 100.0 + np.random.rand())
                    risk = loc.get('risk', 'medium')
                    
                    case = {
                        'id': len(case_data) + 1,
                        'name': name,
                        'longitude': float(lon),
                        'latitude': float(lat),
                        'risk': risk,
                        'date': str(date) if date != '未知' else '未知',
                        'height': float(height) if isinstance(height, (int, float)) else 0,
                        'width': float(width) if isinstance(width, (int, float)) else 0,
                        'volume': float(volume) if isinstance(volume, (int, float)) else 0,
                        'material': material,
                        'params': params  # Store raw params for calculation
                    }
                    case_data.append(case)
                    loaded_names.add(name)
                    
                except Exception as e:
                    logger.warning(f"Failed to read {file_path.name}: {e}")
                    continue

        # 2. Add Sample Data if not present (Fallback)
        sample_cases = create_sample_data()
        for s_case in sample_cases:
            # Check if similar name already loaded
            is_loaded = False
            for loaded_name in loaded_names:
                if s_case['name'] in loaded_name or loaded_name in s_case['name']:
                    is_loaded = True
                    break
            
            if not is_loaded:
                s_case['id'] = len(case_data) + 1
                case_data.append(s_case)

        return case_data
    
    except Exception as e:
        logger.error(f"Error loading case data: {e}")
        return create_sample_data()

def create_sample_data():
    """
    创建示例数据
    
    Returns:
        list: 示例数据列表
    """
    return [
        {
            'id': 1,
            'name': '丹巴梅龙沟',
            'longitude': 102.0250,
            'latitude': 30.9810,
            'risk': 'high',
            'date': '2008-05-12',
            'height': 85,
            'width': 320,
            'volume': 680,
            'material': '土含块石'
        },
        {
            'id': 2,
            'name': '泸定县烂田湾',
            'longitude': 102.1797,
            'latitude': 29.5909,
            'risk': 'medium',
            'date': '2010-08-13',
            'height': 65,
            'width': 280,
            'volume': 450,
            'material': '块石夹土'
        },
        {
            'id': 3,
            'name': '唐家山堰塞坝',
            'longitude': 104.4272,
            'latitude': 31.8467,
            'risk': 'high',
            'date': '2008-05-12',
            'height': 124,
            'width': 803,
            'volume': 2400,
            'material': '块石为主'
        }
    ]

def get_dam_data(case_id):
    """
    获取大坝数据
    
    Args:
        case_id (int): 案例ID
    
    Returns:
        dict: 大坝数据
    """
    try:
        cases = get_case_data()
        case = next((c for c in cases if c['id'] == case_id), None)
        
        if not case:
            return {'error': 'Case not found'}
        
        # 生成模拟数据
        time_series = np.linspace(0, 10, 20)
        water_level = 70 + 5 * np.sin(time_series) + np.random.randn(20)
        flow_rate = 100 + 20 * np.sin(time_series + 1) + np.random.randn(20) * 5
        
        return {
            'case_id': case_id,
            'name': case.get('name', f'案例{case_id}'),
            'time_series': time_series.tolist(),
            'water_level': water_level.tolist(),
            'flow_rate': flow_rate.tolist()
        }
    
    except Exception as e:
        logger.error(f"Error getting dam data for case {case_id}: {e}")
        return {'error': str(e)}

def get_locations():
    """
    获取所有地点数据
    
    Returns:
        list: 地点数据列表
    """
    try:
        cases = get_case_data()
        locations = []
        
        for case in cases:
            locations.append({
                'Name': case.get('name', ''),
                'Lat': case.get('latitude', 0),
                'Lon': case.get('longitude', 0),
                'Risk': case.get('risk', 'medium')
            })
        
        return locations
    
    except Exception as e:
        logger.error(f"Error getting locations: {e}")
        return [
            {'Name': '丹巴梅龙沟', 'Lat': 30.9810, 'Lon': 102.0250, 'Risk': 'high'},
            {'Name': '泸定县烂田湾', 'Lat': 29.5909, 'Lon': 102.1797, 'Risk': 'medium'},
            {'Name': '唐家山堰塞坝', 'Lat': 31.8467, 'Lon': 104.4272, 'Risk': 'high'}
        ]