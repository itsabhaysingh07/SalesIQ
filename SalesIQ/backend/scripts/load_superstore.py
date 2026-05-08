from __future__ import annotations

import re
from pathlib import Path

import mysql.connector
import pandas as pd
from sqlalchemy import Engine, create_engine, text

from backend.app.config import settings


ROOT = Path(__file__).resolve().parents[2]  # SalesIQ/
CSV_PATH = ROOT / "data" / "superstore.csv"
SCHEMA_SQL_PATH = ROOT / "sql" / "schema.sql"


def _clean_columns(df: pd.DataFrame) -> pd.DataFrame:
    def norm(c: str) -> str:
        c = c.strip().lower()
        c = re.sub(r"[^a-z0-9]+", "_", c)
        c = re.sub(r"_+", "_", c).strip("_")
        return c

    df = df.copy()
    df.columns = [norm(c) for c in df.columns]
    return df


def _require_columns(df: pd.DataFrame, cols: list[str]) -> None:
    missing = [c for c in cols if c not in df.columns]
    if missing:
        raise RuntimeError(
            "superstore.csv is missing expected columns: "
            + ", ".join(missing)
            + ". Update the CSV or adjust the loader mapping."
        )


def _ensure_database() -> None:
    conn = mysql.connector.connect(
        host=settings.mysql_host,
        port=settings.mysql_port,
        user=settings.mysql_user,
        password=settings.mysql_password,
    )
    try:
        cur = conn.cursor()
        cur.execute(
            f"CREATE DATABASE IF NOT EXISTS `{settings.mysql_database}` "
            "CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci"
        )
        conn.commit()
    finally:
        conn.close()


def _engine() -> Engine:
    return create_engine(settings.sqlalchemy_url, pool_pre_ping=True, pool_recycle=3600)


def _split_sql(sql_text: str) -> list[str]:
    # Simple, safe-ish splitter for our schema files (no stored procedures).
    sql_text = re.sub(r"(?m)^--.*$", "", sql_text)  # remove line comments
    parts = [p.strip() for p in sql_text.split(";")]
    return [p for p in parts if p]


def _apply_schema(engine: Engine) -> None:
    sql_text = SCHEMA_SQL_PATH.read_text(encoding="utf-8")
    stmts = _split_sql(sql_text)
    with engine.begin() as conn:
        for s in stmts:
            conn.execute(text(s))


def _build_dim_date(dates: pd.Series) -> pd.DataFrame:
    dt = pd.to_datetime(dates, errors="coerce").dropna().dt.date
    unique = pd.Series(dt.unique()).sort_values()
    d = pd.DataFrame({"dt": unique})
    d["date_id"] = d["dt"].apply(lambda x: int(x.strftime("%Y%m%d")))
    d["year"] = d["dt"].apply(lambda x: x.year)
    d["month"] = d["dt"].apply(lambda x: x.month)
    d["quarter"] = d["dt"].apply(lambda x: (x.month - 1) // 3 + 1)
    d["month_name"] = d["dt"].apply(lambda x: x.strftime("%b"))
    d["month_start"] = d["dt"].apply(lambda x: x.replace(day=1))
    d["week_of_year"] = d["dt"].apply(lambda x: int(x.strftime("%U")))
    d["day_of_month"] = d["dt"].apply(lambda x: x.day)
    d["day_name"] = d["dt"].apply(lambda x: x.strftime("%a"))
    d["is_weekend"] = d["dt"].apply(lambda x: 1 if x.weekday() >= 5 else 0)
    return d[
        [
            "date_id",
            "dt",
            "year",
            "quarter",
            "month",
            "month_name",
            "month_start",
            "week_of_year",
            "day_of_month",
            "day_name",
            "is_weekend",
        ]
    ]


def _bulk_insert_ignore(engine: Engine, table: str, columns: list[str], rows: list[tuple]) -> None:
    if not rows:
        return
    placeholders = ", ".join(["%s"] * len(columns))
    cols = ", ".join([f"`{c}`" for c in columns])
    sql = f"INSERT IGNORE INTO `{table}` ({cols}) VALUES ({placeholders})"
    raw = engine.raw_connection()
    try:
        cur = raw.cursor()
        cur.executemany(sql, rows)
        raw.commit()
    finally:
        raw.close()


def _fetch_map(engine: Engine, table: str, key_col: str, id_col: str) -> dict:
    with engine.connect() as conn:
        rows = conn.execute(text(f"SELECT `{id_col}`, `{key_col}` FROM `{table}`")).fetchall()
    return {r[1]: int(r[0]) for r in rows}


def _fetch_geo_map(engine: Engine) -> dict[tuple[str, str | None, str | None], int]:
    with engine.connect() as conn:
        rows = conn.execute(text("SELECT geo_id, region, state, city FROM dim_geo")).fetchall()
    return {(r[1], r[2], r[3]): int(r[0]) for r in rows}


def main() -> None:
    if not CSV_PATH.exists():
        raise RuntimeError(f"Missing dataset. Put your CSV at: {CSV_PATH}")

    _ensure_database()
    engine = _engine()
    _apply_schema(engine)

    df = pd.read_csv(CSV_PATH, encoding_errors="ignore")
    df = _clean_columns(df)

    _require_columns(
        df,
        [
            "order_date",
            "sales",
            "profit",
            "customer_name",
            "region",
            "category",
            "sub_category",
            "segment",
            "discount",
            "quantity",
            "ship_mode",
            "state",
            "city",
            "product_name",
        ],
    )

    # Optional column in some variants
    if "order_id" not in df.columns:
        # Derive a stable-ish order id: customer + order_date + city (best effort)
        df["order_id"] = (
            df["customer_name"].astype(str).fillna("")
            + "|"
            + df["order_date"].astype(str).fillna("")
            + "|"
            + df.get("city", "").astype(str).fillna("")
        )

    # Cleaning
    df["order_date"] = pd.to_datetime(df["order_date"], errors="coerce")
    if "ship_date" in df.columns:
        df["ship_date"] = pd.to_datetime(df["ship_date"], errors="coerce")
    else:
        df["ship_date"] = pd.NaT

    for c in ["sales", "profit", "discount", "quantity"]:
        df[c] = pd.to_numeric(df[c], errors="coerce").fillna(0)

    for c in [
        "customer_name",
        "region",
        "category",
        "sub_category",
        "segment",
        "ship_mode",
        "state",
        "city",
        "product_name",
    ]:
        df[c] = df[c].astype(str).replace({"nan": None}).where(df[c].notna(), None)
        df[c] = df[c].apply(lambda x: x.strip() if isinstance(x, str) else x)

    df = df[df["order_date"].notna()].copy()

    # dim_date
    dim_date = _build_dim_date(pd.concat([df["order_date"], df["ship_date"]], ignore_index=True))
    _bulk_insert_ignore(
        engine,
        "dim_date",
        list(dim_date.columns),
        [tuple(x) for x in dim_date.itertuples(index=False, name=None)],
    )

    # Other dims (bulk insert ignore then map)
    _bulk_insert_ignore(
        engine,
        "dim_customer",
        ["customer_name"],
        [(x,) for x in sorted(set(df["customer_name"].dropna().tolist()))],
    )
    _bulk_insert_ignore(
        engine,
        "dim_segment",
        ["segment"],
        [(x,) for x in sorted(set(df["segment"].dropna().tolist()))],
    )
    _bulk_insert_ignore(
        engine,
        "dim_ship_mode",
        ["ship_mode"],
        [(x,) for x in sorted(set(df["ship_mode"].dropna().tolist()))],
    )
    _bulk_insert_ignore(
        engine,
        "dim_product",
        ["product_name", "category", "sub_category"],
        [
            (r.product_name, r.category, r.sub_category)
            for r in df[["product_name", "category", "sub_category"]]
            .dropna()
            .drop_duplicates()
            .itertuples(index=False)
        ],
    )
    _bulk_insert_ignore(
        engine,
        "dim_geo",
        ["region", "state", "city"],
        [
            (r.region, r.state, r.city)
            for r in df[["region", "state", "city"]].drop_duplicates().itertuples(index=False)
        ],
    )

    customer_map = _fetch_map(engine, "dim_customer", "customer_name", "customer_id")
    segment_map = _fetch_map(engine, "dim_segment", "segment", "segment_id")
    ship_mode_map = _fetch_map(engine, "dim_ship_mode", "ship_mode", "ship_mode_id")
    product_map = {}
    with engine.connect() as conn:
        rows = conn.execute(
            text("SELECT product_id, product_name, category, sub_category FROM dim_product")
        ).fetchall()
    for pid, pn, cat, sub in rows:
        product_map[(pn, cat, sub)] = int(pid)
    geo_map = _fetch_geo_map(engine)

    # Prepare facts
    def date_id(ts) -> int | None:
        if pd.isna(ts) or ts is None:
            return None
        d = pd.to_datetime(ts).date()
        return int(d.strftime("%Y%m%d"))

    fact_rows: list[tuple] = []
    for r in df.itertuples(index=False):
        od_id = date_id(r.order_date)
        sd_id = date_id(r.ship_date) if hasattr(r, "ship_date") else None
        cust_id = customer_map.get(r.customer_name)
        seg_id = segment_map.get(r.segment)
        ship_id = ship_mode_map.get(r.ship_mode)
        prod_id = product_map.get((r.product_name, r.category, r.sub_category))
        geo_id = geo_map.get((r.region, r.state, r.city))

        if not (od_id and cust_id and prod_id and geo_id):
            continue

        fact_rows.append(
            (
                str(r.order_id),
                od_id,
                sd_id,
                cust_id,
                prod_id,
                geo_id,
                ship_id,
                seg_id,
                int(r.quantity),
                float(r.discount),
                float(r.sales),
                float(r.profit),
            )
        )

    # Insert facts in chunks
    insert_sql = """
        INSERT INTO fact_orders
          (order_id, order_date_id, ship_date_id, customer_id, product_id, geo_id, ship_mode_id, segment_id,
           quantity, discount, sales, profit)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
    """
    raw = engine.raw_connection()
    try:
        cur = raw.cursor()
        chunk = 20_000
        for i in range(0, len(fact_rows), chunk):
            cur.executemany(insert_sql, fact_rows[i : i + chunk])
            raw.commit()
    finally:
        raw.close()

    print(f"Loaded rows into fact_orders: {len(fact_rows)}")


if __name__ == "__main__":
    main()

