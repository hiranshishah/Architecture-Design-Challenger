from pydantic import BaseModel
from typing import List
from enum import Enum

class Probability(str, Enum):
    HIGH = "High"
    MEDIUM = "Medium"
    LOW = "Low"

class FailureMode(BaseModel):
    title: str
    description: str
    probability: Probability
    blast_radius: str

class ScalabilityBottleneck(BaseModel):
    component: str
    breaks_at: str
    reason: str
    mitigation: str

class HiddenAssumption(BaseModel):
    assumption: str
    risk_if_wrong: str

class ReviewQuestion(BaseModel):
    question: str
    why_it_matters: str

class ChallengerResponse(BaseModel):
    architecture_summary: str
    hidden_assumptions: List[HiddenAssumption]
    failure_modes: List[FailureMode]
    scalability_bottlenecks: List[ScalabilityBottleneck]
    review_questions: List[ReviewQuestion]
    kill_shot: str
    overall_risk_score: int
    verdict: str