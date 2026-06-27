from datetime import datetime

from pydantic import BaseModel


class UserCounts(BaseModel):
    total: int
    admins: int
    regular: int


class RecentPayment(BaseModel):
    payment_id: int
    username: str
    method: str
    amount: float
    currency: str
    status: str
    created_at: datetime


class AdminStatsResponse(BaseModel):
    users: UserCounts
    products: int
    orders: int
    payments_total: int
    by_status: dict[str, int]
    by_method: dict[str, int]
    success_rate: float  # captured / (captured + failed)
    captured_total: dict[str, float]  # currency -> amount (gross revenue)
    refunded_total: dict[str, float]
    recent_payments: list[RecentPayment]
