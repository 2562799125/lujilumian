# Dam Breach Data Batch Processing Documentation

## Overview
This module handles the batch processing of historical dam breach cases using the UND (Universal Dam) model system. It automatically collects case data from Excel files, validates parameters, executes the model prediction pipeline, and generates detailed reports.

## Key Components

### 1. Data Collection (`backend/utils/data_utils.py`)
- **Source**: Scans `python_map/myFloodRoutingSys/dam/input/` for `params*.xlsx` files.
- **Logic**: 
  - Prioritizes real Excel data over sample data.
  - Automatically extracts key parameters:
    - Height (`坝体顶部高程`, `高度`)
    - Volume (`库容`, `初始库容`)
    - Width (`坝体顶部宽度`, `河道宽度`)
    - Material (`d50` -> Inferred material type)
  - Filters out backup files (e.g., "副本").

### 2. Batch Processor (`backend/utils/batch_utils.py`)
- **Class**: `BatchProcessor`
- **Functions**:
  - `load_data()`: Loads and validates all cases.
  - `process_all()`: Runs the UND model for each case.
    - Handles missing parameters with intelligent defaults.
    - Captures calculation time and status.
    - Logs errors without stopping the batch.
  - `save_results()`: Exports results to JSON in `backend/data/batch_results/`.

### 3. Model Execution (`backend/models/UND.py`)
- **Logic**:
  - Runs MATLAB simulation (or fallback Python simulation) to get reference flow.
  - Runs 8 empirical models (BREACH, DAMBRK, etc.).
  - Selects the "Best Fit" model based on Absolute Percentage Error (APE).
- **Output**: Peak flow, best model name, and comparison details.

## Usage

### Running the Batch Process
Execute the runner script from the project root:
```bash
python3 run_batch.py
```

### Output
- **Console**: Displays a tabular summary of processed cases, status, and results.
- **JSON File**: Saved to `python_map/pythonApp/backend/data/batch_results/`.
  - Contains full details: inputs, model selection, intermediate comparisons, execution time.

### Running Tests
Verify the system integrity with the included test suite:
```bash
python3 python_map/pythonApp/backend/tests/test_batch_processing.py
```

## Data Structure
### Input (Excel)
Expected columns (flexible matching):
- `坝体顶部高程` (Height)
- `库容` (Volume)
- `坝体顶部宽度` (Width)
- `d50` (Particle size -> Material)

### Output (JSON)
```json
{
  "case_name": "唐家山",
  "input_params": { ... },
  "status": "success",
  "model_result": {
    "peak_flow": 66063.01,
    "model": "UND (Best: DAMBRK)",
    "details": [ ... ] // Comparison of all models
  }
}
```
