
import pandas as pd
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = BASE_DIR / "data" / "raw"

files = {
    "Electricity": "electricity_cleaned.csv",
    "Building Metadata": "metadata.csv",
    "Weather": "weather.csv"
}

for name, filename in files.items():
    print("\n" + "=" * 50)
    print(name.upper())
    print("=" * 50)

    path = DATA_DIR / filename

    df = pd.read_csv(path, nrows=10)

    print("\nColumns:")
    print(df.columns.tolist())

    print("\nFirst 5 rows:")
    print(df.head())

    print("\nData types:")
    print(df.dtypes)
