# app.py (Streamlit Dashboard)
import streamlit as st
import requests
import pandas as pd
import os 

FASTAPI_URL = "http://127.0.0.1:8000"

st.set_page_config(layout="wide")
st.title("📈 Stock Alert Bot Dashboard")

# --- 1. MONITORED STOCKS DISPLAY (With Removal Feature) ---
st.header("Monitored Stocks and Latest Daily Movement")
try:
    stock_response = requests.get(f"{FASTAPI_URL}/stocks")
    stock_list = stock_response.json() if stock_response.status_code == 200 else []

    if stock_list:
        combined_data = []
        for stock in stock_list:
            
            current_pct = stock.get('last_change_pct')
            
            if current_pct is not None:
                # Format the percentage change with sign
                signed_pct = f"{'+' if current_pct >= 0 else ''}{current_pct:.2f}%"
            else:
                signed_pct = "N/A (Run Check First)"
                
            combined_data.append({
                "Symbol": stock['symbol'],
                "Threshold (%)": f"{stock['threshold']:.1f}%",
                "Latest Price": f"{stock.get('price'):.2f}" if stock.get('price') else "N/A",
                "Last Daily Change": signed_pct, 
                "Email Recipient": stock['email'],
                "Phone Recipient": stock['phone'],
                "Remove": False # Checkbox default
            })
            
        df = pd.DataFrame(combined_data)
        
        # Display table with interactive checkbox for removal
        edited_df = st.data_editor(
            df, 
            column_config={"Remove": st.column_config.CheckboxColumn("Remove?", default=False)},
            disabled=df.columns[:-1], # Disable editing everything except the Remove column
            hide_index=True,
            use_container_width=True
        )
        
        # Removal Logic button
        if st.button("Confirm Removal of Selected Stocks"):
            stocks_to_remove = edited_df[edited_df['Remove'] == True]['Symbol'].tolist()
            
            if stocks_to_remove:
                st.info(f"Attempting to remove: {', '.join(stocks_to_remove)}")
                
                success_count = 0
                for symbol in stocks_to_remove:
                    remove_response = requests.post(f"{FASTAPI_URL}/remove_stock/{symbol}")
                    if remove_response.status_code == 200:
                        success_count += 1
                        
                if success_count > 0:
                    st.success(f"Successfully removed {success_count} stock(s).")
                    st.rerun() # Refresh dashboard
                else:
                    st.error("Failed to remove stocks. Check backend logs.")
            else:
                st.warning("No stocks selected for removal.")
                
    else:
        st.info("No stocks are currently being monitored. Use the form below to add one.")
        
except requests.exceptions.ConnectionError:
    st.error(f"⚠️ Could not connect to FastAPI server at {FASTAPI_URL}. Ensure uvicorn main:app is running!")

st.markdown("---")

# --- 2. ADD STOCK WIDGET ---
st.header("Add New Stock")
with st.form("add_stock_form"):
    col1, col2 = st.columns(2)
    
    with col1:
        new_symbol = st.text_input("Stock Ticker (e.g., TCS.NS)", key="sym")
        new_threshold = st.slider("Alert Threshold (%)", min_value=1.0, max_value=20.0, value=5.0, step=0.5)
    
    with col2:
        new_email = st.text_input("Notification Email (Optional)", key="email")
        new_phone = st.text_input("Notification Phone (Optional, E.164 format)", key="phone")

    submitted = st.form_submit_button("Add Stock")
    
    if submitted and new_symbol:
        payload = {
            "symbol": new_symbol.upper(),
            "threshold": new_threshold,
            "notify_email": new_email if new_email else None,
            "notify_phone": new_phone if new_phone else None,
        }
        
        add_response = requests.post(f"{FASTAPI_URL}/add_stock", json=payload)
        
        if add_response.status_code == 200:
            st.success(f"Successfully added {new_symbol}!")
            st.rerun() 
        else:
            # Display detailed error message from the API (e.g., Symbol is invalid)
            error_detail = add_response.json().get('detail', 'Unknown error')
            st.error(f"Failed to add stock: {error_detail}")

st.markdown("---")

# --- 3. RUN CHECK BUTTON ---
st.header("Manual Control")
if st.button("🚀 Run Price Check Now"):
    try:
        run_response = requests.post(f"{FASTAPI_URL}/run_now")
        if run_response.status_code == 200:
            st.success("Checker started successfully! Check the terminal for detailed logs.")
            st.rerun() 
        else:
            st.warning("Failed to trigger check.")
    except Exception:
        st.error("Could not connect to trigger the check.")