"""Data loading and preprocessing pipeline for the AgroMarket Freshness ML model."""

from pathlib import Path

import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import OneHotEncoder

AI_DIR = Path(__file__).resolve().parent
DATASET_PATH = AI_DIR / "datasets" / "freshness_dataset.csv"


def load_and_prepare_data(dataset_path: Path = DATASET_PATH):
    """Load freshness CSV and return train/test splits with fitted preprocessor."""
    data = pd.read_csv(dataset_path)

    X = data[
        [
            "produce_type",
            "harvest_age_days",
            "storage_temperature",
            "humidity",
            "initial_quality",
        ]
    ]
    y = data["remaining_shelf_life_days"]

    categorical_features = ["produce_type"]
    numerical_features = [
        "harvest_age_days",
        "storage_temperature",
        "humidity",
        "initial_quality",
    ]

    preprocessor = ColumnTransformer(
        transformers=[
            ("categorical", OneHotEncoder(handle_unknown="ignore"), categorical_features),
            ("numerical", "passthrough", numerical_features),
        ]
    )

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42
    )
    X_train_processed = preprocessor.fit_transform(X_train)
    X_test_processed = preprocessor.transform(X_test)

    return X_train_processed, X_test_processed, y_train, y_test, preprocessor, len(data)
