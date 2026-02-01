import pandas as pd
from pathlib import Path
import os
import sys

# Adjust path based on cwd
if len(sys.argv) > 1:
    path = Path(sys.argv[1])
else:
    path = Path('python_map/myFloodRoutingSys/dam/input/params 唐家山.xlsx')

if not path.exists():
    print(f"File not found: {path}")
    # Try finding it
    base = Path('python_map/myFloodRoutingSys/dam/input')
    if base.exists():
        for p in base.glob('params*.xlsx'):
            path = p
            break

print(f"Inspecting: {path}")

try:
    # Read without header to see raw layout
    df = pd.read_excel(path, header=None)
    print("\n--- Raw Data (First 10 rows) ---")
    print(df.head(10))
    
    # Try to infer key-value pairs
    print("\n--- Inferred Key-Values ---")
    for i, row in df.iterrows():
        print(f"{row[0]}: {row[1]}")

except Exception as e:
    print(f"Error: {e}")
