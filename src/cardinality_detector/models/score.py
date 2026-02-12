"""Health score models."""

from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, Field


class Grade(str, Enum):
    A = "A"
    B = "B"
    C = "C"
    D = "D"
    F = "F"


class ScoreDeduction(BaseModel):
    """A deduction from the health score."""

    reason: str
    points: float = Field(ge=0)
    detail: str = ""


class ScoreBonus(BaseModel):
    """A bonus added to the health score."""

    reason: str
    points: float = Field(ge=0)
    detail: str = ""


class HealthScore(BaseModel):
    """Health score for a TSDB backend (0-100)."""

    score: float = Field(ge=0, le=100, default=100.0)
    grade: Grade = Grade.A
    deductions: list[ScoreDeduction] = Field(default_factory=list)
    bonuses: list[ScoreBonus] = Field(default_factory=list)
    summary: str = ""

    def compute(self) -> "HealthScore":
        """Recompute score from deductions and bonuses."""
        total = 100.0
        for d in self.deductions:
            total -= d.points
        for b in self.bonuses:
            total += b.points
        self.score = max(0.0, min(100.0, total))
        self.grade = self._score_to_grade(self.score)
        return self

    @staticmethod
    def _score_to_grade(score: float) -> Grade:
        if score >= 90:
            return Grade.A
        if score >= 75:
            return Grade.B
        if score >= 60:
            return Grade.C
        if score >= 40:
            return Grade.D
        return Grade.F
