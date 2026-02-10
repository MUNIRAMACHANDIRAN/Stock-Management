import pandas as pd

try:
    # Read header rows (0, 1, 2)
    df = pd.read_excel('Book1.xlsx', header=None, nrows=5)
    print("Row 0:", df.iloc[0].tolist())
    print("Row 1:", df.iloc[1].tolist())
    print("Row 2:", df.iloc[2].tolist())
    print("Row 3:", df.iloc[3].tolist())
    
    # Try to find 'Pack Size' or equivalent
    print("\nSearch for 'Pack' or 'Size':")
    for r in range(5):
        row_vals = [str(x) for x in df.iloc[r].tolist()]
        if any('pack' in x.lower() or 'size' in x.lower() or 'ml' in x.lower() for x in row_vals):
            print(f"Found in Row {r}: {row_vals}")

except Exception as e:
    print(e)
