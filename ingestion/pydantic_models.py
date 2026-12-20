"""Define and validate the fields of a Seattle fleet equipment record."""
from pydantic import BaseModel, Field
from datetime import datetime
from decimal import Decimal


class Fleet(BaseModel):
    equipid: str = Field(pattern=r"\S")
    license: str | None = None
    year: int | None = None
    make: str | None = None
    model: str | None = None
    descrip: str | None = None
    dept: str | None = None
    inservicedate: datetime | None = None
    estimated_replacement_year: int | None = None
    equipment_type: str | None = None
    inservicecost: Decimal | None = None
    asset_weight_category: str | None = None
    system_group: str | None = None
    fuel_type: str | None = None
