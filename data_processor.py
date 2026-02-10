import pandas as pd
import numpy as np

class ExcelParser:
    def __init__(self, file_path):
        self.file_path = file_path
        self.df = None
        self.pack_sizes = [1000, 750, 375, 180]
        # Column indices (0-based) based on inspect_excel.py analysis
        self.col_map = {
            'brand': 1,
            'mrp': {1000: 2, 750: 3, 375: 4, 180: 5},
            'opening': {1000: 6, 750: 7, 375: 8, 180: 9},
            'receipt': {1000: 11, 750: 12, 375: 13, 180: 14},
            'sales': {1000: 21, 750: 22, 375: 23, 180: 24},
            'closing': {1000: 26, 750: 27, 375: 28, 180: 29}
        }

    def load_data(self):
        try:
            # Load the file, skipping first 2 rows (header garbage)
            # Actually, row 0 is main header, row 1 is sub-header (sizes)
            # Row 2 is empty/separator
            # Row 3 is start of data?
            # Let's read without header and manually slice
            self.df = pd.read_excel(self.file_path, header=None)
            return True
        except Exception as e:
            print(f"Error loading file: {e}")
            return False

    def parse(self, shop_name, location, report_date):
        if self.df is None:
            if not self.load_data():
                return pd.DataFrame()

        processed_data = []

        # Iterate through rows starting from index 3 (where data likely begins)
        # We look for rows where 'Sl.' (col 0) is a number or 'Brand Name' (col 1) is valid
        start_row = 3
        
        for index, row in self.df.iloc[start_row:].iterrows():
            brand_name = row[self.col_map['brand']]
            
            # Skip empty rows or rows that mimic headers/footers
            if pd.isna(brand_name) or str(brand_name).strip() == '' or str(brand_name).lower() == 'total':
                continue

            for size in self.pack_sizes:
                try:
                    # Extract values
                    mrp = row[self.col_map['mrp'][size]]
                    opening = row[self.col_map['opening'][size]]
                    receipt = row[self.col_map['receipt'][size]]
                    sales = row[self.col_map['sales'][size]]
                    closing = row[self.col_map['closing'][size]]

                    # Handle NaNs and convert to float/int
                    opening = float(opening) if pd.notna(opening) else 0.0
                    receipt = float(receipt) if pd.notna(receipt) else 0.0
                    sales = float(sales) if pd.notna(sales) else 0.0
                    closing = float(closing) if pd.notna(closing) else 0.0
                    mrp = float(mrp) if pd.notna(mrp) else 0.0

                    # Only add record if there is some activity or stock
                    if opening > 0 or receipt > 0 or sales > 0 or closing > 0:
                        processed_data.append({
                            'Date': report_date,
                            'Shop Name': shop_name,
                            'Location': location,
                            'Brand Name': str(brand_name).strip(),
                            'Pack Size': size,
                            'MRP': mrp,
                            'Opening Balance': opening,
                            'Receipt': receipt,
                            'Sales': sales,
                            'Closing Balance': closing
                        })
                except Exception as e:
                    # print(f"Error parsing row {index}, size {size}: {e}")
                    continue

        return pd.DataFrame(processed_data)

import os
from datetime import datetime, timedelta

class StockAging:
    def __init__(self, history_file='receipt_history.csv'):
        self.history_file = history_file
        self.history_df = self._load_history()

    def _load_history(self):
        if os.path.exists(self.history_file):
            try:
                return pd.read_csv(self.history_file)
            except Exception:
                return pd.DataFrame(columns=['Date', 'Shop Name', 'Location', 'Brand Name', 'Pack Size', 'Receipt'])
        return pd.DataFrame(columns=['Date', 'Shop Name', 'Location', 'Brand Name', 'Pack Size', 'Receipt'])

    def update_history(self, new_data):
        # new_data is the DataFrame from ExcelParser
        # Extract only receipt data where Receipt > 0
        receipts = new_data[new_data['Receipt'] > 0][['Date', 'Shop Name', 'Location', 'Brand Name', 'Pack Size', 'Receipt']].copy()
        
        if receipts.empty:
            return

        # Ensure Date is string YYYY-MM-DD
        # Remove existing entries for the same Shop and Date to avoid duplicates/updates
        # We assume one report per shop per date
        shops = receipts['Shop Name'].unique()
        dates = receipts['Date'].unique()
        
        for shop in shops:
            for date in dates:
                # Remove rows matching shop and date
                self.history_df = self.history_df[~((self.history_df['Shop Name'] == shop) & (self.history_df['Date'] == date))]

        self.history_df = pd.concat([self.history_df, receipts], ignore_index=True)
        self.history_df.to_csv(self.history_file, index=False)

    def calculate_aging(self, current_stock_df, report_date_str):
        # Convert report_date to datetime
        try:
            report_date = datetime.strptime(report_date_str, '%Y-%m-%d')
        except ValueError:
            # Fallback if date format is different
            return current_stock_df

        cutoff_date = report_date - timedelta(days=90)
        
        # Filter history for relevant receipts (Date > cutoff_date and Date <= report_date)
        # We need to make sure history_df['Date'] is datetime
        self.history_df['Date'] = pd.to_datetime(self.history_df['Date'])
        
        recent_receipts = self.history_df[
            (self.history_df['Date'] > cutoff_date) & 
            (self.history_df['Date'] <= report_date)
        ]

        # Group receipts by (Shop, Brand, Size)
        receipt_sums = recent_receipts.groupby(['Shop Name', 'Brand Name', 'Pack Size'])['Receipt'].sum().reset_index()

        # Merge with current stock
        # We want to keep all rows in current_stock_df
        # Perform left merge
        merged = pd.merge(
            current_stock_df, 
            receipt_sums, 
            on=['Shop Name', 'Brand Name', 'Pack Size'], 
            how='left', 
            suffixes=('', '_Sum')
        )

        merged['Receipt_Sum'] = merged['Receipt_Sum'].fillna(0)
        
        # Calculate Old Stock
        # If Closing Balance > Receipt_Sum (last 90 days), then (Closing - Receipt_Sum) is old
        merged['Stock > 90 Days'] = merged.apply(
            lambda row: max(0, row['Closing Balance'] - row['Receipt_Sum']), axis=1
        )
        
        # Clean up
        merged.drop(columns=['Receipt_Sum'], inplace=True)
        
        return merged

if __name__ == "__main__":
    # Test functionality
    parser = ExcelParser('Book1.xlsx')
    # Use a dummy date
    report_date = '2023-10-01'
    df = parser.parse('Test Shop', 'Test Loc', report_date)
    
    aging = StockAging('test_history.csv')
    aging.update_history(df)
    
    # Calculate aging
    result = aging.calculate_aging(df, report_date)
    print(result[['Brand Name', 'Pack Size', 'Closing Balance', 'Stock > 90 Days']].head())
    
    # Test with a future date
    future_date = '2024-02-01' # > 90 days later
    # If we have closing balance but no new receipts, all should be old?
    # We need to pass a new stock df for future date.
    # Let's just verify the calculation logic on the same date (should be 0 old stock if Closing <= Receipt)
    # Actually, in this file, Receipt might be 0 for many items, but they have Opening Balance.
    # So if Receipt is 0 and Opening is 100 -> Old Stock = 100.
    print("\nCheck for Old Stock (where Receipt=0):")
    print(result[result['Receipt'] == 0][['Brand Name', 'Pack Size', 'Closing Balance', 'Stock > 90 Days']].head())
