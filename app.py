import streamlit as st
import pandas as pd
from datetime import datetime
from scraper import scrape_gmaps
from excel_export import generate_excel_file

st.set_page_config(
    page_title="LeadPulse - Google Maps B2B Lead Extractor",
    page_icon="🚀",
    layout="wide"
)

st.title("🚀 Google Maps B2B Lead & Email Extractor")
st.markdown("Extract verified business names, phone numbers, addresses, and **emails automatically from company websites**.")

col1, col2 = st.columns([3, 1])

with col1:
    keyword = st.text_input(
        "Search Keyword (City, Area, or Category)",
        value="Corporate offices in Okhla Phase 3",
        placeholder="e.g. Corporate offices in Okhla Phase 3, IT companies in Noida, Schools in Jaipur"
    )

with col2:
    max_results = st.slider(
        "Max Leads to Extract",
        min_value=10,
        max_value=150,
        value=30,
        step=10
    )

extract_emails = st.checkbox(
    "Auto-Extract Website Emails",
    value=True,
    help="Visits company websites in background to find official contact/info emails"
)

st.write("")
start_btn = st.button("🚀 Start Extracting Leads", type="primary", use_container_width=False)

if start_btn:
    if not keyword or not keyword.strip():
        st.error("Please enter a search keyword!")
    else:
        status_box = st.empty()
        progress_bar = st.progress(0)
        table_box = st.empty()
        
        status_box.info(f"🔍 Searching Google Maps for '{keyword}'...")
        
        def on_progress(lead, current, total, msg):
            pct = min(current / max(total, 1), 0.95)
            progress_bar.progress(pct)
            status_box.info(f"⏳ {msg}")
            
        leads = scrape_gmaps(
            keyword=keyword,
            max_results=max_results,
            extract_emails=extract_emails,
            progress_callback=on_progress
        )
        
        progress_bar.progress(1.0)
        
        if leads:
            status_box.success(f"✅ Successfully extracted {len(leads)} leads!")
            
            # Create DataFrame
            df = pd.DataFrame([{
                "S.No.": i + 1,
                "Company Name": l.get('name', ''),
                "Category": l.get('category', ''),
                "Phone Number": l.get('phone', ''),
                "Email Address": l.get('email', ''),
                "Website": l.get('website', ''),
                "Address": l.get('address', ''),
                "Rating": l.get('rating', '')
            } for i, l in enumerate(leads)])
            
            table_box.dataframe(df, use_container_width=True)
            
            # Generate Excel
            excel_buf = generate_excel_file(leads)
            clean_kw = "".join(c for c in keyword if c.isalnum() or c in (' ', '_', '-')).rstrip().replace(' ', '_')
            filename = f"{clean_kw}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
            
            st.download_button(
                label="📥 Download Clean Excel File (.xlsx)",
                data=excel_buf.getvalue(),
                file_name=filename,
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            )
        else:
            status_box.error("No leads found for this query. Try a different keyword.")
