from __future__ import annotations

from sqlalchemy import BigInteger, Date, DateTime, ForeignKey, Integer, Numeric, String, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.app.db import Base


class DimDate(Base):
    __tablename__ = "dim_date"

    date_id: Mapped[int] = mapped_column(Integer, primary_key=True)  # YYYYMMDD
    dt: Mapped[str] = mapped_column(Date, nullable=False, unique=True)
    year: Mapped[int] = mapped_column(Integer, nullable=False)
    quarter: Mapped[int] = mapped_column(Integer, nullable=False)
    month: Mapped[int] = mapped_column(Integer, nullable=False)
    month_name: Mapped[str] = mapped_column(String(12), nullable=False)
    month_start: Mapped[str] = mapped_column(Date, nullable=False)
    week_of_year: Mapped[int] = mapped_column(Integer, nullable=False)
    day_of_month: Mapped[int] = mapped_column(Integer, nullable=False)
    day_name: Mapped[str] = mapped_column(String(10), nullable=False)
    is_weekend: Mapped[int] = mapped_column(Integer, nullable=False)


class DimCustomer(Base):
    __tablename__ = "dim_customer"
    __table_args__ = (UniqueConstraint("customer_name", name="uq_customer_name"),)

    customer_id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    customer_name: Mapped[str] = mapped_column(String(255), nullable=False)


class DimSegment(Base):
    __tablename__ = "dim_segment"
    __table_args__ = (UniqueConstraint("segment", name="uq_segment"),)

    segment_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    segment: Mapped[str] = mapped_column(String(64), nullable=False)


class DimShipMode(Base):
    __tablename__ = "dim_ship_mode"
    __table_args__ = (UniqueConstraint("ship_mode", name="uq_ship_mode"),)

    ship_mode_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    ship_mode: Mapped[str] = mapped_column(String(64), nullable=False)


class DimGeo(Base):
    __tablename__ = "dim_geo"
    __table_args__ = (UniqueConstraint("region", "state", "city", name="uq_geo_nk"),)

    geo_id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    region: Mapped[str] = mapped_column(String(64), nullable=False)
    state: Mapped[str | None] = mapped_column(String(128), nullable=True)
    city: Mapped[str | None] = mapped_column(String(128), nullable=True)


class DimProduct(Base):
    __tablename__ = "dim_product"
    __table_args__ = (UniqueConstraint("product_name", "category", "sub_category", name="uq_product_nk"),)

    product_id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    product_name: Mapped[str] = mapped_column(String(255), nullable=False)
    category: Mapped[str] = mapped_column(String(64), nullable=False)
    sub_category: Mapped[str] = mapped_column(String(64), nullable=False)


class FactOrder(Base):
    __tablename__ = "fact_orders"

    order_line_id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    order_id: Mapped[str] = mapped_column(String(32), nullable=False)

    order_date_id: Mapped[int] = mapped_column(Integer, ForeignKey("dim_date.date_id"), nullable=False)
    ship_date_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("dim_date.date_id"), nullable=True)

    customer_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("dim_customer.customer_id"), nullable=False)
    product_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("dim_product.product_id"), nullable=False)
    geo_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("dim_geo.geo_id"), nullable=False)
    ship_mode_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("dim_ship_mode.ship_mode_id"), nullable=True)
    segment_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("dim_segment.segment_id"), nullable=True)

    quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    discount: Mapped[float] = mapped_column(Numeric(6, 4), nullable=False)
    sales: Mapped[float] = mapped_column(Numeric(14, 2), nullable=False)
    profit: Mapped[float] = mapped_column(Numeric(14, 2), nullable=False)

    created_at: Mapped[str] = mapped_column(DateTime, server_default=func.current_timestamp(), nullable=False)

    order_date: Mapped[DimDate] = relationship(foreign_keys=[order_date_id])
    ship_date: Mapped[DimDate | None] = relationship(foreign_keys=[ship_date_id])

