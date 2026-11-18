# Formatos do JSON que o servidor web devolve ao celular.

from pydantic import BaseModel

from .judge import Verdict
from .signals import Signals


class QuestionOut(BaseModel):
    concept: str
    snippet: str
    snippet_html: str
    snippet_css: str
    text: str
    text_html: str


class FollowUpOut(BaseModel):
    follow_up: str
    follow_up_html: str
    seconds: float


class SignalsOut(BaseModel):
    rerecords: int
    no_speech: int
    reaction_seconds: float
    left_page: int
    source: str
    longest_pause: float
    alerts: list[str]

    @classmethod
    def of(cls, s: Signals) -> "SignalsOut":
        return cls(
            rerecords=s.rerecords,
            no_speech=s.no_speech,
            reaction_seconds=s.reaction_seconds,
            left_page=s.left_page,
            source=s.source,
            longest_pause=s.longest_pause,
            alerts=s.alerts,
        )


class AnswerOut(BaseModel):
    heard: str
    label: str
    probabilities: dict[str, float]
    confidence: float
    needs_teacher_review: bool
    points: float | None
    seconds: float
    signals: SignalsOut

    @classmethod
    def of(
        cls,
        heard: str,
        verdict: Verdict,
        signals: Signals,
        points: float | None,
        seconds: float,
    ) -> "AnswerOut":
        return cls(
            heard=heard,
            label=verdict.label,
            probabilities=verdict.probabilities,
            confidence=verdict.confidence,
            needs_teacher_review=verdict.needs_teacher_review,
            points=points,
            seconds=seconds,
            signals=SignalsOut.of(signals),
        )
