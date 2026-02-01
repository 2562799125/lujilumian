
import os
import unittest
from pathlib import Path

class TestMatlabFixes(unittest.TestCase):
    def setUp(self):
        # Base path for the project
        self.base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))
        self.matlab_dir = os.path.join(self.base_dir, '修改后副本')
        
    def test_main2_2025_d_fixes(self):
        """Verify fixes in Main2_2025_D.m (Peak Flow)"""
        file_path = os.path.join(self.matlab_dir, '同质峰值流量', 'Main2_2025_D.m')
        
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
            
        # 1. Check that hardcoded multiplier 1.2 is removed from classify_D input
        self.assertNotIn("classify_D(input1*1.2", content, "Hardcoded multiplier 1.2 still exists in classify_D call")
        
        # 2. Check that the final result multiplier 1.2 is removed
        self.assertNotIn("1.2*mapminmax", content, "Hardcoded multiplier 1.2 still exists in final result")
        
        # 3. Check for cluster existence check
        self.assertIn("if ~exist('cluster', 'var')", content, "Cluster existence check is missing")
        
        # 4. Check for optimized reshape
        self.assertIn("reshape(matrix, [], 1)", content, "Matrix reshape optimization missing")

    def test_main2_2025_time_fixes(self):
        """Verify fixes in Main2_2025_TIME.m (Breach Time)"""
        file_path = os.path.join(self.matlab_dir, '同质溃决历时', 'Main2_2025_TIME.m')
        
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
            
        # 1. Check that hardcoded multiplier 0.8 is commented out or removed
        # We commented it out, so we search for the commented version or absence of active version
        # It's better to ensure "input1 = input1 * 0.8;" (without comment) is NOT present at start of line
        self.assertNotIn("\ninput1 = input1 * 0.8;", content, "Hardcoded multiplier 0.8 still exists")
        
        # 2. Check for cluster existence check
        self.assertIn("if ~exist('cluster', 'var')", content, "Cluster existence check is missing")
        
        # 3. Check for optimized reshape
        self.assertIn("reshape(matrix, [], 1)", content, "Matrix reshape optimization missing")

if __name__ == '__main__':
    unittest.main()
