#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
import sys
import json
import logging
from datetime import datetime

# Add project root to path
root_dir = os.path.dirname(os.path.abspath(__file__))
python_map_dir = os.path.join(root_dir, 'python_map')
python_app_dir = os.path.join(python_map_dir, 'pythonApp')

if python_map_dir not in sys.path:
    sys.path.append(python_map_dir)
if python_app_dir not in sys.path:
    sys.path.append(python_app_dir)

from pythonApp.backend.utils.batch_utils import BatchProcessor

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def main():
    logger.info("Starting Batch Processing for Dam Breach Cases")
    
    processor = BatchProcessor()
    
    # 1. Load Data
    logger.info("Loading data...")
    processor.load_data()
    logger.info(f"Loaded {len(processor.cases)} cases.")
    
    # 2. Process
    logger.info("Processing...")
    results = processor.process_all()
    
    # 3. Save JSON
    outfile = processor.save_results()
    logger.info(f"Results saved to {outfile}")
    
    # 4. Generate Markdown Report
    output_dir = os.path.dirname(outfile)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    report_file = os.path.join(output_dir, f'batch_report_{timestamp}.md')
    
    with open(report_file, 'w', encoding='utf-8') as f:
        f.write("# Dam Breach Model Batch Processing Report\n\n")
        f.write(f"**Run Time:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write(f"**Total Cases:** {len(results)}\n\n")
        
        f.write("## 1. Summary Table\n\n")
        f.write("| Case Name | Height (m) | Volume (m³) | Status | Peak Flow (m³/s) | Best Model |\n")
        f.write("|-----------|------------|-------------|--------|------------------|------------|\n")
        
        for res in results:
            case_name = res.get('case_name', 'Unknown')
            inputs = res.get('input_params', {})
            h = inputs.get('height', 0)
            v = inputs.get('volume', 0)
            if isinstance(v, (int, float)):
                v_str = f"{v:.2e}"
            else:
                v_str = str(v)
                
            status = res.get('status', 'error')
            model_res = res.get('model_result', {})
            
            if status == 'success':
                peak_flow = model_res.get('peak_flow', 0)
                peak_str = f"{peak_flow:,.2f}"
                model_full = model_res.get('model', 'Unknown')
                best_model = model_full.replace("UND (Best: ", "").replace(")", "").strip()
            else:
                peak_str = "N/A"
                best_model = "N/A"
                
            f.write(f"| {case_name} | {h} | {v_str} | {status} | {peak_str} | {best_model} |\n")
            
        f.write("\n## 2. Detailed Results\n\n")
        
        for res in results:
            case_name = res.get('case_name', 'Unknown')
            f.write(f"### Case: {case_name}\n\n")
            
            # Input Parameters
            f.write("#### A. Input Parameters (Raw Data)\n")
            f.write("```json\n")
            f.write(json.dumps(res.get('input_params', {}), indent=2, ensure_ascii=False))
            f.write("\n```\n\n")
            
            status = res.get('status')
            if status == 'success':
                mr = res.get('model_result', {})
                comp = mr.get('comparison', {})
                
                # Intermediate Calculations
                f.write("#### B. Intermediate Calculations (Model Comparison)\n")
                f.write(f"- **MATLAB Reference Q:** {comp.get('matlab_q', 'N/A')}\n")
                f.write(f"- **Selected Best Model:** {comp.get('best_model', 'N/A')} (APE: {comp.get('ape', 'N/A'):.2f}%)\n\n")
                
                if 'all_results' in comp:
                    f.write("| Candidate Model | Peak Flow (m³/s) | APE (%) |\n")
                    f.write("|-----------------|------------------|---------|\n")
                    for sub_res in comp['all_results']:
                        f.write(f"| {sub_res.get('model')} | {sub_res.get('peak_flow', 0):.2f} | {sub_res.get('ape', 0):.2f} |\n")
                    f.write("\n")
                
                # Final Result
                f.write("#### C. Final Result\n")
                f.write(f"- **Peak Flow:** {mr.get('peak_flow', 0):,.2f} m³/s\n")
                f.write(f"- **Curve Style:** {mr.get('curve_style', 'N/A')}\n")
                
            else:
                f.write("#### Error\n")
                f.write(f"Reason: {res.get('reason', 'Unknown error')}\n")
                
            f.write("\n---\n\n")
            
    logger.info(f"Report saved to {report_file}")
    
    # 5. Display Summary to Console
    print("\n" + "="*90)
    print("BATCH PROCESSING SUMMARY")
    print("="*90)
    
    headers = ["CASE NAME", "HEIGHT (m)", "VOLUME (m³)", "STATUS", "PEAK FLOW (m³/s)", "BEST MODEL"]
    row_fmt = "{:<15} | {:<10} | {:<12} | {:<10} | {:<18} | {:<10}"
    
    print(row_fmt.format(*headers))
    print("-" * 90)
    
    for res in results:
        case_name = res.get('case_name', 'Unknown')
        status = res.get('status', 'error')
        
        inputs = res.get('input_params', {})
        h = inputs.get('height', 0)
        v = inputs.get('volume', 0)
        
        model_res = res.get('model_result', {})
        if status == 'success':
            peak = model_res.get('peak_flow', 0)
            model_full = model_res.get('model', 'N/A')
            if "Best:" in model_full:
                best_model = model_full.split("Best:")[1].replace(")", "").strip()
            else:
                best_model = model_full
        else:
            peak = "N/A"
            best_model = "N/A"
            
        print(row_fmt.format(
            str(case_name)[:15], 
            f"{h:.1f}", 
            f"{v:.2e}", 
            status, 
            f"{peak:,.2f}" if isinstance(peak, (int, float)) else str(peak),
            str(best_model)[:10]
        ))
    
    print("="*90 + "\n")
    print(f"Full report available at: {report_file}")

if __name__ == "__main__":
    main()
