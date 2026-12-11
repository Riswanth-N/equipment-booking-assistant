from datetime import datetime
from sqlalchemy import and_
from sqlalchemy.exc import IntegrityError
from db import SessionLocal, Equipment, Booking

DATE_FORMAT = "%Y-%m-%d %H:%M"
def parse_dt(value):
    try:
        return datetime.strptime(value, DATE_FORMAT)
    except ValueError:
        raise ValueError("Date/time must use YYYY-MM-DD HH:MM (24-hour clock).")

def equipment_list():
    with SessionLocal() as db:
        items = db.query(Equipment).filter(Equipment.active.is_(True)).order_by(Equipment.name).all()
        return [{"id": x.id, "name": x.name, "category": x.category, "description": x.description} for x in items]

def check_availability(equipment_name, start_time, end_time):
    start, end = parse_dt(start_time), parse_dt(end_time)
    if end <= start:
        return {"available": False, "message": "End time must be after start time."}
    with SessionLocal() as db:
        equipment = db.query(Equipment).filter(Equipment.name.ilike(equipment_name.strip()), Equipment.active.is_(True)).first()
        if not equipment:
            return {"available": False, "message": f"I couldn't find active equipment named '{equipment_name}'.", "equipment": equipment_list()}
        conflict = db.query(Booking).filter(Booking.equipment_id == equipment.id, Booking.status == "confirmed", Booking.start_time < end, Booking.end_time > start).first()
        if conflict:
            return {"available": False, "equipment": equipment.name, "conflicting_booking_id": conflict.id, "conflict_start": conflict.start_time.strftime(DATE_FORMAT), "conflict_end": conflict.end_time.strftime(DATE_FORMAT), "message": "This time overlaps an existing confirmed reservation."}
        return {"available": True, "equipment": equipment.name, "start_time": start.strftime(DATE_FORMAT), "end_time": end.strftime(DATE_FORMAT), "message": "Equipment is available for this time."}

def create_booking(equipment_name, booked_by, start_time, end_time, purpose=""):
    start, end = parse_dt(start_time), parse_dt(end_time)
    if end <= start:
        return {"success": False, "message": "End time must be after start time."}
    with SessionLocal() as db:
        try:
            # PostgreSQL row lock serializes booking attempts for the same equipment.
            equipment = db.query(Equipment).filter(Equipment.name.ilike(equipment_name.strip()), Equipment.active.is_(True)).with_for_update().first()
            if not equipment:
                return {"success": False, "message": f"Equipment '{equipment_name}' was not found."}
            conflict = db.query(Booking).filter(Booking.equipment_id == equipment.id, Booking.status == "confirmed", Booking.start_time < end, Booking.end_time > start).first()
            if conflict:
                return {"success": False, "message": f"Cannot book: this overlaps confirmed booking #{conflict.id} ({conflict.start_time.strftime(DATE_FORMAT)} to {conflict.end_time.strftime(DATE_FORMAT)})."}
            booking = Booking(equipment_id=equipment.id, booked_by=booked_by.strip(), purpose=purpose.strip(), start_time=start, end_time=end, status="confirmed")
            db.add(booking)
            db.commit()
            return {"success": True, "booking_id": booking.id, "equipment": equipment.name, "booked_by": booking.booked_by, "start_time": start.strftime(DATE_FORMAT), "end_time": end.strftime(DATE_FORMAT), "status": booking.status}
        except Exception:
            db.rollback()
            raise

def get_bookings(booked_by=None, booking_id=None):
    with SessionLocal() as db:
        q = db.query(Booking).join(Equipment)
        if booking_id is not None:
            q = q.filter(Booking.id == int(booking_id))
        if booked_by:
            q = q.filter(Booking.booked_by.ilike(booked_by.strip()))
        rows = q.order_by(Booking.start_time.desc()).all()
        return [{"booking_id": b.id, "equipment": b.equipment.name, "booked_by": b.booked_by, "purpose": b.purpose, "start_time": b.start_time.strftime(DATE_FORMAT), "end_time": b.end_time.strftime(DATE_FORMAT), "status": b.status} for b in rows]

def modify_booking(booking_id, start_time=None, end_time=None, equipment_name=None):
    with SessionLocal() as db:
        try:
            booking = db.query(Booking).filter(Booking.id == int(booking_id)).with_for_update().first()
            if not booking or booking.status != "confirmed":
                return {"success": False, "message": "Confirmed booking not found."}
            start = parse_dt(start_time) if start_time else booking.start_time
            end = parse_dt(end_time) if end_time else booking.end_time
            if end <= start:
                return {"success": False, "message": "End time must be after start time."}
            equipment = booking.equipment
            if equipment_name:
                equipment = db.query(Equipment).filter(Equipment.name.ilike(equipment_name.strip()), Equipment.active.is_(True)).with_for_update().first()
                if not equipment:
                    return {"success": False, "message": "Requested equipment was not found."}
            conflict = db.query(Booking).filter(Booking.equipment_id == equipment.id, Booking.id != booking.id, Booking.status == "confirmed", Booking.start_time < end, Booking.end_time > start).first()
            if conflict:
                return {"success": False, "message": f"Modification rejected: overlaps booking #{conflict.id}."}
            booking.equipment_id, booking.start_time, booking.end_time = equipment.id, start, end
            db.commit()
            return {"success": True, "booking_id": booking.id, "equipment": equipment.name, "start_time": start.strftime(DATE_FORMAT), "end_time": end.strftime(DATE_FORMAT), "status": booking.status}
        except Exception:
            db.rollback()
            raise

def cancel_booking(booking_id):
    with SessionLocal() as db:
        booking = db.query(Booking).filter(Booking.id == int(booking_id)).with_for_update().first()
        if not booking or booking.status != "confirmed":
            return {"success": False, "message": "Confirmed booking not found."}
        booking.status = "cancelled"
        db.commit()
        return {"success": True, "booking_id": booking.id, "status": "cancelled", "message": f"Booking #{booking.id} has been cancelled."}
