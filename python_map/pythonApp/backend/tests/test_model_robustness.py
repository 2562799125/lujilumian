import unittest
import json
import urllib.request
import urllib.error
import time

API_BASE = 'http://localhost:5080/api'

class TestModelRobustness(unittest.TestCase):
    def run_prediction(self, model_name, params):
        url = f"{API_BASE}/models/calculate"
        payload = {
            'model': model_name,
            'parameters': params
        }
        
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode('utf-8'),
            headers={'Content-Type': 'application/json'}
        )
        
        start_time = time.time()
        try:
            with urllib.request.urlopen(req, timeout=10) as response:
                result = json.loads(response.read().decode('utf-8'))
                duration = time.time() - start_time
                return result, duration, None
        except urllib.error.HTTPError as e:
            return None, time.time() - start_time, f"HTTP {e.code}: {e.read().decode('utf-8')}"
        except Exception as e:
            return None, time.time() - start_time, str(e)

    def test_01_normal_case(self):
        print("\nTest 01: Normal Case (YANG)")
        params = {'height': 60, 'width': 200, 'volume': 100000, 'material': '土质为主'}
        result, duration, error = self.run_prediction('YANG', params)
        print(f"Duration: {duration:.4f}s")
        if error:
            print(f"Error: {error}")
        else:
            print(f"Status: {result.get('status')}")
        self.assertIsNone(error)
        self.assertEqual(result.get('status'), 'success')

    def test_02_negative_values(self):
        print("\nTest 02: Negative Values (Should handle gracefully)")
        params = {'height': -10, 'width': -50, 'volume': -1000}
        result, duration, error = self.run_prediction('YANG', params)
        print(f"Duration: {duration:.4f}s")
        # Models usually clamp negatives to zero or defaults, or return error.
        # Ideally it shouldn't crash.
        if error:
            print(f"Caught expected error or crash: {error}")
        else:
            print(f"Result: {result.get('status')}, Peak Flow: {result.get('peak_flow')}")

    def test_03_zero_volume(self):
        print("\nTest 03: Zero Volume")
        params = {'height': 60, 'width': 200, 'volume': 0}
        result, duration, error = self.run_prediction('YANG', params)
        print(f"Duration: {duration:.4f}s")
        if error:
            print(f"Error: {error}")
        else:
            print(f"Result: {result.get('status')}, Peak Flow: {result.get('peak_flow')}")

    def test_04_huge_duration(self):
        print("\nTest 04: Huge Duration (Performance Check)")
        # If duration is huge, 'n' loop in YANG will be huge
        params = {'height': 60, 'width': 200, 'volume': 100000, 'duration': 1000000, 'dt': 0.1} 
        # n = 10,000,000 iterations! This should trigger timeout or take very long.
        
        print("Sending request with 10M iterations...")
        result, duration, error = self.run_prediction('YANG', params)
        print(f"Duration: {duration:.4f}s")
        
        if error:
            print(f"Error (Timeout Expected?): {error}")
        else:
            print("Completed? That's suspicious or fast.")

    def test_05_missing_params(self):
        print("\nTest 05: Missing Parameters")
        params = {}
        result, duration, error = self.run_prediction('YANG', params)
        print(f"Duration: {duration:.4f}s")
        if error:
             print(f"Error: {error}")
        else:
             print(f"Status: {result.get('status')}")

if __name__ == '__main__':
    unittest.main()
