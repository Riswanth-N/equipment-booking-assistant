import os
from datetime import datetime

import streamlit as st
import pandas as pd
from dotenv import load_dotenv

load_dotenv()

# Load Streamlit Cloud secrets before importing database modules
try:
    for key in ("GROQ_API_KEY", "GROQ_MODEL", "DATABASE_URL"):
        if key in st.secrets:
            os.environ[key] = str(st.secrets[key])
except Exception:
    pass

from db import init_db, SessionLocal, Equipment, Booking
from assistant import chat_with_tools

load_dotenv()
st.set_page_config(page_title="EquipReserve AI", page_icon="🧰", layout="wide")
init_db()

st.title("🧰 EquipReserve AI")
st.caption("Equipment booking and reservation assistant · AI-powered · Database-backed")

with SessionLocal() as db:
    equipment = db.query(Equipment).order_by(Equipment.name).all()
    if not equipment:
        st.info("No equipment is registered yet. Add equipment in the sidebar to get started.")

with st.sidebar:
    st.header("⚙️ Equipment management")
    with st.form("add_equipment", clear_on_submit=True):
        name = st.text_input("Equipment name", placeholder="e.g. DSLR Camera")
        category = st.text_input("Category", placeholder="e.g. Camera")
        description = st.text_area("Description", placeholder="Optional details")
        submitted = st.form_submit_button("Add equipment", use_container_width=True)
        if submitted:
            if not name.strip():
                st.error("Equipment name is required.")
            else:
                with SessionLocal() as db:
                    exists = db.query(Equipment).filter(Equipment.name.ilike(name.strip())).first()
                    if exists:
                        st.warning("Equipment with this name already exists.")
                    else:
                        db.add(Equipment(name=name.strip(), category=category.strip() or "General", description=description.strip(), active=True))
                        db.commit()
                        st.success(f"Added {name.strip()}.")
                        st.rerun()
    st.divider()
    st.markdown("**Try asking:**")
    st.markdown("- Is the DSLR camera free tomorrow from 10 AM to noon?\n- Book the projector for me on 2026-12-12 from 2 PM to 4 PM.\n- Show my reservations\n- Cancel booking 3")

chat_col, info_col = st.columns([1.35, 1], gap="large")
with chat_col:
    st.subheader("💬 Booking assistant")
    if "messages" not in st.session_state:
        st.session_state.messages = [{"role": "assistant", "content": "Hi! I can check equipment availability, create or modify reservations, and cancel bookings. Tell me what equipment you need and the date/time."}]
    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
    prompt = st.chat_input("Ask about equipment or reservations…")
    if prompt:
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)
        with st.chat_message("assistant"):
            with st.spinner("Checking the booking database…"):
                try:
                    answer = chat_with_tools(st.session_state.messages)
                except Exception as exc:
                    answer = f"I couldn't complete that request: {exc}\n\nPlease check that GROQ_API_KEY and DATABASE_URL are configured."
                st.markdown(answer)
        st.session_state.messages.append({"role": "assistant", "content": answer})

with info_col:
    st.subheader("📊 Live reservation dashboard")
    with SessionLocal() as db:
        all_equipment = db.query(Equipment).filter(Equipment.active.is_(True)).order_by(Equipment.name).all()
        all_bookings = db.query(Booking).order_by(Booking.start_time.desc()).all()
        active_bookings = [b for b in all_bookings if b.status == "confirmed" and b.end_time > datetime.utcnow()]
        c1, c2, c3 = st.columns(3)
        c1.metric("Equipment", len(all_equipment))
        c2.metric("Active bookings", len(active_bookings))
        c3.metric("Total reservations", len(all_bookings))
        st.markdown("**Equipment inventory**")
        if all_equipment:
            st.dataframe(pd.DataFrame([{"Equipment": e.name, "Category": e.category, "Description": e.description or "—"} for e in all_equipment]), use_container_width=True, hide_index=True)
        else:
            st.caption("Add equipment from the sidebar.")
        st.markdown("**Recent reservations**")
        if all_bookings:
            rows = []
            for b in all_bookings[:20]:
                e = db.get(Equipment, b.equipment_id)
                rows.append({"ID": b.id, "Equipment": e.name if e else "(removed)", "Booked by": b.booked_by, "Start": b.start_time.strftime("%d %b %Y, %I:%M %p"), "End": b.end_time.strftime("%d %b %Y, %I:%M %p"), "Status": b.status})
            st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
        else:
            st.caption("No reservations yet. Create one using the assistant.")

st.divider()
st.caption("Demo note: bookings are stored in the configured database. All availability checks and booking changes are executed by backend tools, not generated by the LLM.")
