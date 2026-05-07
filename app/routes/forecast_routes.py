from fastapi import APIRouter, UploadFile, File, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session
import shutil, os

from app.database import get_db
from app.models.feedback import Feedback
from app.services.forecasting_service import ForecastingService
from app.services.staffing_service    import StaffingService
from app.services.inventory_service   import InventoryService
from app.services.learning_service    import LearningService

router = APIRouter(prefix="/forecast", tags=["Forecast"])

forecast_svc  = ForecastingService()
staffing_svc  = StaffingService()
inventory_svc = InventoryService()
learning_svc  = LearningService()


# -- request / response schemas --------------------------------------------

class PredictRequest(BaseModel):
    day_of_week:  int   # 0=Mon … 6=Sun
    temperature:  float
    is_holiday:   int   # 0 or 1
    promotion:    int   # 0 or 1
    weather:      str   = "normal"   # sunny / rainy / snow / normal

class InventoryRequest(BaseModel):
    predicted_customers: int
    avg_consumption:     float
    current_stock:       float
    safety_stock:        float
    shelf_life_days:     int   = 7
    lead_time_days:      int   = 1

class FeedbackRequest(BaseModel):
    predicted:         float
    actual:            float
    correction_reason: str   = ""
    # these let the model retrain on the corrected data point
    day_of_week:       int   = 0
    temperature:       float = 25.0
    is_holiday:        int   = 0
    promotion:         int   = 0
    weather:           str   = "normal"
    hour:              int   = 12

class StaffRequest(BaseModel):
    predicted_customers: int

class MetricsRequest(BaseModel):
    predictions: list[float]
    actuals:     list[float]


# -- endpoints -------------------------------------------------------------

@router.post("/train")
async def train(file: UploadFile = File(...)):
    """Upload a CSV and train / retrain the forecasting model."""
    try:
        tmp = f"/tmp/{file.filename}"
        with open(tmp, "wb") as f:
            shutil.copyfileobj(file.file, f)
        forecast_svc.train_model(tmp)
        os.remove(tmp)
        return {"message": "Model trained successfully"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/predict")
def predict(req: PredictRequest):
    """Predict total customers for a day."""
    try:
        total = forecast_svc.predict_customers(
            req.day_of_week, req.temperature,
            req.is_holiday, req.promotion, req.weather,
        )
        return {"predicted_customers": total, "weather": req.weather}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/predict/hourly")
def predict_hourly(req: PredictRequest):
    """Predict customers broken down by hour (the core requirement)."""
    try:
        hourly = forecast_svc.predict_hourly(
            req.day_of_week, req.temperature,
            req.is_holiday, req.promotion, req.weather,
        )
        staff_by_hour = staffing_svc.calculate_hourly_staff(hourly)
        return {
            "hourly_covers": hourly,
            "hourly_staff":  staff_by_hour,
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/staff")
def staff(req: StaffRequest):
    """How many staff per role and per station."""
    try:
        result = staffing_svc.calculate_staff(req.predicted_customers)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/inventory")
def inventory(req: InventoryRequest):
    """How much of an ingredient to order (shelf life + lead time aware)."""
    try:
        result = inventory_svc.calculate_order_quantity(
            req.predicted_customers, req.avg_consumption,
            req.current_stock,       req.safety_stock,
            req.shelf_life_days,     req.lead_time_days,
        )
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/feedback")
def feedback(req: FeedbackRequest, db: Session = Depends(get_db)):
    """
    Manager says: you predicted 120, we got 85 because of rain.
    This saves the correction AND retrains the model on the spot.
    """
    try:
        error      = learning_svc.calculate_error(req.predicted, req.actual)
        confidence = learning_svc.adjust_confidence(error)

        # save to DB so there is a full audit trail
        record = Feedback(
            prediction_type   = "customers",
            predicted_value   = req.predicted,
            actual_value      = req.actual,
            correction_reason = req.correction_reason,
            error_rate        = error,
        )
        db.add(record)
        db.commit()

        # retrain the model with this correction
        n_samples = forecast_svc.update_with_feedback(
            req.day_of_week, req.temperature,
            req.is_holiday,  req.promotion,
            req.weather,     req.hour,
            int(req.actual),
        )

        return {
            "error":            error,
            "updated_confidence": confidence,
            "total_feedback_samples": n_samples,
            "message": "Model updated with your correction.",
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/metrics")
def metrics(req: MetricsRequest):
    """MAE / RMSE / MAPE over a list of predictions vs actuals."""
    try:
        result = learning_svc.calculate_metrics(req.predictions, req.actuals)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))