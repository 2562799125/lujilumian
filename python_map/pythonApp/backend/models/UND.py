#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
UND模块 - 集成多个模型并与MATLAB结果进行比较
"""

import numpy as np
import logging

# 配置日志
logger = logging.getLogger(__name__)

from ..utils.model_utils import get_curve_style, MATERIAL_MAP

def UND(parameters=None):
    """
    Run multiple models and compare with MATLAB results to find the best fit.
    
    Args:
        parameters (dict): Input parameters
        
    Returns:
        dict: Standardized result with best model's data
    """
    if parameters is None:
        return {'status': 'error', 'message': 'No parameters provided'}

    try:
        # 导入MATLAB工具
        from ..utils.matlab_utils import run_matlab_script
        
        # Parse parameters
        try:
            height = float(parameters.get('height', 60.0))
            width = float(parameters.get('width', 200.0))
            volume = float(parameters.get('volume', 100000.0))
            material = parameters.get('material', '土质为主')
            
            # Get material value
            if 'material_value' in parameters:
                material_value = float(parameters['material_value'])
            else:
                material_value = MATERIAL_MAP.get(material, 16894.78)
                
            # Update parameters with parsed values for consistency
            parameters['height'] = height
            parameters['width'] = width
            parameters['volume'] = volume
            parameters['material_value'] = material_value
            
            # Map standard parameters to model-specific parameters
            
            # 1. Height & Water Level
            parameters['Hs'] = height         # Dam Height
            parameters['Hw0'] = height        # Initial Water Level (Assumed full)
            parameters['Hd'] = height         # Dam Height (some models use Hd)
            
            # 2. Volume
            parameters['V0'] = volume         # Initial Volume
            parameters['Vw0'] = volume        # Initial Water Volume
            
            # 3. Width (Dam Geometry)
            parameters['L0'] = width          # Dam Crest Width
            parameters['L_1'] = width * 3     # Dam Bottom Width (Estimate: 1:1 slope approx)
            
            # 4. Volume-Elevation Curve Approximation (Linear: V = ficb * H)
            # V = fica*H^2 + ficb*H + ficc
            # We set fica=0, ficc=0, so ficb = V0 / Hw0
            if height > 0:
                ficb_approx = volume / height
                parameters['fica'] = 0.0
                parameters['ficb'] = ficb_approx
                parameters['ficc'] = 0.0
            
            # 5. Breach Geometry (Defaults if not in params)
            if 'B0' not in parameters:
                parameters['B0'] = min(50.0, width / 5) # Breach bottom width
            
            if 'Z0' not in parameters:
                 # Breach bottom elevation (Assume base of dam is 0, or Z0 is relative?)
                 # Usually Z0 is elevation of breach bottom.
                 # If Hs is height relative to base, Z0 might be 0?
                 # Or if Hs is absolute elevation?
                 # Params usually imply relative height for simplified models.
                 # Let's assume Z0 = 0 (breach goes to bottom) or H/2?
                 # Most models: Z0 is breach bottom elevation.
                 # If Hs is 82, and we want full breach, Z0 should be 0.
                 parameters['Z0'] = 0.0

            # Ensure Hs, B0, Hw0 etc are present for models
            
        except Exception as e:
            return {'status': 'error', 'message': f'Parameter parsing error: {str(e)}'}
        
        # 运行MATLAB脚本
        logger.info("Running MATLAB scripts...")
        output_Q_result = run_matlab_script('Main_program_Q', parameters)
        # output_T_result = run_matlab_script('Main_program_T', parameters) # Optional if we only focus on Flow
        
        if 'error' in output_Q_result:
            logger.error(f"MATLAB execution failed: {output_Q_result.get('error')}")
            return {'status': 'error', 'message': f"MATLAB error: {output_Q_result.get('error')}"}
            
        output_Q = output_Q_result['result']
        
        # 导入各个模型
        from . import BREACH, CHEN, DAMBRK, MPM, SMART, VANRIJN, WANG, YANG
        
        models = {
            'BREACH': BREACH.BREACH,
            'CHEN': CHEN.CHEN,
            'DAMBRK': DAMBRK.DAMBRK,
            'MPM': MPM.MPM,
            'SMART': SMART.SMART,
            'VANRIJN': VANRIJN.VANRIJN,
            'WANG': WANG.WANG,
            'YANG': YANG.YANG
        }
        
        best_model_name = None
        min_ape = float('inf')
        best_model_data = None
        
        comparison_results = []
        
        for name, model_func in models.items():
            try:
                # Run model with parameters
                res = model_func(parameters)
                
                if res.get('status') == 'success':
                    peak_flow = res.get('peak_flow', 0)
                    
                    # Calculate APE (Absolute Percentage Error) with Matlab result
                    if output_Q != 0:
                        ape = abs(output_Q - peak_flow) / abs(output_Q) * 100
                    else:
                        ape = abs(peak_flow) # Should not happen if output_Q is valid
                        
                    comparison_results.append({
                        'model': name,
                        'peak_flow': peak_flow,
                        'ape': ape
                    })
                    
                    if ape < min_ape:
                        min_ape = ape
                        best_model_name = name
                        best_model_data = res
            except Exception as e:
                logger.error(f"Error running model {name}: {e}")
                continue
                
        if best_model_name and best_model_data:
            logger.info(f"MATLAB Q: {output_Q}, Best Model: {best_model_name} (APE: {min_ape:.2f}%)")
            
            # Enhance the result with comparison info
            best_model_data['model'] = f"UND (Best: {best_model_name})"
            best_model_data['comparison'] = {
                'matlab_q': output_Q,
                'best_model': best_model_name,
                'ape': min_ape,
                'all_results': comparison_results
            }
            
            return best_model_data
        else:
            return {'status': 'error', 'message': 'All models failed or comparison failed'}

    except Exception as e:
        logger.error(f"UND execution error: {e}")
        return {'status': 'error', 'message': str(e)}