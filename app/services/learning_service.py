import math


class LearningService:

    def calculate_error(self, predicted: float, actual: float) -> float:
        if actual == 0:
            return 0.0
        return round(abs(predicted - actual) / actual, 4)

    def adjust_confidence(self, error: float) -> float:
        return round(max(0.0, 1.0 - error), 2)

    def calculate_metrics(self, predictions: list, actuals: list) -> dict:
        """MAE, RMSE, MAPE – proper ML metrics for the review."""
        if not predictions or len(predictions) != len(actuals):
            return {}

        n   = len(predictions)
        mae = sum(abs(p - a) for p, a in zip(predictions, actuals)) / n

        mse  = sum((p - a) ** 2 for p, a in zip(predictions, actuals)) / n
        rmse = math.sqrt(mse)

        mape_vals = [
            abs(p - a) / a
            for p, a in zip(predictions, actuals)
            if a != 0
        ]
        mape = (sum(mape_vals) / len(mape_vals) * 100) if mape_vals else 0.0

        return {
            "mae":        round(mae, 2),
            "rmse":       round(rmse, 2),
            "mape":       round(mape, 2),
            "confidence": round(max(0, 1 - mape / 100), 2),
            "n_samples":  n,
        }