import pandas as pd
from sqlalchemy import create_engine, text
import numpy as np
import sys
from urllib.parse import quote_plus

print("=" * 70)
print("          LOADING DATA TO POSTGRESQL DATABASE")
print("=" * 70)

# Read cleaned data
print("\n[1/6] Reading cleaned data...")
try:
    df = pd.read_csv('data/processed/cleaned_trade_data.csv')
    print(f"      ✓ Loaded {len(df):,} records from CSV")
    print(f"      ✓ Found {len(df.columns)} columns")
except FileNotFoundError:
    print("      ✗ Error: cleaned_trade_data.csv not found!")
    print("      Please run 01_data_cleaning.py first")
    sys.exit(1)

# Process date columns
print("\n[2/6] Processing date columns...")
date_columns = [col for col in df.columns if 'date' in col.lower()]
for col in date_columns:
    df[col] = pd.to_datetime(df[col], errors='coerce')
print(f"      ✓ Processed {len(date_columns)} date column(s)")

# Replace infinity and NaN
print("\n[3/6] Cleaning numeric values...")
df = df.replace([np.inf, -np.inf], np.nan)
print("      ✓ Replaced infinity values with NULL")

# Get database password
print("\n[4/6] Connecting to PostgreSQL...")
print("      Enter your PostgreSQL password:")
DB_PASSWORD = input("      Password: ").strip()

try:
    from urllib.parse import quote_plus

    # URL encode the password to handle special characters
    encoded_password = quote_plus(DB_PASSWORD)

    engine = create_engine(
           f'postgresql://postgres:{encoded_password}@localhost:5432/trade_analysis',
    echo=False
    )
    # Test connection
    with engine.connect() as conn:
        conn.execute(text("SELECT 1"))
    print("      ✓ Connected to PostgreSQL successfully!")
except Exception as e:
    print(f"      ✗ Connection failed: {e}")
    print("\n      Troubleshooting:")
    print("      - Check if PostgreSQL service is running")
    print("      - Verify password is correct")
    print("      - Ensure database 'trade_analysis' exists")
    sys.exit(1)

# Load data to database
print("\n[5/6] Loading data to database...")
print("      This will take 1-2 minutes for 2,000+ records...")
print("      Please wait...", end='', flush=True)

try:
    df.to_sql(
        'trade_data', 
        engine, 
        if_exists='replace',
        index=False,
        chunksize=500,
        method='multi'
    )
    print(" Done!")
    print(f"      ✓ Successfully loaded {len(df):,} records!")
except Exception as e:
    print(f"\n      ✗ Error loading data: {e}")
    sys.exit(1)

# Verify data loaded
print("\n[6/6] Verifying data in database...")
try:
    with engine.connect() as conn:
        # Count records
        result = conn.execute(text("SELECT COUNT(*) FROM trade_data"))
        count = result.fetchone()[0]
        print(f"      ✓ Verified: {count:,} records in database")
        
        # Get date range
        result = conn.execute(text("""
            SELECT 
                MIN(date_of_shipment) as first_date,
                MAX(date_of_shipment) as last_date
            FROM trade_data
            WHERE date_of_shipment IS NOT NULL
        """))
        row = result.fetchone()
        if row[0]:
            print(f"      ✓ Date range: {row[0]} to {row[1]}")
        
        # Get unique categories
        result = conn.execute(text("SELECT COUNT(DISTINCT hs_code) FROM trade_data"))
        hsn_count = result.fetchone()[0]
        print(f"      ✓ Unique HSN codes: {hsn_count}")
        
        result = conn.execute(text("SELECT COUNT(DISTINCT category) FROM trade_data"))
        cat_count = result.fetchone()[0]
        print(f"      ✓ Unique categories: {cat_count}")
        
except Exception as e:
    print(f"      ✗ Verification error: {e}")

print("\n" + "=" * 70)
print("✅ DATA LOADING COMPLETED SUCCESSFULLY!")
print("=" * 70)
print("\nYour data is now in PostgreSQL database 'trade_analysis'")
print("\nNext steps:")
print("1. ✓ Data cleaned")
print("2. ✓ Data loaded to PostgreSQL") 
print("3. → Run SQL analysis queries in pgAdmin")
print("4. → Create PowerBI/Tableau dashboard")
print("\n" + "=" * 70)