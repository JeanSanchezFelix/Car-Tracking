"""Car Tracking web application (Phase III).

Run with:  streamlit run app.py
All data comes from the Phase II REST API (see api_client.py); set API_BASE_URL to point at it.

Login gate: until the REST API has accepted a login, only the Log in and Sign up pages exist, so no
map, table or chart can be opened. Pages that need a login go in the `pages` list below.
"""

import streamlit as st

st.set_page_config(page_title="Car Tracking", page_icon=":material/directions_car:", layout="wide")

# Pages that need a login. Add each new page here, one line each.
pages = [
    st.Page("views/parking_areas.py", title="Parking areas", icon=":material/local_parking:"),
    st.Page("views/road_segments.py", title="Road segments", icon=":material/route:"),
    st.Page("views/latest_pings.py", title="Latest vehicle pings", icon=":material/location_on:"),
    st.Page("views/breadcrumb.py", title="Vehicle breadcrumb", icon=":material/timeline:"),
    st.Page("views/daily_pings.py", title="Daily ping count", icon=":material/bar_chart:"),
]

# The only pages a visitor can open before logging in.
public_pages = [
    st.Page("views/login.py", title="Log in", icon=":material/login:", default=True),
    st.Page("views/signup.py", title="Sign up", icon=":material/person_add:"),
]

user = st.session_state.get("user")  # set by views/login.py after the API accepts the login
if user is None:
    st.navigation(public_pages).run()
else:
    with st.sidebar:
        st.markdown(f"Signed in as **{user['username']}**")
        if st.button("Log out", icon=":material/logout:"):
            st.session_state.clear()
            st.rerun()
    st.navigation(pages).run()
