import os
import pandas as pd
import pyodbc

SERVER_NAME = "DESKTOP-JM9UPE6\SQLEXPRESS05"
OUTPUT_PATH = os.path.join(os.path.dirname(__file__), "dwh_sales_dataset.csv")

def load_from_mssql() -> pd.DataFrame:
    drivers = [d for d in pyodbc.drivers() if "SQL Server" in d]
    driver = drivers[-1] if drivers else "ODBC Driver 17 for SQL Server"
    servers_to_try = [SERVER_NAME, "localhost", r".\SQLEXPRESS", "(local)", r"(localdb)\MSSQLLocalDB"]

    for srv in dict.fromkeys(servers_to_try):
        conn_str = (
            f"DRIVER={{{driver}}};"
            f"SERVER={srv};"
            "DATABASE=TruckPartsDWH;"
            "Trusted_Connection=yes;"
            "TrustServerCertificate=yes;"
        )
        try:
            with pyodbc.connect(conn_str, timeout=3) as conn:
                df = pd.read_sql("SELECT * FROM vw_SalesMLDataset", conn)
                df.to_csv(OUTPUT_PATH, index=False, encoding="utf-8-sig")
                print(f"[OK] Підключено до MS SQL Server ({srv}).")
                print(f"[OK] Вивантажено {len(df)} записів зі сховища TruckPartsDWH -> {OUTPUT_PATH}")
                return df
        except Exception:
            continue

    raise ConnectionError(
        "Не вдалося підключитися до MS SQL Server. "
        "Скопіюй точну назву сервера з вікна підключення SSMS і встав у змінну SERVER_NAME у файлі prepare_data.py."
    )

if __name__ == "__main__":
    load_from_mssql()