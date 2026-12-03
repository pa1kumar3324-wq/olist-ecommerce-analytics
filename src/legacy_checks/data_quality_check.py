import pandas as pd
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]  # project root (was a fragile relative path)
DATA_DIR= ROOT / "data" / "raw"
for file in sorted(DATA_DIR.glob("*.csv")):
    print("\n"+"="*70)
    print(f"DATASET:{file.name}")
    df=pd.read_csv(file)
    print(f"ROWS:{len(df)}")
    print(f"COLUMNS:{len(df.columns)}")
    print(f"\nMISSING VALUES:{df.isnull().sum()}")
    print(f"DUPLICATES:{df.duplicated().sum()}")
    print(f"UNIQUE VALUES:{df.nunique()}")