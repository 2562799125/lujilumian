#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
模型工具模块 - 提供Python模型的调用功能
"""

import os
import sys
import logging
import importlib
import numpy as np

# 配置日志
logger = logging.getLogger(__name__)

# 质心数据 (Cluster Centroids)
# C1: [46.19, 707.93, 46.61, 16895.0]
# C2: [41.74, 640.20, 35.78, 5284.48]
# C3: [153.36, 2447.34, 527.54, 9083.24]
CENTROIDS = np.array([
    [46.19291008, 707.93338481, 46.60745161, 16895.0],
    [41.73911997, 640.20313299, 35.77670214, 5284.4768],
    [153.36098784, 2447.34339683, 527.5366958, 9083.23829787]
])

# 物质组成映射
MATERIAL_MAP = {
    '土质为主': 16894.78,
    '土含块石': 8211.76,
    '块石夹土': 3017.18,
    '块石为主': 3157.55
}

def get_curve_style(height, width, volume, material):
    """
    根据输入参数计算曲风分类 (Curve Style Classification)
    
    Args:
        height (float): 坝高 (m)
        width (float): 坝宽 (m)
        volume (float): 库容 (m^3)
        material (str): 物质组成
        
    Returns:
        int: 分类结果 (1, 2, or 3)
    """
    try:
        # 转换参数
        h = float(height)
        w = float(width)
        v = float(volume) / 10000.0 # 假设库容输入为m^3，转换为10^4 m^3
        
        # 映射物质组成
        m_val = MATERIAL_MAP.get(material, 16894.78) # 默认土质为主
        
        # 构造输入向量
        new_data = np.array([h, w, v, m_val])
        
        # 计算欧几里得距离
        # dist = sqrt(sum((x - c)^2))
        dists = np.sqrt(np.sum((CENTROIDS - new_data) ** 2, axis=1))
        
        # 找到最小距离的索引 (0, 1, 2) -> (1, 2, 3)
        cluster = np.argmin(dists) + 1
        
        return int(cluster)
        
    except Exception as e:
        logger.error(f"Error calculating curve style: {e}")
        return 1 # 默认返回1

def validate_parameters(parameters):
    """
    验证并清洗输入参数，防止非法值或过大计算量
    """
    if not parameters:
        return {}

    # 1. 基础物理量非负检查
    for key in ['height', 'width', 'volume', 'Hs', 'Hw0', 'B0', 'V0']:
        if key in parameters:
            try:
                val = float(parameters[key])
                if val < 0:
                    logger.warning(f"Parameter {key} is negative ({val}), clamping to 0")
                    parameters[key] = 0.0
            except:
                pass

    # 2. 计算量限制 (防止超时)
    # 限制 duration 最大值 (例如 48小时)
    if 'duration' in parameters:
        try:
            dur = float(parameters['duration'])
            if dur > 172800: # 48 hours
                logger.warning(f"Duration {dur} too large, clamping to 172800")
                parameters['duration'] = 172800.0
        except:
            parameters['duration'] = 3600.0

    # 限制 dt 最小值 (防止除零或无穷循环)
    if 'dt' in parameters:
        try:
            dt = float(parameters['dt'])
            if dt < 0.1:
                logger.warning(f"dt {dt} too small, clamping to 0.1")
                parameters['dt'] = 0.1
        except:
            parameters['dt'] = 1.0

    return parameters

def run_python_model(model_name, parameters):
    """
    运行Python模型并返回结果
    
    Args:
        model_name (str): 模型名称，如'VANRIJN'、'BREACH'等
        parameters (dict): 模型参数
    
    Returns:
        dict: 模型计算结果
    """
    try:
        # 验证参数
        parameters = validate_parameters(parameters)

        # 添加模型目录到Python路径
        model_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        models_path = os.path.join(model_dir, 'models')
        if models_path not in sys.path:
            sys.path.append(models_path)
        
        logger.info(f"Running Python model: {model_name} with params: {parameters}")
        
        # 动态导入模型模块
        try:
            # 假设模型文件都在 backend/models 目录下
            model_module = importlib.import_module(f"backend.models.{model_name}")
        except ImportError as e:
            logger.error(f"Failed to import model module {model_name}: {e}")
            try:
                # 尝试直接导入
                model_module = importlib.import_module(model_name)
            except ImportError as e2:
                logger.error(f"Failed to import model module {model_name} directly: {e2}")
                return {"error": f"模型 {model_name} 不存在或无法导入"}
        
        # 获取模型函数
        # 假设函数名与模块名相同
        model_func = getattr(model_module, model_name, None)
        
        if not model_func:
            # 如果没有同名函数，可能旧的模型文件是脚本形式
            # 这种情况下我们无法传参，只能尝试重新加载模块（如果有副作用的话）
            # 但鉴于我们已经开始重构，这里我们报错提示需要重构
            logger.error(f"Model function {model_name} not found in module {model_name}")
            return {"error": f"模型 {model_name} 未实现标准调用接口"}
        
        # 运行模型函数，传入参数
        result = model_func(parameters)
        
        # 计算曲风分类并添加到结果中
        if isinstance(result, dict):
            h = parameters.get('height', 60.0)
            w = parameters.get('width', 200.0)
            v = parameters.get('volume', 100000.0)
            mat = parameters.get('material', '土质为主')
            
            style = get_curve_style(h, w, v, mat)
            result['curve_style'] = style
        
        return result
    
    except Exception as e:
        logger.error(f"Error running Python model {model_name}: {e}", exc_info=True)
        return {"error": str(e)}
