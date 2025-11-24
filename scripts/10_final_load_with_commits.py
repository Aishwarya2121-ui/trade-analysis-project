import psycopg2
import pandas as pd

print("="*70)
print("FINAL DATA LOADER WITH EXPLICIT COMMITS")
print("="*70)

# Read CSV
print("\n1. Reading CSV...")
df = pd.read_csv('data/processed/cleaned_trade_data_fixed.csv')
print(f"   ✓ {len(df)} rows loaded from CSV")

# Connect
print("\n2. Connecting to PostgreSQL...")
try:
    conn = psycopg2.connect(
        host="localhost",
        database="trade_analysis",
        user="postgres",
        password="AIshuu@123",
        port=5432
    )
    cursor = conn.cursor()
    print("   ✓ Connected!")
except Exception as e:
    print(f"   ✗ Failed: {e}")
    exit()

# Clear table
print("\n3. Clearing table...")
cursor.execute("DELETE FROM trade_data")
conn.commit()
cursor.execute("SELECT COUNT(*) FROM trade_data")
count = cursor.fetchone()[0]
print(f"   ✓ Table has {count} rows (should be 0)")

# Prepare column list
columns = df.columns.tolist()
column_names = ', '.join(columns)
placeholders = ', '.join(['%s'] * len(columns))
insert_query = f"INSERT INTO trade_data ({column_names}) VALUES ({placeholders})"

# Insert all rows
print(f"\n4. Inserting {len(df)} rows...")
inserted = 0

for idx, row in df.iterrows():
    # Convert row to tuple, replacing NaN with None
    values = tuple(None if pd.isna(val) else val for val in row)
    
    try:
        cursor.execute(insert_query, values)
        inserted += 1
        
        # Commit every 50 rows
        if inserted % 50 == 0:
            conn.commit()
            percent = (inserted / len(df)) * 100
            print(f"   [{percent:5.1f}%] Inserted and committed {inserted}/{len(df)} rows", end='\r')
            
    except Exception as e:
        print(f"\n   ✗ Error at row {inserted}: {e}")
        conn.rollback()
        break

# Final commit
conn.commit()
print(f"\n   ✓ Committed all {inserted} rows")

# Verify
print("\n5. Verifying...")
cursor.execute("SELECT COUNT(*) FROM trade_data")
final_count = cursor.fetchone()[0]
print(f"   Database has: {final_count} rows")

if final_count == len(df):
    print("\n" + "="*70)
    print(f"✅ SUCCESS! ALL {len(df)} ROWS LOADED AND COMMITTED!")
    print("="*70)
else:
    print(f"\n⚠ Expected {len(df)} but got {final_count}")

# Close connection
cursor.close()
conn.close()

print("\nVerify in pgAdmin: SELECT COUNT(*) FROM trade_data;")
print("="*70)