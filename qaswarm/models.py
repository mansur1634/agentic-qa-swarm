"""Data models shared across modules."""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Optional

FINDING_TYPES = (
    "step_failure",
    "console_error",
    "page_error",
    "request_failed",
    "http_error",
    "a11y_img_alt",
    "a11y_input_label",
    "a11y_button_name",
    "layout_overflow",
    "tap_target",
)


@dataclass
class Finding:
    type: str
    url: str
    device: str
    agent: str
    plan: str
    step_index: int
    message: str
    repro_steps: list = field(default_factory=list)
    evidence: Optional[str] = None

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: dict) -> "Finding":
        return cls(
            type=d["type"], url=d["url"], device=d["device"], agent=d["agent"],
            plan=d["plan"], step_index=d.get("step_index", 0), message=d["message"],
            repro_steps=d.get("repro_steps", []), evidence=d.get("evidence"),
        )
