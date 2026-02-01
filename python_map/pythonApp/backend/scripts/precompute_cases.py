#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Pre-compute model results for all available cases to enable instant frontend loading.
Generates frontend/data/precomputed_cases.json
"""

import os
import sys
import json
import logging
import numpy as np
from pathlib import Path

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Add project root to sys.path
# Script is in backend/scripts/
# Root is ../../.. from here (python_map/pythonApp)
current_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.append(project_root)

try:
    from backend.utils.data_utils import get_case_data
    from backend.utils.model_utils import run_python_model
except ImportError as e:
    logger.error(f"Failed to import backend modules: {e}")
    logger.info(f"sys.path: {sys.path}")
    sys.exit(1)

class NumpyEncoder(json.JSONEncoder):
    """ Special json encoder for numpy types """
    def default(self, obj):
        if isinstance(obj, np.integer):
            return int(obj)
        elif isinstance(obj, np.floating):
            return float(obj)
        elif isinstance(obj, np.ndarray):
            return obj.tolist()
        return super(NumpyEncoder, self).default(obj)

def prepare_und_parameters(parameters):
    """
    Prepare parameters for UND model, similar to api_routes.py _process_model_request
    """
    input_params = parameters.copy()
    
    # Extract basic params
    height = float(parameters.get('height', 0))
    width = float(parameters.get('width', 0))
    volume = float(parameters.get('volume', 0))
    material = parameters.get('material', '土质为主')
    
    # Material map
    material_map = {
        '土质为主': 16894.78, 
        '土含块石': 8211.76, 
        '块石夹土': 3017.18, 
        '块石为主': 3157.55
    }
    material_value = material_map.get(material, 16894.78)
    
    # Update params
    input_params['material_value'] = material_value
    input_params['height'] = height
    input_params['width'] = width
    input_params['volume'] = volume
    
    # Model specific mappings
    if 'Hs' not in input_params:
        input_params['Hs'] = height
    if 'Hw0' not in input_params:
        input_params['Hw0'] = height * 0.9
    if 'B0' not in input_params:
        input_params['B0'] = width if width > 0 else 10.0
    if 'Z0' not in input_params:
        input_params['Z0'] = 0.0
        
    # Add defaults for optional params to ensure model stability
    if 'duration' not in input_params:
        input_params['duration'] = 172800.0 # 48 hours
    if 'dt' not in input_params:
        input_params['dt'] = 0.1
        
    return input_params

def main():
    logger.info("Starting pre-computation of case results...")
    
    # 1. Get all cases
    cases = get_case_data()
    logger.info(f"Found {len(cases)} cases.")
    
    results = {}
    
    # 2. Iterate and compute
    for case in cases:
        case_name = case.get('name')
        if not case_name:
            continue
            
        logger.info(f"Processing case: {case_name}")
        
        try:
            # Prepare params
            params = prepare_und_parameters(case)
            
            # Run UND model
            # Note: run_python_model validates params internally too
            model_result = run_python_model('UND', params)
            
            if 'error' in model_result:
                logger.warning(f"Error computing case {case_name}: {model_result['error']}")
                continue
                
            # Structure the result
            # We want to store everything needed for the frontend
            precomputed_data = {
                'model': 'UND',
                'parameters': params,
                'result': model_result.get('result'), # Peak flow
                'peak_flow': model_result.get('result'),
                'curve_style': model_result.get('curve_style'),
                'chart_data': model_result.get('chart_data'),
                'time_series': model_result.get('time_series'),
                'flow_series': model_result.get('flow_series'),
                'status': 'success'
            }
            
            # Filter out NaNs in chart data to keep JSON valid
            # (Frontend also handles this, but better to be clean)
            if 'chart_data' in precomputed_data and precomputed_data['chart_data']:
                cd = precomputed_data['chart_data']
                if 'x' in cd:
                    cd['x'] = [None if np.isnan(x) else x for x in cd['x']]
                if 'y' in cd:
                    cd['y'] = [None if np.isnan(y) else y for y in cd['y']]
            
            results[case_name] = precomputed_data
            logger.info(f"Successfully computed {case_name}. Peak flow: {precomputed_data['peak_flow']}")
            
        except Exception as e:
            logger.error(f"Exception processing case {case_name}: {e}")
            
    # 3. Save to JSON
    output_path = Path(project_root) / 'frontend' / 'data' / 'precomputed_cases.json'
    
    try:
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(results, f, cls=NumpyEncoder, ensure_ascii=False, indent=2)
        logger.info(f"Saved pre-computed results to {output_path}")
    except Exception as e:
        logger.error(f"Failed to save results: {e}")

if __name__ == "__main__":
    main()
