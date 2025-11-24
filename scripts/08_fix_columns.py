import pandas as pd

print("Fixing column names...")

# Read CSV
df = pd.read_csv('data/processed/cleaned_trade_data.csv')
print(f"Original: {len(df.columns)} columns")
print("Columns:", list(df.columns))

# Check for duplicates
duplicates = df.columns[df.columns.duplicated()].tolist()
if duplicates:
    print(f"\nFound duplicate columns: {duplicates}")

# Remove duplicate columns (keep first occurrence)
df = df.loc[:, ~df.columns.duplicated()]
print(f"\nAfter removing duplicates: {len(df.columns)} columns")

# Rename columns to match database
column_mapping = {
    'unit_of_measure': 'unit_of_measure',
    'model_name': 'model_name_orig',  # Original from raw data
    'model_number': 'model_number_orig',
    'capacity': 'capacity_orig'
}

# The cleaned/extracted columns should be the main ones
# Remove .1 suffixes if they exist
df.columns = df.columns.str.replace('.1', '_extracted', regex=False)

print("\nFinal columns:", list(df.columns))

# Save fixed CSV
df.to_csv('data/processed/cleaned_trade_data_fixed.csv', index=False)
print(f"\n✓ Saved fixed CSV with {len(df)} rows")
print("   File: data/processed/cleaned_trade_data_fixed.csv")