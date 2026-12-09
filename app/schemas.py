'''Response models.

Field names stay camelCase on purpose: that is the wire format the existing
JavaScript clients already consume.
'''

from pydantic import BaseModel


class ErrorResponse(BaseModel):
    error: str


class ShortenResponse(BaseModel):
    shortCode: str
    shortUrl: str


class DailyClicks(BaseModel):
    date: str
    clicks: int


class ReferrerClicks(BaseModel):
    referrer: str
    clicks: int


class StatsResponse(BaseModel):
    shortCode: str
    longUrl: str
    createdAt: str
    totalClicks: int
    clicksPerDay: list[DailyClicks]
    topReferrers: list[ReferrerClicks]
