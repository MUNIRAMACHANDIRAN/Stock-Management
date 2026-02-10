import streamlit as st
import pandas as pd
import os
from datetime import date
from data_processor import ExcelParser, StockAging

# Page Config
st.set_page_config(page_title="Stock Reporting System", layout="wide")

# Title
st.title("🍷 Stock Reporting & Consolidation Tool")

# Initialize Session State
if 'consolidated_data' not in st.session_state:
    st.session_state['consolidated_data'] = pd.DataFrame()

if 'shop_list' not in st.session_state:
    st.session_state['shop_list'] = []

# Sidebar - Configuration
st.sidebar.header("Configuration")
history_file = st.sidebar.text_input("History File Path", "receipt_history.csv")

# 1. Input Section
st.header("1. Add Shop Report")
with st.expander("Upload New Report", expanded=True):
    col1, col2, col3 = st.columns(3)
    with col1:
        shop_name = st.text_input("Shop Name", placeholder="e.g., Shop 1")
    with col2:
        location = st.text_input("Location", placeholder="e.g., Downtown")
    with col3:
        report_date = st.date_input("Report Date", date.today())

    uploaded_file = st.file_uploader("Upload Excel File (Book1 format)", type=['xlsx', 'xls'])

    if st.button("Process & Add to Report"):
        if uploaded_file and shop_name and location:
            try:
                # Save uploaded file temporarily
                temp_path = f"temp_{uploaded_file.name}"
                with open(temp_path, "wb") as f:
                    f.write(uploaded_file.getbuffer())

                # Parse Data
                parser = ExcelParser(temp_path)
                df = parser.parse(shop_name, location, str(report_date))

                if not df.empty:
                    # Update History & Calculate Aging
                    aging = StockAging(history_file)
                    aging.update_history(df)
                    final_df = aging.calculate_aging(df, str(report_date))
                    
                    # Add to session state
                    st.session_state['consolidated_data'] = pd.concat(
                        [st.session_state['consolidated_data'], final_df], 
                        ignore_index=True
                    )
                    
                    st.session_state['shop_list'].append(f"{shop_name} - {location} ({report_date})")
                    st.success(f"Added data for {shop_name}. Total records: {len(final_df)}")
                else:
                    st.error("No valid data found in the file. Please check the format.")
                
                # Cleanup
                os.remove(temp_path)
            
            except Exception as e:
                st.error(f"Error processing file: {e}")
        else:
            st.warning("Please fill in Shop Name, Location and upload a file.")

# 2. Consolidated Report
st.divider()
st.header("2. Consolidated Report")

if not st.session_state['consolidated_data'].empty:
    data = st.session_state['consolidated_data']

    # Filters
    st.subheader("Filters")
    col_f1, col_f2, col_f3 = st.columns(3)
    
    with col_f1:
        brands = st.multiselect("Select Brands", options=data['Brand Name'].unique())
    with col_f2:
        pack_sizes = st.multiselect("Select Pack Sizes", options=data['Pack Size'].unique())
    with col_f3:
        min_mrp = int(data['MRP'].min())
        max_mrp = int(data['MRP'].max())
        mrp_range = st.slider("MRP Range", min_mrp, max_mrp, (min_mrp, max_mrp))

    # Apply Filters
    filtered_data = data.copy()
    if brands:
        filtered_data = filtered_data[filtered_data['Brand Name'].isin(brands)]
    if pack_sizes:
        filtered_data = filtered_data[filtered_data['Pack Size'].isin(pack_sizes)]
    
    filtered_data = filtered_data[
        (filtered_data['MRP'] >= mrp_range[0]) & 
        (filtered_data['MRP'] <= mrp_range[1])
    ]

    # Metrics
    total_stock_value = (filtered_data['Closing Balance'] * (filtered_data['MRP'] / filtered_data['Pack Size'] * 1000)).sum() 
    # Logic note: MRP in file usually per bottle? 
    # In parser: 'MRP' column value is taken directly. 
    # Usually MRP is per unit. Value = Closing Balance * MRP.
    # Let's assume MRP is per unit.
    total_value = (filtered_data['Closing Balance'] * filtered_data['MRP']).sum()
    old_stock_value = (filtered_data['Stock > 90 Days'] * filtered_data['MRP']).sum()

    m1, m2, m3 = st.columns(3)
    m1.metric("Total Stock (Units)", f"{filtered_data['Closing Balance'].sum():,.0f}")
    m2.metric("Total Value (Approx)", f"₹ {total_value:,.2f}")
    m3.metric("Old Stock Value (>90 Days)", f"₹ {old_stock_value:,.2f}", delta_color="inverse")

    # Main Table
    st.subheader("Detailed Stock Data")
    st.dataframe(filtered_data, use_container_width=True)

    # 3. Aging Report View
    st.divider()
    st.subheader("⚠️ 90 Days Aging Report")
    st.info("Showing items where 'Stock > 90 Days' is greater than 0")
    
    aging_data = filtered_data[filtered_data['Stock > 90 Days'] > 0].copy()
    
    if not aging_data.empty:
        st.dataframe(
            aging_data[['Shop Name', 'Brand Name', 'Pack Size', 'Closing Balance', 'Stock > 90 Days', 'MRP']], 
            use_container_width=True
        )
    else:
        st.success("No old stock found based on receipts from the last 90 days!")

    # Export
    st.divider()
    if st.button("Export Filtered Report to CSV"):
        csv = filtered_data.to_csv(index=False).encode('utf-8')
        st.download_button(
            label="Download CSV",
            data=csv,
            file_name='consolidated_stock_report.csv',
            mime='text/csv',
        )

else:
    st.info("No data added yet. Use the section above to add shop reports.")

# Sidebar Info
st.sidebar.divider()
st.sidebar.subheader("Loaded Shops")
for s in st.session_state['shop_list']:
    st.sidebar.text(f"• {s}")
