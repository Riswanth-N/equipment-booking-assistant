import os
from datetime import datetime
from sqlalchemy import create_engine, Column, Integer, String, DateTime, Text, Boolean, ForeignKey, Index
from sqlalchemy.orm import declarative_base, sessionmaker, relationship

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./equipment_bookings.db")
connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, pool_pre_ping=True, connect_args=connect_args)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
Base = declarative_base()

class Equipment(Base):
    __tablename__ = "equipment"
    id = Column(Integer, primary_key=True)
    name = Column(String(120), unique=True, nullable=False, index=True)
    category = Column(String(80), nullable=False, default="General")
    description = Column(Text, default="")
    active = Column(Boolean, default=True, nullable=False)
    bookings = relationship("Booking", back_populates="equipment")

class Booking(Base):
    __tablename__ = "bookings"
    id = Column(Integer, primary_key=True)
    equipment_id = Column(Integer, ForeignKey("equipment.id"), nullable=False, index=True)
    booked_by = Column(String(120), nullable=False)
    purpose = Column(Text, default="")
    start_time = Column(DateTime, nullable=False, index=True)
    end_time = Column(DateTime, nullable=False, index=True)
    status = Column(String(20), nullable=False, default="confirmed", index=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    equipment = relationship("Equipment", back_populates="bookings")
    __table_args__ = (Index("ix_booking_overlap_lookup", "equipment_id", "status", "start_time", "end_time"),)

def init_db():
    Base.metadata.create_all(bind=engine)
    # Seed demo inventory only when the equipment table is empty.
    with SessionLocal() as db:
        if db.query(Equipment).count() == 0:
            db.add_all([
                Equipment(name="DSLR Camera", category="Camera", description="Canon DSLR camera kit"),
                Equipment(name="Projector", category="Presentation", description="HD meeting-room projector"),
                Equipment(name="Laptop", category="Computer", description="Development laptop"),
                Equipment(name="Tripod", category="Camera", description="Adjustable camera tripod"),
                Equipment(name="Microphone", category="Audio", description="USB condenser microphone"),
            ])
            db.commit()
