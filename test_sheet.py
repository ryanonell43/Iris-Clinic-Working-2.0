import streamlit as st
import gspread
from google.oauth2.service_account import Credentials
import pandas as pd
from datetime import datetime

# --- CONFIG ---
JSON_FILE = "/Users/ryanonell/Documents/Iris_App/streamlitpatientapp-f51004ad6e60.json"
SHEET_NAME = "PatientPayments"

# --- AUTHENTICATE GOOGLE SHEET ---
scopes = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive"
]
creds = Credentials.from_service_account_file(JSON_FILE, scopes=scopes)
client = gspread.authorize(creds)

# --- OPEN OR CREATE SHEET ---
try:
    sheet = client.open(SHEET_NAME).sheet1
except gspread.SpreadsheetNotFound:
    st.info(f"Sheet '{SHEET_NAME}' not found. Creating a new one...")
    sheet = client.create(SHEET_NAME).sheet1
    sheet.append_row(["Patient Name", "Amount Paid", "Date", "Notes"])
    st.success(f"Sheet '{SHEET_NAME}' created successfully!")

# --- LOAD DATA ---
records = sheet.get_all_records()
df = pd.DataFrame(records)

# Ensure the DataFrame has exactly 4 columns for safe editing
if df.shape[1] != 4:
    df = pd.DataFrame(records, columns=["Patient Name", "Amount Paid", "Date", "Notes"])

st.title("Patient Payments Tracker")

# --- FILTER DATA ---
st.subheader("Filter Payments")
with st.expander("Filter Options"):
    patient_filter = st.text_input("Filter by Patient Name")
    start_date = st.date_input("Start Date", value=datetime.today())
    end_date = st.date_input("End Date", value=datetime.today())

filtered_df = df.copy()
if patient_filter:
    filtered_df = filtered_df[filtered_df.iloc[:,0].str.contains(patient_filter, case=False, na=False)]
if "Date" in filtered_df.columns:
    filtered_df.iloc[:,2] = pd.to_datetime(filtered_df.iloc[:,2], errors='coerce')
    filtered_df = filtered_df[(filtered_df.iloc[:,2] >= pd.to_datetime(start_date)) &
                              (filtered_df.iloc[:,2] <= pd.to_datetime(end_date))]

# --- DISPLAY FILTERED DATA ---
st.dataframe(filtered_df)

# --- TOTAL AMOUNT ---
if not filtered_df.empty:
    total_amount = filtered_df.iloc[:,1].sum()
    st.subheader(f"Total Amount Paid: ₱{total_amount:,.2f}")

# --- ADD NEW ENTRY ---
st.subheader("Add New Payment")
with st.form(key="add_payment_form"):
    patient_name = st.text_input("Patient Name")
    amount_paid = st.number_input("Amount Paid", min_value=0.0, step=0.01)
    date = st.date_input("Date", value=datetime.today())
    notes = st.text_area("Notes (optional)")
    submit = st.form_submit_button("Add Payment")

if submit:
    if patient_name.strip() == "":
        st.error("Patient Name cannot be empty.")
    else:
        new_row = [patient_name, amount_paid, str(date), notes]
        sheet.append_row(new_row)
        st.success(f"Added payment for {patient_name} successfully!")
        df = pd.DataFrame(sheet.get_all_records())

# --- EDIT / DELETE ENTRY ---
st.subheader("Edit or Delete Payment")
if not df.empty:
    selected_index = st.number_input("Select Row Index to Edit/Delete (starts at 0)", min_value=0, max_value=len(df)-1, step=1)
    if st.button("Load Selected Row"):
        row = df.iloc[selected_index]
        new_name = st.text_input("Patient Name", value=row.iloc[0])
        new_amount = st.number_input("Amount Paid", min_value=0.0, step=0.01, value=float(row.iloc[1]))
        new_date = st.date_input("Date", value=pd.to_datetime(row.iloc[2]))
        new_notes = st.text_area("Notes", value=row.iloc[3])

        if st.button("Update Row"):
            sheet.update(f"A{selected_index+2}", [[new_name, new_amount, str(new_date), new_notes]])
            st.success("Row updated successfully!")
            df = pd.DataFrame(sheet.get_all_records())

        if st.button("Delete Row"):
            sheet.delete_rows(selected_index+2)
            st.success("Row deleted successfully!")
            df = pd.DataFrame(sheet.get_all_records())

# --- DOWNLOAD DATA ---
csv = df.to_csv(index=False).encode("utf-8")
st.download_button(
    label="Download CSV",
    data=csv,
    file_name="patient_payments.csv",
    mime="text/csv"
)
