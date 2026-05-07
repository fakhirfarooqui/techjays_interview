import os
import joblib
import numpy as np
import pandas as pd
from dotenv import load_dotenv
from sklearn.ensemble import GradientBoostingRegressor
from sklearn.preprocessing import LabelEncoder

load_dotenv()

MODEL_PATH = os.getenv("MODEL_PATH", "data/model.pkl")

WEATHER_MAP = {"sunny": 0, "normal": 1, "rainy": 2, "snow": 3}

# rough hourly weight – lunch and dinner peaks look realistic
HOUR_WEIGHTS = {
    0: 0.0,  1: 0.0,  2: 0.0,  3: 0.0,  4: 0.0,
    5: 0.0,  6: 0.01, 7: 0.02, 8: 0.03, 9: 0.04,
    10: 0.05, 11: 0.08, 12: 0.12, 13: 0.12, 14: 0.07,
    15: 0.05, 16: 0.04, 17: 0.07, 18: 0.10, 19: 0.10,
    20: 0.07, 21: 0.03, 22: 0.01, 23: 0.0,
}


class ForecastingService:

    def __init__(self):
        self.model = None
        self._feedback_X = []
        self._feedback_y = []
        self._load_model()

    # -- private helpers ---------------------------------------------------

    def _build_features(self, day_of_week, temperature, is_holiday,
                        promotion, weather, hour=12):
        weather_enc = WEATHER_MAP.get(weather, 1)
        return [[day_of_week, temperature, is_holiday, promotion,
                 weather_enc, hour]]

    def _load_model(self):
        if os.path.exists(MODEL_PATH):
            self.model = joblib.load(MODEL_PATH)

    def _save_model(self):
        os.makedirs(os.path.dirname(MODEL_PATH), exist_ok=True)
        joblib.dump(self.model, MODEL_PATH)

    # -- public API --------------------------------------------------------

    def train_model(self, csv_path: str):
        df = pd.read_csv(csv_path)

        # weather column is optional in old CSVs – default to 1 (normal)
        if "weather" not in df.columns:
            df["weather"] = "normal"
        if "hour" not in df.columns:
            df["hour"] = 12

        df["weather_enc"] = df["weather"].map(WEATHER_MAP).fillna(1)

        X = df[["day_of_week", "temperature", "is_holiday",
                "promotion", "weather_enc", "hour"]].values
        y = df["customers"].values

        self.model = GradientBoostingRegressor(
            n_estimators=200,
            learning_rate=0.05,
            max_depth=4,
            random_state=42,
        )
        self.model.fit(X, y)
        self._save_model()
        return self.model

    def predict_customers(self, day_of_week, temperature,
                          is_holiday, promotion, weather="normal"):
        if self.model is None:
            raise ValueError("Model not trained yet. POST /forecast/train first.")
        features = self._build_features(
            day_of_week, temperature, is_holiday, promotion, weather
        )
        return max(0, int(self.model.predict(features)[0]))

    def predict_hourly(self, day_of_week, temperature,
                       is_holiday, promotion, weather="normal"):
        """Returns a dict {hour: predicted_covers} for hours 6-23."""
        if self.model is None:
            raise ValueError("Model not trained yet. POST /forecast/train first.")

        hourly = {}
        for hour, weight in HOUR_WEIGHTS.items():
            if weight == 0.0:
                hourly[hour] = 0
                continue
            features = self._build_features(
                day_of_week, temperature, is_holiday, promotion, weather, hour
            )
            raw = max(0, int(self.model.predict(features)[0]))
            # scale by the hourly weight so totals make sense
            hourly[hour] = max(0, int(raw * weight * 8))
        return hourly

    def update_with_feedback(self, day_of_week, temperature,
                             is_holiday, promotion, weather,
                             hour, actual_customers):
        """
        Online learning – add one correction and retrain.
        We keep a growing list of feedback samples so the model
        improves with every manager correction.
        """
        if self.model is None:
            raise ValueError("Train the model first before submitting feedback.")

        weather_enc = WEATHER_MAP.get(weather, 1)
        self._feedback_X.append([day_of_week, temperature, is_holiday,
                                  promotion, weather_enc, hour])
        self._feedback_y.append(actual_customers)

        # need at least a few samples before retraining makes sense
        if len(self._feedback_y) >= 3:
            X = np.array(self._feedback_X)
            y = np.array(self._feedback_y)
            self.model.fit(X, y)
            self._save_model()

        return len(self._feedback_y)

    def confidence_score(self, recent_errors: list) -> float:
        """Average accuracy over last N predictions (1 = perfect)."""
        if not recent_errors:
            return 0.5
        avg_err = sum(recent_errors) / len(recent_errors)
        return round(max(0.0, 1.0 - avg_err), 2)