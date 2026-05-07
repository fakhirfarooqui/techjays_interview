from sqlalchemy import Column, Integer, String, Date

from app.database import Base

class StaffRequirement(Base):
    __tablename__ = "staff_requirements"

    id = Column(Integer, primary_key=True, index=True)

    restaurant_id = Column(Integer)

    role = Column(String)

    station = Column(String)

    required_staff = Column(Integer)

    schedule_date = Column(Date)