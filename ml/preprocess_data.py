
import pandas as pd
from pathlib import Path

# --------------------------------
# 1. Project paths
# --------------------------------

BASE_DIR = Path(__file__).resolve().parents[1]

ELECTRICITY_FILE = BASE_DIR / "data" / "raw" / "electricity_cleaned.csv"
METADATA_FILE = BASE_DIR / "data" / "raw" / "metadata.csv"

OUTPUT_DIR = BASE_DIR / "data" / "processed"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

OUTPUT_FILE = OUTPUT_DIR / "electricity_sample.csv"

print("Starting preprocessing...", flush=True)

# --------------------------------
# 2. Load building metadata
# --------------------------------

print("\nLoading building metadata...", flush=True)

metadata = pd.read_csv(METADATA_FILE)

# --------------------------------
# 3. Find matching buildings
# --------------------------------

print("Checking electricity columns...", flush=True)

electricity_columns = pd.read_csv(
    ELECTRICITY_FILE,
    nrows=0
).columns.tolist()

available_buildings = [
    building
    for building in metadata["building_id"].dropna()
    if building in electricity_columns
]

building_ids = available_buildings[:10]

print("Selected buildings:", building_ids, flush=True)
print("Number of matching buildings:", len(building_ids), flush=True)

if not building_ids:
    raise ValueError("No matching building IDs found!")

# --------------------------------
# 4. Read electricity data in chunks
# --------------------------------

print("\nLoading electricity data in chunks...", flush=True)

chunk_size = 1000
processed_chunks = []

for chunk_number, chunk in enumerate(
    pd.read_csv(
        ELECTRICITY_FILE,
        usecols=["timestamp"] + building_ids,
        chunksize=chunk_size
    ),
    start=1
):
    print(f"Processing chunk {chunk_number}...", flush=True)

    chunk["timestamp"] = pd.to_datetime(chunk["timestamp"])

    # Convert wide format into long format
    chunk_long = chunk.melt(
        id_vars=["timestamp"],
        var_name="building_id",
        value_name="electricity"
    )

    # Remove missing readings
    chunk_long = chunk_long.dropna(subset=["electricity"])

    # Add time features
    chunk_long["hour"] = chunk_long["timestamp"].dt.hour
    chunk_long["day"] = chunk_long["timestamp"].dt.day
    chunk_long["month"] = chunk_long["timestamp"].dt.month
    chunk_long["day_of_week"] = chunk_long["timestamp"].dt.dayofweek

    processed_chunks.append(chunk_long)

# --------------------------------
# 5. Combine processed chunks
# --------------------------------

print("\nCombining processed data...", flush=True)

if not processed_chunks:
    raise ValueError("No electricity data was processed!")

electricity_long = pd.concat(
    processed_chunks,
    ignore_index=True
)

# --------------------------------
# 6. Save processed dataset
# --------------------------------

print("\nSaving processed data...", flush=True)

electricity_long.to_csv(OUTPUT_FILE, index=False)

print("\nPreprocessing completed!", flush=True)
print("Processed data shape:", electricity_long.shape, flush=True)
print("Saved file:", OUTPUT_FILE, flush=True)

print("\nFirst five rows:")
print(electricity_long.head())
