
import sys
import os
sys.path.append('/Users/elysiafucaros/Library/Mobile Documents/com~apple~CloudDocs/Desktop/程序设计与应用/溃坝原先/python_map/pythonApp')
from backend.utils.matlab_utils import run_matlab_script

print("Testing simulation mode...")
params = {'height': 50, 'width': 200, 'volume': 1000000, 'material': '土质为主'}
result_q = run_matlab_script('Main_program_Q', params)
print(f"Q Result: {result_q}")

result_t = run_matlab_script('Main_program_T', params)
print(f"T Result: {result_t}")
