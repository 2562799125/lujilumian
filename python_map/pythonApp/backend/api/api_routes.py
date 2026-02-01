#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
API路由模块 - 处理所有API请求
"""

import json
import os
import sys
import time
from pathlib import Path
from flask import Blueprint, request, jsonify, current_app

# 导入工具函数
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from utils.matlab_utils import run_matlab_script
from utils.model_utils import run_python_model
from utils.data_utils import get_case_data, get_dam_data, get_locations
from utils.monitor_utils import record_performance, get_model_stats
from utils.db_utils import save_prediction
from utils.risk_assessment import process_risk_data

# 创建Blueprint
api_bp = Blueprint('api', __name__, url_prefix='/api')

@api_bp.route('/risk-map', methods=['GET'])
def get_risk_map_data():
    """获取风险地图数据"""
    try:
        # 尝试查找数据文件
        # 1. 绝对路径 (用户提供)
        file_path = '/Users/elysiafucaros/Library/Mobile Documents/com~apple~CloudDocs/Desktop/程序设计与应用/溃坝原先/论文用数据集.xlsx'
        
        # 2. 相对路径 (作为备用)
        if not os.path.exists(file_path):
            current_dir = os.path.dirname(os.path.abspath(__file__))
            # .../backend/api -> .../backend -> .../pythonApp -> .../python_map -> .../溃坝原先
            project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(current_dir))))
            file_path = os.path.join(project_root, '论文用数据集.xlsx')
            
        if not os.path.exists(file_path):
            return jsonify({'error': 'Data file not found', 'path': file_path}), 404

        points, total, error = process_risk_data(file_path)
        
        if error:
            return jsonify({'error': error}), 500
            
        return jsonify({
            'total_points': total,
            'points': points
        })
    except Exception as e:
        current_app.logger.error(f"Error processing risk map data: {e}")
        return jsonify({'error': str(e)}), 500

@api_bp.route('/monitor/stats', methods=['GET'])
def get_monitor_stats():
    """获取模型性能统计"""
    try:
        stats = get_model_stats()
        return jsonify(stats)
    except Exception as e:
        current_app.logger.error(f"Error getting monitor stats: {e}")
        return jsonify({'error': str(e)}), 500

@api_bp.route('/cases', methods=['GET'])
def get_cases():
    """获取所有案例数据"""
    try:
        cases = get_case_data()
        return jsonify({'cases': cases})
    except Exception as e:
        current_app.logger.error(f"Error getting cases: {e}")
        return jsonify({'error': str(e)}), 500

@api_bp.route('/cases/<int:case_id>', methods=['GET'])
def get_case(case_id):
    """获取指定案例数据"""
    try:
        cases = get_case_data()
        case = next((c for c in cases if c['id'] == case_id), None)
        if case:
            return jsonify(case)
        return jsonify({'error': 'Case not found'}), 404
    except Exception as e:
        current_app.logger.error(f"Error getting case {case_id}: {e}")
        return jsonify({'error': str(e)}), 500

@api_bp.route('/cases/<int:case_id>/dam-data', methods=['GET'])
def get_dam_data_api(case_id):
    """获取指定案例的大坝数据"""
    try:
        dam_data = get_dam_data(case_id)
        return jsonify(dam_data)
    except Exception as e:
        current_app.logger.error(f"Error getting dam data for case {case_id}: {e}")
        return jsonify({'error': str(e)}), 500

@api_bp.route('/locations', methods=['GET'])
def get_locations_api():
    """获取所有地点数据"""
    try:
        locations = get_locations()
        return jsonify({'locations': locations})
    except Exception as e:
        current_app.logger.error(f"Error getting locations: {e}")
        return jsonify({'error': str(e)}), 500

@api_bp.route('/models/calculate', methods=['POST'])
def calculate_model():
    """计算模型结果 (通用接口)"""
    try:
        data = request.get_json()
        model_type = data.get('model', 'model1')
        parameters = data.get('parameters', {})
        
        return _process_model_request(model_type, parameters)
    
    except Exception as e:
        current_app.logger.error(f"Server error: {e}")
        return jsonify({
            'error': '服务器错误',
            'details': str(e)
        }), 500

@api_bp.route('/models/breach', methods=['POST'])
def calculate_breach():
    """BREACH模型专用接口"""
    try:
        data = request.get_json()
        parameters = data.get('parameters', {})
        return _process_model_request('BREACH', parameters)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@api_bp.route('/models/chen', methods=['POST'])
def calculate_chen():
    """CHEN模型专用接口"""
    try:
        data = request.get_json()
        parameters = data.get('parameters', {})
        return _process_model_request('CHEN', parameters)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@api_bp.route('/models/dambrk', methods=['POST'])
def calculate_dambrk():
    """DAMBRK模型专用接口"""
    try:
        data = request.get_json()
        parameters = data.get('parameters', {})
        return _process_model_request('DAMBRK', parameters)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@api_bp.route('/models/mpm', methods=['POST'])
def calculate_mpm():
    """MPM模型专用接口"""
    try:
        data = request.get_json()
        parameters = data.get('parameters', {})
        return _process_model_request('MPM', parameters)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@api_bp.route('/models/vanrijn', methods=['POST'])
def calculate_vanrijn():
    """VANRIJN模型专用接口"""
    try:
        data = request.get_json()
        parameters = data.get('parameters', {})
        return _process_model_request('VANRIJN', parameters)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

def _process_model_request(model_type, parameters):
    """处理模型请求的通用函数"""
    start_time = time.time()
    status = 'success'
    error_msg = ''
    
    try:
        # 参数验证
        required_params = ['height', 'width', 'volume', 'material']
        
        # 准备输入参数 (复制所有参数)
        input_params = parameters.copy()
        
        # 提取并转换基本参数 (如果存在)
        height = float(parameters.get('height', 0))
        width = float(parameters.get('width', 0))
        volume = float(parameters.get('volume', 0))
        material = parameters.get('material', '土质为主')
        
        # 根据材料类型映射到数值
        material_map = {
            '土质为主': 16894.78, 
            '土含块石': 8211.76, 
            '块石夹土': 3017.18, 
            '块石为主': 3157.55
        }
        material_value = material_map.get(material, 16894.78)
        
        # 更新/添加通用映射参数
        input_params['material_value'] = material_value
        # 确保基本参数也在input_params中
        input_params['height'] = height
        input_params['width'] = width
        input_params['volume'] = volume
        
        # 为特定模型映射参数
        if 'Hs' not in input_params:
            input_params['Hs'] = height
        if 'Hw0' not in input_params:
            input_params['Hw0'] = height * 0.9
        if 'B0' not in input_params:
            input_params['B0'] = width if width > 0 else 10.0
        if 'Z0' not in input_params:
            input_params['Z0'] = 0.0
            
        # 根据模型类型调用不同的计算函数
        if model_type == 'peak_flow':
            result = run_matlab_script('Main_program_Q', input_params)
        elif model_type == 'breach_time':
            result = run_matlab_script('Main_program_T', input_params)
        elif model_type in ['VANRIJN', 'BREACH', 'CHEN', 'DAMBRK', 'MPM', 'SMART', 'WANG', 'YANG', 'UND']:
            result = run_python_model(model_type, input_params)
        else:
            status = 'failure'
            error_msg = f'未知模型类型: {model_type}'
            return jsonify({
                'error': '未知模型类型',
                'model': model_type
            }), 400
        
        # 检查计算结果是否有错误
        if 'error' in result:
            status = 'failure'
            error_msg = result['error']
            return jsonify({
                'error': '计算错误',
                'details': result['error']
            }), 500
        
        # 构建响应
        response = {
            'model': model_type,
            'parameters': parameters,
            'result': result.get('result', result)
        }
        
        if model_type in ['VANRIJN', 'BREACH', 'CHEN', 'DAMBRK', 'MPM', 'SMART', 'WANG', 'YANG', 'UND']:
            response.update(result)
        
        # Save to database
        try:
            save_prediction(model_type, parameters, result, status='success')
        except Exception as db_err:
            current_app.logger.error(f"Failed to save prediction to DB: {db_err}")
        
        return jsonify(response)

    except Exception as e:
        status = 'failure'
        error_msg = str(e)
        # Try to save failure to database
        try:
            save_prediction(model_type, parameters, {}, status='failure', error_msg=error_msg)
        except:
            pass
        raise e
    finally:
        record_performance(model_type, start_time, status, error_msg)

