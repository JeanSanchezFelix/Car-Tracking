"""Car Tracking web application (Phase III).

Run with:  streamlit run app.py
All data comes from the Phase II REST API (see api_client.py); set API_BASE_URL to point at it.
"""

import streamlit as st

st.set_page_config(page_title="Car Tracking", page_icon=":material/directions_car:", layout="wide")

pages = [
    st.Page("views/parking_areas.py", title="Parking areas", icon=":material/local_parking:"),
]

st.navigation(pages).run()
