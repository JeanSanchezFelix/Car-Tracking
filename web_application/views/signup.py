import streamlit as st

import api_client as api

st.title("Sign up")
st.caption("Create an account. The REST API stores it in the database.")

_, middle, _ = st.columns([1, 2, 1])
with middle:
    with st.form("signup_form"):
        username = st.text_input("Username", help="3 to 50 characters.")
        password = st.text_input("Password", type="password", help="At least 6 characters.")
        confirm = st.text_input("Confirm password", type="password")
        submitted = st.form_submit_button("Create account", type="primary")

    if submitted:
        # Quick checks here; the REST API checks everything again and sends its own message.
        if not username.strip() or not password:
            st.error("Enter a username and a password.")
        elif password != confirm:
            st.error("The two passwords do not match.")
        else:
            try:
                with st.spinner("Creating your account..."):
                    user = api.signup(username, password)
            except api.ApiError as exc:
                st.error(str(exc))
            else:
                st.session_state["signup_notice"] = f"Account created for {user['username']}. You can log in now."
                st.switch_page("views/login.py")

    st.page_link("views/login.py", label="Already have an account? Log in", icon=":material/login:")
