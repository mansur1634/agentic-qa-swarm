"""Device matrix built on Playwright's built-in device descriptors.

These are emulations (viewport, user agent, touch, pixel ratio) running on the
Chromium engine. They are NOT real devices: no Safari/WebKit rendering, no
real touch hardware, no OS-level quirks.
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Device:
    name: str
    kind: str  # mobile | tablet | desktop
    note: str = ""


DEFAULT_MATRIX: tuple[Device, ...] = (
    Device("iPhone 15", "mobile", "Playwright descriptor, 393x659 viewport, touch"),
    Device("Pixel 7", "mobile", "Playwright descriptor, 412x839 viewport, touch"),
    Device("iPad Pro 11", "tablet", "Playwright descriptor, 834x1194 viewport, touch"),
    Device("Desktop 1440x900", "desktop", "Chromium, custom viewport"),
    Device("Desktop 1280x720", "desktop", "Chromium, custom viewport"),
)


def matrix_names() -> list[str]:
    return [d.name for d in DEFAULT_MATRIX]


def resolve_devices(spec: str | None) -> list[str]:
    """'all' / None -> full matrix; otherwise a comma-separated list of names.

    Any name in Playwright's descriptor registry, or a string like
    'Desktop 1920x1080', is accepted and validated at run time.
    """
    if not spec or spec.strip().lower() == "all":
        return matrix_names()
    names = [s.strip() for s in spec.split(",") if s.strip()]
    if not names:
        raise ValueError("empty device list")
    return names
