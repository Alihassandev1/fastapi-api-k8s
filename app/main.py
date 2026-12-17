import os
from decimal import Decimal
from typing import Any

import psycopg
from fastapi import FastAPI, HTTPException, status
from pydantic import BaseModel, Field
from psycopg.rows import dict_row

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://app:app_password@db:5432/appdb",
)

app = FastAPI(
    title="FastAPI PostgreSQL Inventory API",
    description="Demo API with independent liveness and database readiness checks.",
    version="1.0.0",
)


class ItemCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    description: str | None = None
    price: float = Field(ge=0)
    quantity: int = Field(ge=0)


def get_connection():
    return psycopg.connect(DATABASE_URL, row_factory=dict_row, connect_timeout=3)


def serialize_item(row: dict[str, Any]) -> dict[str, Any]:
    # psycopg returns PostgreSQL NUMERIC values as Decimal; convert for JSON output.
    item = dict(row)
    if isinstance(item.get("price"), Decimal):
        item["price"] = float(item["price"])
    return item


@app.get("/health", tags=["health"])
def health():
    """Liveness: confirms the API process can respond; no database dependency."""
    return {"status": "healthy"}


@app.get("/ready", tags=["health"])
def ready():
    """Readiness: confirms the API can reach its PostgreSQL dependency."""
    try:
        with get_connection() as conn:
            conn.execute("SELECT 1")
        return {"status": "ready", "database": "reachable"}
    except psycopg.Error as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database is unavailable",
        ) from exc


@app.get("/items", tags=["items"])
def list_items():
    try:
        with get_connection() as conn:
            rows = conn.execute(
                """
                SELECT id, name, description, price, quantity, created_at
                FROM items
                ORDER BY id
                """
            ).fetchall()
        return [serialize_item(row) for row in rows]
    except psycopg.Error as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Could not retrieve items from database",
        ) from exc


@app.post("/items", status_code=status.HTTP_201_CREATED, tags=["items"])
def create_item(item: ItemCreate):
    try:
        with get_connection() as conn:
            row = conn.execute(
                """
                INSERT INTO items (name, description, price, quantity)
                VALUES (%s, %s, %s, %s)
                RETURNING id, name, description, price, quantity, created_at
                """,
                (item.name, item.description, item.price, item.quantity),
            ).fetchone()
        return serialize_item(row)
    except psycopg.Error as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Could not create item in database",
        ) from exc
