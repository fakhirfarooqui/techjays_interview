from fastapi import FastAPI
from app.database import Base, engine
from app.routes.forecast_routes import router as forecast_router
from app.models.restaurant import Restaurant
from app.models.forecast   import Forecast
from app.models.staff      import StaffRequirement
from app.models.ingredient import Ingredient
from app.models.feedback   import Feedback

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title       = "Restaurant Resource Planning System",
    description = "Self-learning forecaster for covers, staff, and inventory",
    version     = "2.0.0",
)

app.include_router(forecast_router)


@app.get("/")
def home():
    return {
        "message": "Restaurant Forecasting API Running",
        "docs":    "/docs",
    }