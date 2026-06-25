from __future__ import annotations
from pydantic import BaseModel
from typing import Optional


class Camera(BaseModel):
    id: str
    common_name: str
    lat: float
    lon: float
    available: bool = True
    image_url: str
    disruption_nearby: bool = False


class Disruption(BaseModel):
    id: str
    category: str
    severity: str
    description: str
    lat: Optional[float] = None
    lon: Optional[float] = None
    start_date: Optional[str] = None


class TubeLineStatus(BaseModel):
    id: str
    name: str
    status: str
    color: str  # hex e.g. "#B36305"
