import pandas as pd
import re
import numpy as np
from datetime import datetime

class TradeDataProcessor:
    """
    Advanced data cleaning and feature engineering for international trade data
    """
    
    def __init__(self, filepath):
        """Initialize with Excel file path"""
        print(f"Loading data from: {filepath}")
        self.df = pd.read_excel(filepath)
        self.cleaned_df = None
        print(f"Loaded {len(self.df)} records")
        
    def parse_goods_description(self, description):
        """
        Extract structured information from unstructured Goods Description
        """
        if pd.isna(description):
            return {
                'model_name': None,
                'model_number': None,
                'capacity': None,
                'material_type': None,
                'embedded_qty': None,
                'embedded_unit_price_usd': None
            }
        
        desc = str(description).upper()
        
        # Extract Model Name / Number
        model_pattern = r'([A-Z]{2,4}[-\s]?\d+[-\w]*)'
        model_match = re.search(model_pattern, desc)
        model_full = model_match.group(1) if model_match else None
        
        if model_full:
            parts = re.split(r'[-\s]', model_full, maxsplit=1)
            model_name = parts[0] if len(parts) > 0 else None
            model_number = parts[1] if len(parts) > 1 else None
        else:
            model_name, model_number = None, None
        
        # Capacity extraction
        capacity_patterns = [
            r'(\d+\s*(?:ML|L|KG|G|MM|CM|M|PCS|SET))',
            r'(\d+X\d+)',
        ]
        capacity = None
        for pattern in capacity_patterns:
            cap_match = re.search(pattern, desc)
            if cap_match:
                capacity = cap_match.group(1)
                break
        
        # Material
        materials = ['STEEL', 'MILD STEEL', 'STAINLESS STEEL', 'SS', 
                     'GLASS', 'BOROSILICATE', 'OPALWARE', 
                     'PLASTIC', 'WOODEN', 'METAL']
        material_type = None
        for material in materials:
            if material in desc:
                material_type = material
                break
        
        # Embedded quantity
        qty_pattern = r'QTY[:\s]+([0-9,]+)\s*(PCS|SETS?|NOS|NUM|KGS?)'
        qty_match = re.search(qty_pattern, desc)
        embedded_qty = int(qty_match.group(1).replace(',', '')) if qty_match else None
        
        # Price
        price_patterns = [
            r'USD[:\s]+([0-9.]+)\s*PER',
            r'CNY[:\s]+([0-9.]+)\s*PER',
            r'/USD[:\s]*([0-9.]+)',
            r'/CNY[:\s]*([0-9.]+)'
        ]
        embedded_unit_price = None
        for pattern in price_patterns:
            price_match = re.search(pattern, desc)
            if price_match:
                embedded_unit_price = float(price_match.group(1))
                break
        
        return {
            'model_name': model_name,
            'model_number': model_number,
            'capacity': capacity,
            'material_type': material_type,
            'embedded_qty': embedded_qty,
            'embedded_unit_price_usd': embedded_unit_price
        }
    
    def standardize_units(self, unit):
        """Normalize unit measurements"""
        if pd.isna(unit):
            return 'PCS'
        
        unit = str(unit).upper().strip()
        
        unit_mapping = {
            'NOS': 'PCS',
            'NUM': 'PCS',
            'PIECES': 'PCS',
            'PIECE': 'PCS',
            'SET': 'SET',
            'SETS': 'SET',
            'KG': 'KGS',
            'KILOGRAM': 'KGS',
            'MT': 'MT',
            'METRIC TON': 'MT'
        }
        
        return unit_mapping.get(unit, unit)
    
    def categorize_product(self, hsn_code, goods_desc):
        """Hierarchical categorization"""
        if pd.isna(goods_desc):
            return 'Other', 'Other'
        
        desc = str(goods_desc).upper()
        hsn = str(hsn_code)
        
        if hsn.startswith('73231'):
            cat = 'Steel Products'
            if 'SCRUBBER' in desc:
                return cat, 'Scrubber'
            return cat, 'Kitchen Items'
        elif hsn.startswith('73239'):
            cat = 'Steel Products'
            if 'BASKET' in desc:
                return cat, 'Basket'
            elif 'HANGER' in desc or 'HOOK' in desc:
                return cat, 'Hanger/Hook'
            elif 'STRAINER' in desc or 'FILTER' in desc:
                return cat, 'Strainer/Filter'
            elif 'HOLDER' in desc or 'STAND' in desc:
                return cat, 'Holder/Stand'
            elif 'CUTLERY' in desc:
                return cat, 'Cutlery'
            return cat, 'Kitchen Items'
        
        return 'Other', 'Miscellaneous'
    
    def clean_and_engineer(self):
        print("\n" + "="*60)
        print("STARTING DATA CLEANING & FEATURE ENGINEERING")
        print("="*60)
        
        self.cleaned_df = self.df.copy()
        
        # 1) Parse description
        parsed = self.cleaned_df['GOODS DESCRIPTION'].apply(self.parse_goods_description)
        self.cleaned_df['Model_Name'] = parsed.apply(lambda x: x['model_name'])
        self.cleaned_df['Model_Number'] = parsed.apply(lambda x: x['model_number'])
        self.cleaned_df['Capacity_Spec'] = parsed.apply(lambda x: x['capacity'])
        self.cleaned_df['Material_Type'] = parsed.apply(lambda x: x['material_type'])
        self.cleaned_df['Embedded_Qty'] = parsed.apply(lambda x: x['embedded_qty'])
        self.cleaned_df['Embedded_Unit_Price_USD'] = parsed.apply(
            lambda x: x['embedded_unit_price_usd'])
        
        # 2) Units
        self.cleaned_df['Unit_Standardized'] = self.cleaned_df['UNIT'].apply(self.standardize_units)
        
        # 3) Landed cost
        self.cleaned_df['Grand_Total_INR'] = (
            self.cleaned_df['TOTAL VALUE_INR'].fillna(0) + 
            self.cleaned_df['DUTY PAID_INR'].fillna(0)
        )
        
        # 4) Categories
        cats = self.cleaned_df.apply(lambda r: self.categorize_product(
            r['HS CODE'], r['GOODS DESCRIPTION']), axis=1)
        self.cleaned_df['Category'] = cats.apply(lambda x: x[0])
        self.cleaned_df['Sub_Category'] = cats.apply(lambda x: x[1])
        
        # 5) Dates
        self.cleaned_df['DATE'] = pd.to_datetime(self.cleaned_df['DATE'])
        self.cleaned_df['Year'] = self.cleaned_df['DATE'].dt.year
        self.cleaned_df['Month'] = self.cleaned_df['DATE'].dt.month
        self.cleaned_df['Quarter'] = self.cleaned_df['DATE'].dt.quarter
        
        # 6) Unit economics
        self.cleaned_df['Landed_Cost_Per_Unit'] = (
            self.cleaned_df['Grand_Total_INR'] / self.cleaned_df['QUANTITY']
        ).replace([np.inf, -np.inf], np.nan)
        
        # 7) Clean columns
        self.cleaned_df.columns = [
            c.lower().replace(' ', '_').replace('(', '').replace(')', '').replace('-', '_')
            for c in self.cleaned_df.columns
        ]
        
        print("\nDATA CLEANING COMPLETED!")
        print("="*60)
        return self.cleaned_df
    
    def save_cleaned_data(self, output_path):
        if self.cleaned_df is not None:
            self.cleaned_df.to_csv(output_path, index=False)
            print(f"\n✓ Cleaned data saved to: {output_path}")
        else:
            print("ERROR: Run clean_and_engineer() before saving.")
    
    def generate_summary(self):
        if self.cleaned_df is None:
            print("ERROR: Run clean_and_engineer() first!")
            return
        
        print("\n" + "="*60)
        print("DATA QUALITY SUMMARY")
        print("="*60)
        print(f"Total Records: {len(self.cleaned_df):,}")
        
        try:
            print(f"Date Range: {self.cleaned_df['date'].min()} to {self.cleaned_df['date'].max()}")
        except:
            print("Date Range unavailable")
        
        print(f"Unique HSN Codes: {self.cleaned_df['hs_code'].nunique()}")
        print(f"Unique Categories: {self.cleaned_df['category'].nunique()}")
        print(f"Unique Sub-Categories: {self.cleaned_df['sub_category'].nunique()}")
        
        print("="*60 + "\n")

# ---------------- MAIN EXECUTION ----------------
if __name__ == "__main__":
    print("\n" + "="*60)
    print("TRADE DATA ANALYSIS - DATA CLEANING SCRIPT")
    print("="*60)
    
    input_file = 'data/raw/Sample Data 2.xlsx'
    output_file = 'data/processed/cleaned_trade_data.csv'
    
    try:
        processor = TradeDataProcessor(input_file)
        cleaned_data = processor.clean_and_engineer()
        processor.save_cleaned_data(output_file)

        # Summary (safe)
        try:
            processor.generate_summary()
        except Exception:
            print("\nNote: Summary could not be generated, but data was saved.")

        # 5-row preview
        print("\nSample of cleaned data:")
        print("-" * 60)
        preview_cols = ['date', 'model_name', 'category', 'sub_category',
                        'grand_total_inr', 'landed_cost_per_unit']
        print(cleaned_data[preview_cols].head())

        print("\n" + "="*60)
        print("SUCCESS! Data cleaning completed.")
        print("="*60)

    except FileNotFoundError:
        print(f"\n❌ ERROR: Could not find input file: {input_file}")
        print("Check that the Excel file exists in /data/raw/")
    
    except Exception as e:
        print(f"\n❌ ERROR: {str(e)}")
        print("Fix data issues and run again.")
