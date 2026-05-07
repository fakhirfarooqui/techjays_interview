from sqlalchemy import Column, Integer, Float, Date, String, ForeignKey
from sqlalchemy.orm import relationship
from app.database import Base


class Forecast(Base):
    __tablename__ = "forecasts"

    id                  = Column(Integer, primary_key=True, index=True)
    restaurant_id       = Column(Integer, ForeignKey("restaurants.id"))
    forecast_date       = Column(Date)
    hour                = Column(Integer, default=0)          # 0-23
    predicted_customers = Column(Integer)
    actual_customers    = Column(Integer, nullable=True)
    confidence_score    = Column(Float, default=0.0)
    weather_condition   = Column(String, default="normal")    # sunny/rainy/snow/normal

    restaurant = relationship("Restaurant", back_populates="forecasts")