"""
Run once:  python data/generate_data.py
Creates data/restaurant_data.csv with ~1 700 rows (100 days x 17 hours).
"""
import random
import csv
import os

random.seed(42)
os.makedirs("data", exist_ok=True)

WEATHER_OPTIONS = ["sunny", "normal", "rainy", "snow"]
WEATHER_EFFECT  = {"sunny": 1.15, "normal": 1.0, "rainy": 0.80, "snow": 0.60}

# hours the restaurant is open
OPEN_HOURS = list(range(7, 24))

# rough base customers per hour – peaks at lunch and dinner
HOUR_BASE = {
    7: 5, 8: 10, 9: 12, 10: 15, 11: 30,
    12: 60, 13: 65, 14: 40, 15: 25, 16: 20,
    17: 35, 18: 70, 19: 80, 20: 65, 21: 40,
    22: 20, 23: 10,
}

rows = []

for day_num in range(100):
    day_of_week = day_num % 7          # 0=Mon … 6=Sun
    is_weekend  = 1 if day_of_week >= 5 else 0
    is_holiday  = 1 if random.random() < 0.05 else 0
    promotion   = 1 if random.random() < 0.20 else 0
    temperature = round(random.uniform(15, 40), 1)
    weather     = random.choice(WEATHER_OPTIONS)
    w_factor    = WEATHER_EFFECT[weather]

    for hour in OPEN_HOURS:
        base       = HOUR_BASE[hour]
        weekend_up = 1.30 if is_weekend else 1.0
        holiday_up = 1.50 if is_holiday else 1.0
        promo_up   = 1.20 if promotion  else 1.0
        noise      = random.uniform(0.85, 1.15)

        customers = max(
            0,
            int(base * w_factor * weekend_up * holiday_up * promo_up * noise)
        )

        rows.append({
            "day_of_week": day_of_week,
            "temperature": temperature,
            "is_holiday":  is_holiday,
            "promotion":   promotion,
            "weather":     weather,
            "hour":        hour,
            "customers":   customers,
        })

out_path = "data/restaurant_data.csv"
with open(out_path, "w", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=rows[0].keys())
    writer.writeheader()
    writer.writerows(rows)

print(f"Generated {len(rows)} rows  ?  {out_path}")