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
st.set_page_config(page_title="CineBook App", page_icon="🎬", layout="wide")
st.markdown("""
<style>
div[data-testid="InputInstructions"] {
    display: none;
}
</style>
""", unsafe_allow_html=True)
init_db()

st.title("🎬 CineBook")
st.caption("Film production studio reservations · Simple, reliable, database-backed")

with SessionLocal() as db:
    equipment = db.query(Equipment).order_by(Equipment.name).all()
    if not equipment:
        st.info("No studio resources are registered yet. Add one from the sidebar to get started.")

with st.sidebar:
    st.header("⚙️ Studio resource management")
    with st.form("add_equipment", clear_on_submit=True):
        name = st.text_input("Resource name", placeholder="e.g. Film Shooting Studio")
        category = st.text_input("Category", placeholder="e.g. Studio Space")
        description = st.text_area("Description", placeholder="Optional details")
        submitted = st.form_submit_button("Add studio resource", use_container_width=True)
        if submitted:
            if not name.strip():
                st.error("Resource name is required.")
            else:
                with SessionLocal() as db:
                    exists = db.query(Equipment).filter(Equipment.name.ilike(name.strip())).first()
                    if exists:
                        st.warning("A resource with this name already exists.")
                    else:
                        db.add(Equipment(name=name.strip(), category=category.strip() or "General", description=description.strip(), active=True))
                        db.commit()
                        st.success(f"Added {name.strip()}.")
                        st.rerun()
    st.divider()
    st.markdown("**Try asking:**")
    st.markdown("- Is the Film Shooting Studio available tomorrow from 10 AM to 12 PM?\n- Book the Green Screen Studio on 2026-12-14 from 2 PM to 4 PM.\n- Show my reservations\n- Cancel booking 3")

chat_col, info_col = st.columns([1.35, 1], gap="large")
with chat_col:
    st.subheader("💬 CineBook assistant")
    if "messages" not in st.session_state:
        st.session_state.messages = [{"role": "assistant", "content": "Welcome to CineBook! I can check studio availability, make reservations, reschedule bookings, and cancel them. Tell me which studio space or production resource you need and when."}]
    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
    prompt = st.chat_input("Ask about studio spaces or reservations…")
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
        all_bookings = (
            db.query(Booking)
            .join(Equipment, Booking.equipment_id == Equipment.id)
            .filter(Equipment.active.is_(True))
            .order_by(Booking.start_time.desc())
            .all()
        )
        active_bookings = [b for b in all_bookings if b.status == "confirmed" and b.end_time > datetime.utcnow()]
        c1, c2, c3 = st.columns(3)
        c1.metric("Studio resources", len(all_equipment))
        c2.metric("Active bookings", len(active_bookings))
        c3.metric("All reservations (incl. cancelled)", len(all_bookings))
        st.markdown("**Studio resources**")
        if all_equipment:
            st.dataframe(pd.DataFrame([{"Resource": e.name, "Category": e.category, "Description": e.description or "—"} for e in all_equipment]), use_container_width=True, hide_index=True)
        else:
            st.caption("Add a studio resource from the sidebar.")
        
        st.markdown("**Current reservations**")

        current_bookings = [
            b for b in all_bookings
            if b.status == "confirmed"
        ]

        if current_bookings:
            rows = []
            for number, b in enumerate(current_bookings, start=1):
                e = db.get(Equipment, b.equipment_id)
                rows.append({
                    "No.": number,
                    "Booking ID": b.id,
                    "Resource": e.name if e else "(removed)",
                    "Booked by": b.booked_by,
                    "Start": b.start_time.strftime("%d %b %Y, %I:%M %p"),
                    "End": b.end_time.strftime("%d %b %Y, %I:%M %p"),
                    "Status": b.status
                })

            st.dataframe(
                pd.DataFrame(rows),
                use_container_width=True,
                hide_index=True
            )
        else:
            st.caption("No confirmed reservations yet.")


st.divider()
st.caption("CineBook stores reservations in the configured database. Availability checks and booking changes are validated by the booking system.")
