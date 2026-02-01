#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Batch Processing Utility
Handles batch execution of dam breach models for historical cases.
"""

import logging
import json
import time
import os
from pathlib import Path
from datetime import datetime

# Import internal modules
# Assuming this file is in backend/utils/
from .data_utils import get_case_data
from ..models.UND import UND

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class BatchProcessor:
    def __init__(self):
        self.cases = []
        self.results = []
        self.output_dir = Path(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))) / "data" / "batch_results"
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
    def load_data(self):
        """Load all available cases using data_utils"""
        logger.info("Loading case data...")
        self.cases = get_case_data()
        logger.info(f"Loaded {len(self.cases)} cases for processing")
        return self.cases
        
    def process_all(self):
        """Run UND model for all loaded cases"""
        self.results = []
        
        if not self.cases:
            self.load_data()
        
        logger.info("Starting batch processing...")
        
        for case in self.cases:
            case_name = case.get('name', 'Unknown')
            logger.info(f"--------------------------------------------------")
            logger.info(f"Processing Case: {case_name}")
            
            # 1. Prepare Parameters
            # Start with raw params if available
            params = case.get('params', {}).copy()
            
            # Override/Ensure key fields for UND model
            # Note: UND expects 'height', 'width', 'volume', 'material'
            params['height'] = case.get('height', 0)
            params['width'] = case.get('width', 0)
            params['volume'] = case.get('volume', 0)
            params['material'] = case.get('material', '土质为主')
            
            # Log inputs
            logger.info(f"Inputs: H={params['height']}m, V={params['volume']}m^3, B={params['width']}m, Mat={params['material']}")
            
            # 2. Validation
            if params['height'] <= 0 or params['volume'] <= 0:
                msg = "Skipping: Invalid height or volume (<=0)"
                logger.warning(msg)
                self.results.append({
                    'case_id': case.get('id'),
                    'case_name': case_name,
                    'status': 'skipped',
                    'reason': msg,
                    'input_params': {k: v for k, v in params.items() if isinstance(v, (int, float, str))}
                })
                continue
                
            # 3. Execution
            start_time = time.time()
            try:
                # Run UND model (Best Fit Model Selection)
                result = UND(params)
                
                duration = time.time() - start_time
                
                # 4. Result Formatting
                status = result.get('status', 'unknown')
                
                if status == 'success':
                    logger.info(f"Success! Model: {result.get('model')}, Peak Flow: {result.get('peak_flow'):.2f} m^3/s")
                else:
                    logger.error(f"Failed: {result.get('message')}")
                
                output = {
                    'case_id': case.get('id'),
                    'case_name': case_name,
                    'timestamp': datetime.now().isoformat(),
                    'input_params': {
                        'height': params['height'],
                        'width': params['width'],
                        'volume': params['volume'],
                        'material': params['material']
                    },
                    'status': status,
                    'calculation_time_sec': round(duration, 4),
                    'model_result': result
                }
                
                self.results.append(output)
                
            except Exception as e:
                logger.error(f"Exception during processing: {e}")
                self.results.append({
                    'case_id': case.get('id'),
                    'case_name': case_name,
                    'status': 'error',
                    'error': str(e)
                })
                
        logger.info(f"Batch processing complete. Processed {len(self.results)} cases.")
        return self.results
        
    def save_results(self, filename=None):
        """Save results to JSON file"""
        if filename is None:
            filename = f"batch_run_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            
        filepath = self.output_dir / filename
        
        try:
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump({
                    'meta': {
                        'run_time': datetime.now().isoformat(),
                        'total_cases': len(self.cases),
                        'processed_count': len(self.results)
                    },
                    'results': self.results
                }, f, ensure_ascii=False, indent=2)
            logger.info(f"Results saved to: {filepath}")
            return str(filepath)
        except Exception as e:
            logger.error(f"Failed to save results: {e}")
            return None

    def print_summary(self):
        """Print a tabular summary of results"""
        print("\n" + "="*80)
        print(f"{'CASE NAME':<20} | {'HEIGHT':<8} | {'VOLUME':<10} | {'STATUS':<8} | {'PEAK FLOW':<12} | {'BEST MODEL'}")
        print("-" * 80)
        
        for res in self.results:
            name = res.get('case_name', 'Unknown')[:18]
            inputs = res.get('input_params', {})
            h = inputs.get('height', 0)
            v = inputs.get('volume', 0)
            status = res.get('status', 'ERR')
            
            if status == 'success':
                model_res = res.get('model_result', {})
                q = model_res.get('peak_flow', 0)
                model = model_res.get('model', 'N/A')
                # Clean up model name "UND (Best: X)" -> "X"
                if "Best: " in model:
                    model = model.split("Best: ")[1].replace(")", "")
            else:
                q = 0
                model = "-"
                
            print(f"{name:<20} | {h:<8.1f} | {v:<10.2e} | {status:<8} | {q:<12.2f} | {model}")
            
        print("="*80 + "\n")

if __name__ == '__main__':
    processor = BatchProcessor()
    processor.load_data()
    processor.process_all()
    processor.save_results()
    processor.print_summary()
