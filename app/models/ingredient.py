from sqlalchemy import Column, Integer, Float, String

from app.database import Base

class Ingredient(Base):
    __tablename__ = "ingredients"

    id = Column(Integer, primary_key=True, index=True)

    name = Column(String)

    current_stock = Column(Float)

    shelf_life_days = Column(Integer)

    supplier_lead_time = Column(Integer)

    avg_daily_usage = Column(Float)