from pathlib import Path
import pandas as pd
ROOT = Path(__file__).resolve().parents[2]  # project root (was a fragile relative path)
DATA_DIR=ROOT / "data" / "raw"
for file in sorted(DATA_DIR.glob("*.csv")):
    print("\n"+"="*70)
    print(f"File:{file.name}")
    df=pd.read_csv(file,nrows=5)
    print("\nCOLUMNS:")
    print(df.columns.tolist())
    print("\nSAMPLE DATA:")
    print(df.to_string(index=False))
    print("\n DATATYPES:")
    print(df.dtypes)