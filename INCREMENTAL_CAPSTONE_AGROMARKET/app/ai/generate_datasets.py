"""Generate realistic physics-grounded datasets for Freshness and Demand ML models."""

from pathlib import Path
import numpy as np
import pandas as pd

AI_DIR = Path(__file__).resolve().parent
DATASETS_DIR = AI_DIR / "datasets"
DATASETS_DIR.mkdir(parents=True, exist_ok=True)

PRODUCE_PARAMS = {
    "Tomato": {"base_life": 14.0, "opt_temp": 6.0, "opt_hum": 85.0, "temp_sens": 0.085, "hum_sens": 0.015, "base_price": 40.0, "base_demand": 180.0},
    "Potato": {"base_life": 45.0, "opt_temp": 10.0, "opt_hum": 80.0, "temp_sens": 0.045, "hum_sens": 0.010, "base_price": 28.0, "base_demand": 260.0},
    "Onion":  {"base_life": 50.0, "opt_temp": 10.0, "opt_hum": 65.0, "temp_sens": 0.040, "hum_sens": 0.012, "base_price": 32.0, "base_demand": 240.0},
    "Apple":  {"base_life": 38.0, "opt_temp": 2.0, "opt_hum": 90.0, "temp_sens": 0.060, "hum_sens": 0.013, "base_price": 120.0, "base_demand": 140.0},
    "Banana": {"base_life": 11.0, "opt_temp": 14.0, "opt_hum": 88.0, "temp_sens": 0.095, "hum_sens": 0.014, "base_price": 48.0, "base_demand": 210.0},
    "Carrot": {"base_life": 28.0, "opt_temp": 3.0, "opt_hum": 92.0, "temp_sens": 0.065, "hum_sens": 0.014, "base_price": 42.0, "base_demand": 150.0},
}


def generate_freshness_dataset(n_per_type: int = 200, seed: int = 42) -> pd.DataFrame:
    """Create 1,200 rows obeying monotonic shelf-life decay under age and thermal stress."""
    rng = np.random.default_rng(seed)
    rows = []

    for ptype, p in PRODUCE_PARAMS.items():
        for _ in range(n_per_type):
            max_age = int(p["base_life"] * 1.15)
            age = int(rng.integers(0, max_age + 1))
            temp = float(np.round(rng.uniform(max(0.0, p["opt_temp"] - 3.0), p["opt_temp"] + 26.0), 1))
            hum = float(np.round(rng.uniform(35.0, 98.0), 1))
            init_q = float(np.round(rng.uniform(3.0, 10.0), 1))

            # Thermal abuse & humidity deviation accelerate decay rate
            temp_excess = max(0.0, temp - p["opt_temp"])
            hum_dev = abs(hum - p["opt_hum"])
            decay_rate = 1.0 + p["temp_sens"] * temp_excess + p["hum_sens"] * hum_dev

            effective_life = p["base_life"] * (0.55 + 0.055 * init_q)
            remaining = (effective_life - age * decay_rate) / max(1.0, decay_rate * 0.5 + 0.5)
            remaining += float(rng.normal(0.0, 0.25))
            remaining = float(np.round(max(0.0, remaining), 2))

            label = "Fresh" if remaining > 5.0 else ("Moderate" if remaining >= 2.0 else "Low")
            rows.append({
                "produce_type": ptype,
                "harvest_age_days": age,
                "storage_temperature": temp,
                "humidity": hum,
                "initial_quality": init_q,
                "remaining_shelf_life_days": remaining,
                "freshness_label": label,
            })

    df = pd.DataFrame(rows)
    out = DATASETS_DIR / "freshness_dataset.csv"
    df.to_csv(out, index=False)
    print(f"Generated {len(df)} freshness rows -> {out}")
    return df


def generate_demand_dataset(n_per_type: int = 120, seed: int = 99) -> pd.DataFrame:
    """Create 720 rows capturing price elasticity, seasonality, and weekday demand effects."""
    rng = np.random.default_rng(seed)
    rows = []

    for ptype, p in PRODUCE_PARAMS.items():
        for _ in range(n_per_type):
            month = int(rng.integers(1, 13))
            day_of_week = int(rng.integers(0, 7))
            price_ratio = float(np.round(rng.uniform(0.70, 1.35), 2))
            unit_price = float(np.round(p["base_price"] * price_ratio, 2))
            avg_freshness_score = float(np.round(rng.uniform(1.0, 10.0), 1))
            rainfall_mm = float(np.round(rng.exponential(8.0), 1))

            # Price elasticity (~ -1.15), weekend lift, seasonal wave, freshness pull
            seasonal = 1.0 + 0.18 * np.sin(2.0 * np.pi * (month - 2) / 12.0)
            weekend_lift = 1.18 if day_of_week in (5, 6) else 1.0
            elasticity = price_ratio ** (-1.15)
            freshness_factor = 0.78 + 0.032 * avg_freshness_score
            weather_factor = max(0.85, 1.0 - 0.004 * rainfall_mm)

            demand = p["base_demand"] * seasonal * weekend_lift * elasticity * freshness_factor * weather_factor
            demand += float(rng.normal(0.0, p["base_demand"] * 0.05))
            demand = float(np.round(max(10.0, demand), 1))

            rows.append({
                "produce_type": ptype,
                "month": month,
                "day_of_week": day_of_week,
                "unit_price": unit_price,
                "base_price": p["base_price"],
                "avg_freshness_score": avg_freshness_score,
                "rainfall_mm": rainfall_mm,
                "demand_7d_kg": demand,
            })

    df = pd.DataFrame(rows)
    out = DATASETS_DIR / "demand_dataset.csv"
    df.to_csv(out, index=False)
    print(f"Generated {len(df)} demand rows -> {out}")
    return df


if __name__ == "__main__":
    generate_freshness_dataset()
    generate_demand_dataset()
