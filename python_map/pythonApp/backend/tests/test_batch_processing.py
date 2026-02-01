#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Test script for Batch Processing Logic
"""

import os
import sys
import unittest
import json
from pathlib import Path

# Add project root to path
current_dir = os.path.dirname(os.path.abspath(__file__))
backend_dir = os.path.dirname(current_dir)
python_app_dir = os.path.dirname(backend_dir)
python_map_dir = os.path.dirname(python_app_dir)

if python_map_dir not in sys.path:
    sys.path.append(python_map_dir)
if python_app_dir not in sys.path:
    sys.path.append(python_app_dir)

from pythonApp.backend.utils.batch_utils import BatchProcessor
from pythonApp.backend.utils.data_utils import get_case_data

class TestBatchProcessing(unittest.TestCase):
    
    def setUp(self):
        """Setup before each test"""
        self.processor = BatchProcessor()
        
    def test_data_loading(self):
        """Test if case data can be loaded correctly"""
        cases = self.processor.load_data()
        self.assertIsInstance(cases, list)
        self.assertGreater(len(cases), 0)
        
        # Check first case structure
        first_case = cases[0]
        self.assertIn('name', first_case)
        self.assertIn('params', first_case)
        self.assertIn('height', first_case)
        self.assertIn('volume', first_case)
        
    def test_parameter_extraction(self):
        """Test if parameters are correctly extracted from data_utils"""
        cases = get_case_data()
        for case in cases:
            # Check critical parameters
            self.assertIsNotNone(case.get('height'))
            self.assertIsNotNone(case.get('volume'))
            self.assertIsNotNone(case.get('width'))
            # Material should have a default if missing, or be inferred
            self.assertIn('material', case)
            
    def test_process_execution(self):
        """Test the processing of a single case to save time"""
        # Load data
        self.processor.load_data()
        
        # Limit to 1 case for testing
        original_cases = self.processor.cases
        self.processor.cases = original_cases[:1]
        
        # Process
        results = self.processor.process_all()
        
        self.assertEqual(len(results), 1)
        res = results[0]
        self.assertEqual(res['status'], 'success')
        self.assertIn('model_result', res)
        self.assertIn('peak_flow', res['model_result'])
        self.assertGreater(res['model_result']['peak_flow'], 0)
        
    def test_results_saving(self):
        """Test if results are saved to JSON"""
        # Load data
        self.processor.load_data()
        # Mock results
        self.processor.results = [{
            'case_id': 'test_id',
            'case_name': 'Test Case',
            'status': 'success',
            'input_params': {'height': 100, 'volume': 1000},
            'model_result': {'peak_flow': 500, 'model': 'TestModel'}
        }]
        
        outfile = self.processor.save_results()
        self.assertTrue(os.path.exists(outfile))
        
        # Clean up
        if os.path.exists(outfile):
            os.remove(outfile)
            
if __name__ == "__main__":
    unittest.main()
