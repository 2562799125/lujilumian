import sys
import os
import unittest
import json
from pathlib import Path

# Add project root to path
CURRENT_DIR = Path(os.path.dirname(os.path.abspath(__file__)))
APP_DIR = CURRENT_DIR.parent.parent

if str(APP_DIR) not in sys.path:
    sys.path.append(str(APP_DIR))

from backend.app import create_app

class TestIntegration(unittest.TestCase):
    def setUp(self):
        self.app = create_app()
        self.app.config['TESTING'] = True
        self.client = self.app.test_client()

    def test_breach_model(self):
        """Test BREACH model endpoint"""
        response = self.client.post('/api/models/breach', json={
            'parameters': {
                'height': 60.0,
                'width': 200.0,
                'volume': 100000.0,
                'material': '土质为主',
                'Hs': 56.5,
                'Hw0': 54.0
            }
        })
        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        self.assertEqual(data['model'], 'BREACH')
        # Check if results are merged into response or in result key
        self.assertTrue('time' in data or ('result' in data and 'time' in data['result']))
        self.assertTrue('flow' in data or ('result' in data and 'flow' in data['result']))

    def test_chen_model(self):
        """Test CHEN model endpoint"""
        response = self.client.post('/api/models/chen', json={
            'parameters': {
                'height': 60.0,
                'width': 200.0,
                'volume': 100000.0,
                'material': '土质为主'
            }
        })
        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        self.assertEqual(data['model'], 'CHEN')
        self.assertTrue('time' in data or 'result' in data)

    def test_dambrk_model(self):
        """Test DAMBRK model endpoint"""
        response = self.client.post('/api/models/dambrk', json={
            'parameters': {
                'height': 60.0,
                'width': 200.0,
                'volume': 100000.0,
                'material': '土质为主'
            }
        })
        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        self.assertEqual(data['model'], 'DAMBRK')

    def test_mpm_model(self):
        """Test MPM model endpoint"""
        response = self.client.post('/api/models/mpm', json={
            'parameters': {
                'height': 60.0,
                'width': 200.0,
                'volume': 100000.0,
                'material': '土质为主'
            }
        })
        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        self.assertEqual(data['model'], 'MPM')

    def test_vanrijn_model(self):
        """Test VANRIJN model endpoint"""
        response = self.client.post('/api/models/vanrijn', json={
            'parameters': {
                'height': 60.0,
                'width': 200.0,
                'volume': 100000.0,
                'material': '土质为主'
            }
        })
        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        self.assertEqual(data['model'], 'VANRIJN')

    def test_general_endpoint(self):
        """Test general calculate endpoint"""
        response = self.client.post('/api/models/calculate', json={
            'model': 'BREACH',
            'parameters': {
                'height': 60.0,
                'width': 200.0,
                'volume': 100000.0,
                'material': '土质为主'
            }
        })
        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        self.assertEqual(data['model'], 'BREACH')

    def test_invalid_model_type(self):
        """Test invalid model type"""
        response = self.client.post('/api/models/calculate', json={
            'model': 'INVALID_MODEL',
            'parameters': {}
        })
        self.assertEqual(response.status_code, 400)
        data = response.get_json()
        self.assertIn('error', data)
        self.assertEqual(data['error'], '未知模型类型')

    def test_missing_parameters(self):
        """Test missing parameters (should use defaults)"""
        response = self.client.post('/api/models/breach', json={
            'parameters': {}  # Empty parameters
        })
        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        self.assertEqual(data['model'], 'BREACH')
        # Should still run with defaults (0 values might cause physical model errors or just return 0s)
        # We just check it doesn't crash (500)
    
    def test_monitor_stats(self):
        """Test monitor stats endpoint"""
        # First make a request to generate some stats
        self.client.post('/api/models/breach', json={
            'parameters': {'height': 10.0, 'width': 10.0, 'volume': 1000.0}
        })
        
        response = self.client.get('/api/monitor/stats')
        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        self.assertIn('BREACH', data)
        self.assertIn('success_rate', data['BREACH'])
        self.assertIn('avg_time', data['BREACH'])

if __name__ == '__main__':
    unittest.main()
