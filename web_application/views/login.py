import streamlit as st

import api_client as api

st.title("Log in")
st.caption("Sign in to see the maps, tables and charts.")

# After a successful sign-up, views/signup.py leaves a message here.
notice = st.session_state.pop("signup_notice", None)

_, middle, _ = st.columns([1, 2, 1])
with middle:
    if notice:
        st.success(notice)

    with st.form("login_form"):
        username = st.text_input("Username")
        password = st.text_input("Password", type="password")
        submitted = st.form_submit_button("Log in", type="primary")

    if submitted:
        if not username.strip() or not password:
            st.error("Enter your username and your password.")
        else:
            try:
                with st.spinner("Checking your login..."):
                    user = api.login(username, password)
            except api.ApiError as exc:
                st.error(str(exc))
            else:
                # app.py sees "user" and switches from the public pages to the protected ones.
                st.session_state["user"] = {"user_id": user["user_id"], "username": user["username"]}
                st.rerun()

    st.page_link("views/signup.py", label="No account yet? Sign up", icon=":material/person_add:")
