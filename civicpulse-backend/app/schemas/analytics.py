from pydantic import BaseModel


class TrendPointOut(BaseModel):
    date_label: str
    submitted: int
    resolved: int
    critical: int
    avg_sentiment: float


class CategoryBreakdownOut(BaseModel):
    category: str
    count: int
    pct: int
    critical: int
    avg_sentiment: float


class SentimentDistOut(BaseModel):
    positive: int
    neutral: int
    negative: int
    distressed: int
    positive_pct: int
    neutral_pct: int
    negative_pct: int
    distressed_pct: int


class PriorityDistOut(BaseModel):
    critical: int
    high: int
    medium: int
    low: int


class DashboardAnalyticsOut(BaseModel):
    total_grievances: int
    pending_grievances: int
    critical_grievances: int
    resolved_grievances: int
    avg_resolution_hours: float
    resolution_rate_pct: int
    avg_priority_score: int
    avg_sentiment_score: float
    sentiment_distribution: SentimentDistOut
    priority_distribution: PriorityDistOut
    category_breakdown: list[CategoryBreakdownOut]
    daily_trends: list[TrendPointOut]
    weekly_trends: list[TrendPointOut]
    is_demo_data: bool = True


class HeatmapCellOut(BaseModel):
    category: str
    count: int
    max_severity: int


class WardIntelligenceOut(BaseModel):
    ward_id: str
    ward_code: str
    ward_name: str
    zone: str
    total_grievances: int
    pending_grievances: int
    critical_count: int
    avg_sentiment: float
    civic_risk_score: int
    risk_level: str
    risk_breakdown: str
    dominant_category: str
    is_hotspot: bool
    cells: list[HeatmapCellOut]


class EmergingAlertOut(BaseModel):
    id: str
    ward: str
    category: str
    title: str
    spike_percent: int
    report_count: int
    window_label: str
    severity: str
    recommended_action: str


class DuplicateClusterOut(BaseModel):
    cluster_id: str
    ward: str
    category: str
    topic_summary: str
    similarity_pct: float
    grievance_ids: list[str]
    grievance_titles: list[str]
    report_count: int


class HotspotsResponseOut(BaseModel):
    emerging_alerts: list[EmergingAlertOut]
    duplicate_clusters: list[DuplicateClusterOut]
    hotspot_wards: list[str]
