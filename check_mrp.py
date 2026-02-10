import pandas as pd

try:
    df = pd.read_excel('Book1.xlsx', header=None)
    # Check columns 2, 3, 4, 5 for rows > 3
    # Convert to numeric, errors='coerce' to turn non-numbers to NaN
    col2 = pd.to_numeric(df.iloc[3:, 2], errors='coerce')
    col3 = pd.to_numeric(df.iloc[3:, 3], errors='coerce')
    col4 = pd.to_numeric(df.iloc[3:, 4], errors='coerce')
    col5 = pd.to_numeric(df.iloc[3:, 5], errors='coerce')

    print("Non-null count in Col 2 (1000ml):", col2.notna().sum())
    print("Non-null count in Col 3 (750ml):", col3.notna().sum())
    print("Non-null count in Col 4 (375ml):", col4.notna().sum())
    print("Non-null count in Col 5 (180ml):", col5.notna().sum())

    if col2.notna().sum() > 0:
        print("\nSample Col 2 data:", col2[col2.notna()].head().tolist())

except Exception as e:
    print(e)
