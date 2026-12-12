"""Streamlit chat UI. Run: API_URL=http://localhost:8080 streamlit run app/ui.py"""
import os

import httpx
import streamlit as st

API_URL = os.getenv("API_URL", "http://localhost:8080")
st.set_page_config(page_title="Bank Policy Assistant", page_icon="🏦")
st.title("🏦 Bank Policy Assistant")

if "history" not in st.session_state:
    st.session_state.history = []

for role, text in st.session_state.history:
    st.chat_message(role).write(text)

if q := st.chat_input("Ask about card disputes, KYC refresh…"):
    st.chat_message("user").write(q)
    r = httpx.post(f"{API_URL}/ask", json={"question": q}, timeout=60).json()
    text = r["answer"] + (f"\n\n_Sources: {', '.join(r['sources'])}_" if r.get("sources") else "")
    if r.get("blocked"):
        text = f"⛔ {r['answer']} ({', '.join(r['violations'])})"
    st.chat_message("assistant").write(text)
    st.session_state.history += [("user", q), ("assistant", text)]
