# Dam Breach Data Processing Documentation

## 1. Overview
This system processes historical dam breach case data to simulate and predict peak flow discharges using a multi-model approach (UND Model). It integrates data from Excel files, standardizes input parameters, executes multiple empirical models (BREACH, DAMBRK, MPM, etc.), and selects the best-fitting result based on a comparison with a MATLAB-based reference calculation.

## 2. Data Pipeline

### 2.1 Data Collection
- **Source**: Excel files in `python_map/myFloodRoutingSys/dam/input/`.
- **Extraction**: `python_map/pythonApp/backend/utils/data_utils.py` handles the extraction.
- **Key Parameters**:
  - `height` (m): Dam height.
  - `volume` (m³): Reservoir volume.
  - `width` (m): Dam crest/bottom width.
  - `material`: Dam material type (inferred from d50 particle size if available).

### 2.2 Data Standardization
Parameters are normalized into a dictionary structure before being passed to the models:
```python
{
    'height': float,
    'width': float,
    'volume': float,
    'material': str,
    # Model-specific mappings
    'Hs': height,
    'V0': volume,
    'L0': width,
    # ...
}
```

## 3. Batch Processing Logic
The `BatchProcessor` class (`python_map/pythonApp/backend/utils/batch_utils.py`) manages the workflow:
1. **Load**: Aggregates all valid cases from the data source.
2. **Validate**: Checks for positive height and volume; skips invalid cases.
3. **Execute**: Runs the `UND` model for each valid case.
4. **Save**: Exports results to JSON and generates a Markdown report.

## 4. Algorithm Details: UND Model
The **UND (Union of Models)** approach works as follows:
1. **Reference Calculation**: Runs a MATLAB script (simulated via Python if MATLAB is unavailable) to get a baseline Peak Flow ($Q_{ref}$).
2. **Candidate Models**: Executes 8 different Python-implemented models:
   - BREACH
   - DAMBRK
   - MPM
   - SMART
   - VANRIJN
   - WANG
   - YANG
   - CHEN
3. **Selection**: Calculates the Absolute Percentage Error (APE) for each model against $Q_{ref}$:
   $$ APE = \frac{|Q_{model} - Q_{ref}|}{Q_{ref}} \times 100\% $$
4. **Result**: The model with the lowest APE is selected as the "Best Model".

## 5. Output Format

### 5.1 JSON Output
Located in `python_map/pythonApp/backend/data/batch_results/`.
```json
{
  "meta": { ... },
  "results": [
    {
      "case_name": "Case Name",
      "status": "success",
      "model_result": {
        "peak_flow": 1234.56,
        "model": "UND (Best: BREACH)",
        "comparison": { ... }
      }
    }
  ]
}
```

### 5.2 Markdown Report
A readable report (`batch_report_YYYYMMDD_HHMMSS.md`) is generated alongside the JSON, containing:
- Summary Table
- Detailed breakdown per case
- Intermediate comparison metrics

## 6. How to Run

### 6.1 Batch Processing
To process all cases and generate reports:
```bash
python3 run_batch.py
```

### 6.2 Testing
To verify the integrity of the data processing pipeline:
```bash
python3 python_map/pythonApp/backend/tests/test_batch_processing.py
```
