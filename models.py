from decimal import Decimal
from enum import StrEnum

from sqlalchemy import String, Numeric, Enum
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class Category(StrEnum):
    tea = "tea"
    snacks = "snacks"
    desserts = "desserts"
    appetizers = "appetizers"
    drinks = "drinks"


class MenuItem(Base):
    __tablename__ = "menu_items"

    id: Mapped[int] = mapped_column(primary_key=True)

    name: Mapped[str] = mapped_column(
        String(100), nullable=False, unique=True
    )

    description: Mapped[str | None] = mapped_column(
        String(1000), nullable=True
    )

    price: Mapped[Decimal] = mapped_column(
        Numeric(10, 2), nullable=False
    )

    category: Mapped[Category] = mapped_column(
        Enum(Category, name="menu_category"),
        nullable=False
    )

    is_available: Mapped[bool] = mapped_column(
        nullable=False, default=True
    )