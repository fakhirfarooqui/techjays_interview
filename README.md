# Restaurant Resource Planning System — Self-Learning Forecaster

A FastAPI backend that predicts **hourly customer covers**, **staff requirements by role and station**,
and **ingredient order quantities** for any upcoming day. The system accepts manager corrections and
retrains itself automatically — predictions improve over time without manual intervention.

---

## What This System Does

A restaurant loses money two ways — over-resourcing (too much food, too many staff) and
under-resourcing (understaffed shifts, angry customers). This system solves both by predicting
three things for any upcoming day:

1. **How many customers to expect** — broken down hour by hour (not just a daily total)
2. **How many staff to schedule** — by role (waiters, chefs, cleaners) AND by station (bar, kitchen, patio, main floor)
3. **How much of each ingredient to order** — accounting for shelf life and supplier lead times so you never over-order perishables

The hard part: first predictions will not be perfect. Managers submit corrections ("you predicted 120,
we actually got 85 because of rain") and the model retrains itself on the spot. Every correction
makes the next prediction more accurate. This is a feedback loop, not a one-shot model.

---

## Tech Stack

| Layer | Technology |
|---|---|
| API framework | FastAPI |
| ML model | GradientBoostingRegressor (scikit-learn) |
| Model persistence | joblib |
| Database ORM | SQLAlchemy |
| Database | PostgreSQL (or SQLite for local dev) |
| Config | python-dotenv |
| Server | Uvicorn |

---

## Project Structure

```
restaurant_project/
¦
+-- app/
¦   +-- main.py                     # FastAPI app entry point
¦   +-- database.py                 # DB engine + session + Base
¦   ¦
¦   +-- models/
¦   ¦   +-- restaurant.py           # Restaurant table
¦   ¦   +-- forecast.py             # Forecast table (hour + weather_condition)
¦   ¦   +-- staff.py                # StaffRequirement table
¦   ¦   +-- ingredient.py           # Ingredient table (shelf_life, lead_time)
¦   ¦   +-- feedback.py             # Feedback table (full audit trail)
¦   ¦
¦   +-- services/
¦   ¦   +-- forecasting_service.py  # ML model — train, predict daily, predict hourly, retrain on feedback
¦   ¦   +-- staffing_service.py     # Staff by role + station + hourly breakdown
¦   ¦   +-- inventory_service.py    # Order qty with shelf life + lead time logic
¦   ¦   +-- learning_service.py     # MAE / RMSE / MAPE metrics + confidence score
¦   ¦
¦   +-- routes/
¦       +-- forecast_routes.py      # All 7 API endpoints wired to services + DB
¦
+-- data/
¦   +-- generate_data.py            # Generates 1700 realistic training rows
¦   +-- restaurant_data.csv         # Generated training dataset (100 days x 17 hours)
¦   +-- model.pkl                   # Saved trained model (created after first train)
¦
+-- patch1.py                       # Original base project scaffold
+-- patch2.py                       # All corrections and new features applied on top
+-- .env                            # Environment variables (DB URL, model path)
+-- requirements.txt
+-- README.md
```

---

## Setup — Step by Step

### Step 1 — Clone and create virtual environment

```bash
git clone <your-repo-url>
cd restaurant_project

python -m venv venv

# Windows
venv\Scripts\activate

# Mac / Linux
source venv/bin/activate
```

### Step 2 — Install dependencies

```bash
pip install -r requirements.txt
```

### Step 3 — Configure environment

Create a `.env` file in the root folder:

```env
# PostgreSQL
DATABASE_URL=postgresql://postgres:yourpassword@localhost:5433/restaurant_db
MODEL_PATH=data/model.pkl
```

> **Note:** If you do not have PostgreSQL running, use SQLite instead — no installation needed:
> ```env
> DATABASE_URL=sqlite:///./restaurant.db
> MODEL_PATH=data/model.pkl
> ```

### Step 4 — Generate training dataset

```bash
python data/generate_data.py
```

This creates `data/restaurant_data.csv` with **1700 rows** (100 days × 17 open hours).
Each row contains: day_of_week, temperature, is_holiday, promotion, weather, hour, customers.

### Step 5 — Start the server

```bash
uvicorn app.main:app --reload
```

Server runs at: `http://127.0.0.1:8000`

### Step 6 — Open Swagger UI

```
http://127.0.0.1:8000/docs
```

All 7 endpoints are listed here. You can test every one directly in the browser — no Postman needed.

---

## API Endpoints — Full Reference

### Important: Train the model first before calling any predict endpoint.

---

### 1. Train the Model

```
POST /forecast/train
```

Uploads the CSV and trains a GradientBoostingRegressor. Model is saved to `data/model.pkl`
and automatically loaded on every server restart.

**How to send in Swagger:**
- Click the `/forecast/train` endpoint
- Click "Try it out"
- Click "Choose File" and select `data/restaurant_data.csv`
- Click "Execute"

**Response:**
```json
{
  "message": "Model trained successfully"
}
```

---

### 2. Predict Total Customers for a Day

```
POST /forecast/predict
```

**Request body:**
```json
{
  "day_of_week": 5,
  "temperature": 28.0,
  "is_holiday": 0,
  "promotion": 1,
  "weather": "sunny"
}
```

| Field | Type | Values |
|---|---|---|
| day_of_week | int | 0=Monday, 1=Tuesday, 2=Wednesday, 3=Thursday, 4=Friday, 5=Saturday, 6=Sunday |
| temperature | float | e.g. 18.0 to 42.0 |
| is_holiday | int | 0 = normal day, 1 = public holiday |
| promotion | int | 0 = no promo running, 1 = promo active |
| weather | string | sunny, normal, rainy, snow |

**Response:**
```json
{
  "predicted_customers": 110,
  "weather": "sunny"
}
```

---

### 3. Predict Hourly Covers + Staff Per Hour

```
POST /forecast/predict/hourly
```

This is the core feature. Returns customer predictions AND staff requirements
broken down by every open hour of the day.

**Request body:**
```json
{
  "day_of_week": 5,
  "temperature": 28.0,
  "is_holiday": 0,
  "promotion": 1,
  "weather": "rainy"
}
```

**Response:**
```json
{
  "hourly_covers": {
    "7":  1,
    "8":  4,
    "11": 32,
    "12": 105,
    "13": 111,
    "18": 96,
    "19": 106,
    "20": 60
  },
  "hourly_staff": {
    "12": {
      "total_staff": 10,
      "by_role": {
        "waiters": 5,
        "chefs": 3,
        "cleaners": 2
      },
      "waiters_by_station": {
        "main_floor": 2,
        "bar": 1,
        "patio": 1,
        "private": 1
      }
    },
    "19": {
      "total_staff": 10,
      "by_role": {
        "waiters": 5,
        "chefs": 3,
        "cleaners": 2
      },
      "waiters_by_station": {
        "main_floor": 2,
        "bar": 1,
        "patio": 1,
        "private": 1
      }
    }
  }
}
```

> Hours with 0 predicted customers are omitted from the response automatically.

---

### 4. Staff by Role and Station

```
POST /forecast/staff
```

Given a customer count, returns how many staff are needed per role and
how waiters should be distributed across stations.

**Request body:**
```json
{
  "predicted_customers": 150
}
```

**Response:**
```json
{
  "total_staff": 15,
  "by_role": {
    "waiters": 7,
    "chefs": 5,
    "cleaners": 3
  },
  "waiters_by_station": {
    "main_floor": 3,
    "bar": 1,
    "patio": 2,
    "private": 1
  }
}
```

**Staff ratios used:**
- 1 waiter per 20 customers
- 1 chef per 30 customers
- 1 cleaner per 50 customers

**Station split for waiters:**
- Main floor: 40%
- Patio: 25%
- Bar: 20%
- Private dining: 15%

---

### 5. Inventory Order Quantity

```
POST /forecast/inventory
```

Calculates how much of an ingredient to order. Takes shelf life and supplier
lead time into account so you never over-order perishables that will expire
before you can use them.

**Request body:**
```json
{
  "predicted_customers": 150,
  "avg_consumption": 0.3,
  "current_stock": 20.0,
  "safety_stock": 5.0,
  "shelf_life_days": 3,
  "lead_time_days": 1
}
```

| Field | Description |
|---|---|
| predicted_customers | How many covers expected |
| avg_consumption | Units of this ingredient per customer (e.g. 0.3 kg of chicken per cover) |
| current_stock | How much you already have in the store |
| safety_stock | Buffer stock you always want to keep |
| shelf_life_days | How many days before this ingredient expires (e.g. 3 for fresh fish) |
| lead_time_days | Days until supplier can deliver after you place the order |

**Response:**
```json
{
  "order_quantity": 115.0,
  "daily_need": 45.0,
  "planning_days": 3,
  "max_usable": 135.0,
  "current_stock": 20.0
}
```

> `order_quantity` is capped at `max_usable` so you never order more than
> you can use before the ingredient expires.

---

### 6. Feedback — Manager Correction (Self-Learning)

```
POST /forecast/feedback
```

This is the self-learning endpoint. When a manager submits a correction,
the system saves it to the database as a full audit trail AND retrains
the model with the corrected data point. After 3 or more corrections
the model automatically updates its internal weights.

**Request body:**
```json
{
  "predicted": 120,
  "actual": 85,
  "correction_reason": "heavy rain kept customers away",
  "day_of_week": 2,
  "temperature": 18.0,
  "is_holiday": 0,
  "promotion": 0,
  "weather": "rainy",
  "hour": 19
}
```

| Field | Description |
|---|---|
| predicted | What the model said |
| actual | What really happened |
| correction_reason | Free text — why was it different |
| day_of_week to hour | The conditions of that shift — used to retrain the model |

**Response:**
```json
{
  "error": 0.4118,
  "updated_confidence": 0.59,
  "total_feedback_samples": 3,
  "message": "Model updated with your correction."
}
```

| Field | Description |
|---|---|
| error | How wrong the prediction was (0.0 = perfect, 1.0 = completely wrong) |
| updated_confidence | 1 - error. Higher is better. 0.59 means 59% confident |
| total_feedback_samples | How many corrections have been collected so far |

> Submit at least 3 corrections to trigger a model retrain. Each subsequent
> correction continues improving the model.

---

### 7. Accuracy Metrics

```
POST /forecast/metrics
```

Pass a list of past predictions vs actual values. Returns MAE, RMSE,
MAPE and an overall confidence score so you can track how the model
improves over time.

**Request body:**
```json
{
  "predictions": [120, 95, 110, 140, 88],
  "actuals":     [85,  100, 105, 135, 90]
}
```

**Response:**
```json
{
  "mae": 10.4,
  "rmse": 16.15,
  "mape": 11.37,
  "confidence": 0.89,
  "n_samples": 5
}
```

| Metric | Meaning |
|---|---|
| mae | Mean Absolute Error — average gap between predicted and actual |
| rmse | Root Mean Square Error — penalises large errors more heavily |
| mape | Mean Absolute Percentage Error — 11.37 means off by 11.37% on average |
| confidence | 1 - (mape/100). 0.89 means 89% accurate overall |

---

## Recommended Test Order in Swagger

Run these in sequence to verify everything works end to end:

```
1. POST /forecast/train         ? upload restaurant_data.csv
2. POST /forecast/predict       ? check daily total
3. POST /forecast/predict/hourly ? check hourly breakdown + staff
4. POST /forecast/staff         ? check station split
5. POST /forecast/inventory     ? check order quantity
6. POST /forecast/feedback      ? submit 3 corrections (model retrains)
7. POST /forecast/metrics       ? check accuracy improvement
```

---

## How the Self-Learning Works

```
Manager submits feedback
        ?
Error + confidence calculated
        ?
Correction saved to DB (feedbacks table — full audit trail)
        ?
New data point added to feedback buffer
        ?
If buffer >= 3 samples ? model.fit() called with corrected data
        ?
Updated model saved to data/model.pkl
        ?
Next prediction uses the improved model automatically
```

Every correction shifts the model slightly toward reality. Over weeks of
daily corrections the model converges toward high accuracy for that
specific restaurant's patterns.

---

## Environment Variables

| Variable | Description | Example |
|---|---|---|
| DATABASE_URL | SQLAlchemy connection string | postgresql://postgres:pass@localhost:5433/restaurant_db |
| MODEL_PATH | Where to save/load the trained model | data/model.pkl |

---

## Common Errors and Fixes

| Error | Cause | Fix |
|---|---|---|
| `connection refused port 5432` | Postgres running on different port | Add `:5433` to DATABASE_URL |
| `Model not trained yet` | Called predict before train | Run POST /forecast/train first |
| `Value error on predict` | Missing required field in body | Check all fields are present in request |
| `Module not found` | venv not activated | Run `venv\Scripts\activate` (Windows) |

---

## Dataset Details

Generated by `data/generate_data.py`. Run it once before starting the server.

| Column | Description |
|---|---|
| day_of_week | 0–6 (Monday to Sunday) |
| temperature | 15.0 to 40.0 degrees |
| is_holiday | 0 or 1 |
| promotion | 0 or 1 |
| weather | sunny / normal / rainy / snow |
| hour | 7 to 23 (open hours only) |
| customers | Realistic synthetic cover count with noise |

1700 rows total — 100 days × 17 hours per day. Includes weekend spikes,
holiday uplifts, weather dampening, and random noise to simulate real data.