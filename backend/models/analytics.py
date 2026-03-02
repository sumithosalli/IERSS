from pydantic import BaseModel
from typing import List


class Metric(BaseModel):
    # Matches Admin.jsx metrics[] exactly
    label: str
    value: str
    change: str
    up: bool
    icon: str   # icon name string (frontend maps to lucide icon)
    color: str


class TrendDataset(BaseModel):
    label: str
    data: List[float]


class TrendData(BaseModel):
    labels: List[str]
    datasets: List[TrendDataset]


class SeverityData(BaseModel):
    labels: List[str]
    data: List[float]


class AgeData(BaseModel):
    labels: List[str]
    data: List[float]


class RoutingDataset(BaseModel):
    label: str
    data: List[float]


class RoutingData(BaseModel):
    labels: List[str]
    datasets: List[RoutingDataset]


class HeatmapData(BaseModel):
    rows: List[str]
    cols: List[str]
    values: List[List[int]]


class AnalyticsDashboard(BaseModel):
    metrics: List[Metric]
    trend_data: TrendData
    severity_data: SeverityData
    age_data: AgeData
    routing_data: RoutingData
    heatmap: HeatmapData
