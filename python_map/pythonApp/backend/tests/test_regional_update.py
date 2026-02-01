#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Test Regional Dashboard Update Logic (using urllib)
"""

import sys
import os
import json
import urllib.request
import urllib.error
import unittest

# Configuration
API_BASE = 'http://localhost:5080/api'

class TestRegionalUpdate(unittest.TestCase):
    def setUp(self):
        # Verify server is up
        try:
            with urllib.request.urlopen(f'{API_BASE}/cases') as response:
                if response.status != 200:
                    self.skipTest("Server not responding correctly")
        except urllib.error.URLError:
            self.skipTest("Server not running")

    def test_regional_selection_flow(self):
        """
        Test the flow: Select Region -> Get Params -> Calculate -> Update Dashboard
        """
        print("\nTesting Regional Selection Flow...")
        
        # 1. Fetch Cases
        print("1. Fetching available cases...")
        with urllib.request.urlopen(f'{API_BASE}/cases') as response:
            self.assertEqual(response.status, 200)
            data = json.loads(response.read().decode('utf-8'))
        
        cases = data.get('cases', [])
        
        if not cases:
            print("No cases found to test.")
            return
            
        print(f"Found {len(cases)} cases.")
        
        # 2. Select a case
        selected_case = cases[0]
        print(f"2. Selected case: {selected_case.get('name', 'Unknown')}")
        
        # 3. Prepare Parameters
        params = {}
        if selected_case.get('height') and selected_case.get('volume'):
            params = {
                'height': float(selected_case['height']),
                'width': float(selected_case.get('width', 50)),
                'volume': float(selected_case['volume']),
                'material': selected_case.get('material', '土含块石')
            }
        else:
            params = {
                'height': 100,
                'width': 200,
                'volume': 1000,
                'material': '土含块石'
            }
            
        print(f"3. Prepared parameters: {params}")
        
        # 4. Call Prediction API
        print("4. Calling prediction API...")
        payload = {
            'model': 'UND',
            'parameters': params
        }
        
        req = urllib.request.Request(
            f'{API_BASE}/models/calculate',
            data=json.dumps(payload).encode('utf-8'),
            headers={'Content-Type': 'application/json'}
        )
        
        with urllib.request.urlopen(req) as pred_response:
            self.assertEqual(pred_response.status, 200)
            pred_data = json.loads(pred_response.read().decode('utf-8'))
        
        # 5. Verify Response Data
        print("5. Verifying response data...")
        
        self.assertIn('result', pred_data)
        peak_flow = pred_data['result']
        print(f"   - Peak Flow: {peak_flow}")
        
        self.assertIn('curve_style', pred_data)
        print(f"   - Curve Style: {pred_data['curve_style']}")
        
        has_chart_data = False
        if 'chart_data' in pred_data:
            has_chart_data = True
            print("   - Found 'chart_data'")
        elif 'curve_data' in pred_data:
            has_chart_data = True
            print("   - Found 'curve_data'")
        elif 'time' in pred_data and 'flow' in pred_data:
            has_chart_data = True
            print("   - Found 'time' and 'flow' arrays")
            
        self.assertTrue(has_chart_data, "Response missing chart data for dashboard update")
        
        print("Test Passed: Regional selection triggers valid dashboard update data.")

if __name__ == '__main__':
    unittest.main()
