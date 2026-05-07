from sqlalchemy import Column, Integer, String, Float, DateTime
from sqlalchemy.sql import func
from app.database import Base


class Feedback(Base):
    __tablename__ = "feedbacks"

    id               = Column(Integer, primary_key=True, index=True)
    prediction_type  = Column(String)
    predicted_value  = Column(Float)
    actual_value     = Column(Float)
    correction_reason = Column(String)
    error_rate       = Column(Float)
    created_at       = Column(DateTime(timezone=True), server_default=func.now())