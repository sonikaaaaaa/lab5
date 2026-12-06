import os
import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder

from prepare_data import OUTPUT_PATH, load_from_mssql

MODEL_PATH = os.path.join(os.path.dirname(__file__), "sales_model.pkl")

FEATURES = [
    "month_num",
    "category",
    "truck_brand",
    "customer_type",
    "region",
    "delivery_method",
    "quantity_sold",
    "unit_price",
    "discount_amount",
]
TARGET = "net_profit"

def train():
    if not os.path.exists(OUTPUT_PATH):
        df = load_from_mssql()
    else:
        df = pd.read_csv(OUTPUT_PATH)

    X = df[FEATURES]
    y = df[TARGET]

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42
    )

    categorical_cols = ["category", "truck_brand", "customer_type", "region", "delivery_method"]
    numeric_cols = ["month_num", "quantity_sold", "unit_price", "discount_amount"]

    preprocessor = ColumnTransformer(
        transformers=[
            ("cat", OneHotEncoder(handle_unknown="ignore"), categorical_cols),
            ("num", "passthrough", numeric_cols),
        ]
    )

    model = Pipeline(
        steps=[
            ("preprocessor", preprocessor),
            ("regressor", RandomForestRegressor(n_estimators=150, random_state=42)),
        ]
    )

    model.fit(X_train, y_train)
    y_pred = model.predict(X_test)

    mae = mean_absolute_error(y_test, y_pred)
    rmse = np.sqrt(mean_squared_error(y_test, y_pred))
    r2 = r2_score(y_test, y_pred)

    print("=== Результати навчання ML-моделі (прогноз чистого прибутку) ===")
    print(f"R2 Score (точність): {r2:.4f}")
    print(f"MAE (середня похибка): {mae:.2f} грн")
    print(f"RMSE: {rmse:.2f} грн")

    joblib.dump(model, MODEL_PATH)
    print(f"[OK] Модель збережено у файл: {MODEL_PATH}")

if __name__ == "__main__":
    train()