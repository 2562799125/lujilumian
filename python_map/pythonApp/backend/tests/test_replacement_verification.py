#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Verification Test for Model Prediction Module Replacement
"""

import sys
import os
import json
import sqlite3
# import pytest
from pathlib import Path

# Add pythonApp root to path
BACKEND_DIR = Path(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PROJECT_ROOT = BACKEND_DIR.parent
sys.path.append(str(PROJECT_ROOT))
sys.path.append(str(BACKEND_DIR))

from backend.app import create_app
from backend.utils.db_utils import DB_PATH

# @pytest.fixture
# def client():
#     app = create_app()
#     app.config['TESTING'] = True
#     with app.test_client() as client:
#         yield client

def test_model_prediction_flow(client):
    """
    Test the complete flow:
    1. Frontend request simulation (POST /api/models/calculate)
    2. Backend processing (Model execution)
    3. Database persistence (Check sqlite)
    4. Response format (Standardized JSON)
    """
    print("\nStarting Model Prediction Replacement Verification...")
    
    # 1. Define test parameters (Simulating frontend input)
    test_params = {
        'model': 'SMART',
        'parameters': {
            'height': 60.0,
            'width': 200.0,
            'volume': 100000.0,
            'material': '土质为主',
            'case_id': 999  # Test ID
        }
    }
    
    # 2. Make API request
    response = client.post('/api/models/calculate', 
                          data=json.dumps(test_params),
                          content_type='application/json')
    
    # 3. Verify Response Status
    if response.status_code != 200:
        print(f"Request failed with {response.status_code}")
        print(response.get_data(as_text=True))
        raise AssertionError(f"Request failed with {response.status_code}")
    
    data = response.get_json()
    print(f"Response received: {json.dumps(data, indent=2, ensure_ascii=False)}")
    
    # 4. Verify Response Structure (Standardized Output)
    required_fields = ['status', 'model', 'peak_flow', 'curve_style', 'chart_data']
    for field in required_fields:
        if field not in data:
            raise AssertionError(f"Missing required field: {field}")
        
    if data['model'] != 'SMART':
         raise AssertionError("Model name mismatch")
    if data['status'] != 'success':
         raise AssertionError("Status is not success")
    
    # 5. Verify Database Persistence
    print(f"Checking database at {DB_PATH}...")
    conn = sqlite3.connect(str(DB_PATH))
    cursor = conn.cursor()
    
    cursor.execute("SELECT * FROM predictions WHERE case_id = 999 ORDER BY id DESC LIMIT 1")
    row = cursor.fetchone()
    
    if row is None:
        raise AssertionError("Prediction was not saved to database")
    
    # Columns: id, case_id, model_name, timestamp, status, peak_flow, ...
    # We can inspect the row content if needed, but existence is the main check here.
    print("Database verification successful: Record found.")
    
    conn.close()
    print("SMART Verification Test Passed!")

    # 6. Test UND Model (Matlab Integration)
    print("\nTesting UND Model (Matlab Integration)...")
    und_params = {
        'model': 'UND',
        'parameters': {
            'height': 60.0,
            'width': 200.0,
            'volume': 100000.0,
            'material': '土质为主',
            'case_id': 1000
        }
    }
    
    response = client.post('/api/models/calculate', 
                          data=json.dumps(und_params),
                          content_type='application/json')
    
    if response.status_code != 200:
        print(f"UND Request failed with {response.status_code}")
        print(response.get_data(as_text=True))
    else:
        data = response.get_json()
        print(f"UND Response received: {json.dumps(data, indent=2, ensure_ascii=False)}")
        if data['status'] == 'success':
            if 'UND' not in data['model']:
                print("Warning: Model name does not contain UND")
            print("UND Test Passed!")
        else:
            print(f"UND Test Failed with status: {data.get('status')} - {data.get('message')}")

if __name__ == "__main__":
    # Manually run if executed as script
    try:
        # Setup temporary client for script execution
        app = create_app()
        app.config['TESTING'] = True
        with app.test_client() as c:
            test_model_prediction_flow(c)
    except Exception as e:
        print(f"Test Failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
