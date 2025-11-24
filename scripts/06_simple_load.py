import pandas as pd
from sqlalchemy import create_engine, text
from urllib.parse import quote_plus
import sys

print("="*70)
print("SIMPLE DATA LOADER")
print("="*70)

# Read CSV
print("\n1. Reading CSV file...")
try:
    df = pd.read_csv('data/processed/cleaned_trade_data.csv')
    print(f"   ✓ Loaded {len(df)} rows from CSV")
except Exception as e:
    print(f"   ✗ Error reading CSV: {e}")
    sys.exit(1)

# Show columns
print(f"\n2. CSV has {len(df.columns)} columns")
print("   First 5 columns:", list(df.columns[:5]))

# Get password
print("\n3. Connecting to database...")
password = input("   Enter PostgreSQL password: ")
encoded_password = quote_plus(password)

# Connect
try:
    engine = create_engine(
        f'postgresql://postgres:{encoded_password}@localhost:5432/trade_analysis'
    )
    with engine.connect() as conn:
        conn.execute(text("SELECT 1"))
    print("   ✓ Connected!")
except Exception as e:
    print(f"   ✗ Connection failed: {e}")
    sys.exit(1)

# Clear existing data
print("\n4. Clearing existing data...")
try:
    with engine.connect() as conn:
        conn.execute(text("TRUNCATE TABLE trade_data"))
        conn.commit()
    print("   ✓ Table cleared")
except Exception as e:
    print(f"   ✗ Error clearing table: {e}")

# Load data in small chunks
print("\n5. Loading data in chunks...")
chunk_size = 50
total_rows = len(df)
chunks = (total_rows // chunk_size) + 1

try:
    for i, chunk_start in enumerate(range(0, total_rows, chunk_size)):
        chunk_end = min(chunk_start + chunk_size, total_rows)
        chunk_df = df.iloc[chunk_start:chunk_end]
        
        chunk_df.to_sql(
            'trade_data',
            engine,
            if_exists='append',
            index=False,
            method='multi'
        )
        
        progress = ((i + 1) / chunks) * 100
        print(f"   Progress: {progress:.1f}% ({chunk_end}/{total_rows} rows)", end='\r')
    
    print(f"\n   ✓ Loaded all {total_rows} rows!")
    
except Exception as e:
    print(f"\n   ✗ Error loading data: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

# Verify
print("\n6. Verifying...")
try:
    with engine.connect() as conn:
        result = conn.execute(text("SELECT COUNT(*) FROM trade_data"))
        count = result.fetchone()[0]
        print(f"   ✓ Database has {count} rows")
        
        if count == total_rows:
            print("\n" + "="*70)
            print("✅ SUCCESS! All data loaded correctly!")
            print("="*70)
        else:
            print(f"\n⚠ Warning: Expected {total_rows} but got {count}")
            
except Exception as e:
    print(f"   ✗ Verification error: {e}")

print("\nNext: Run queries in pgAdmin")