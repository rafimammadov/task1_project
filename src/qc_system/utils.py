from __future__ import annotations
from dataclasses import dataclass
from typing import List
import re

@dataclass
class Segment:
    speaker: str
    text: str
    start_time: float | None = None
    end_time: float | None = None

def normalize_text(s: str) -> str:
    s = s or ""
    s = s.replace("\u00a0", " ")
    s = re.sub(r"\s+", " ", s).strip()
    return s

def is_operator(speaker: str) -> bool:
    if not speaker:
        return False
    sp = speaker.strip().lower()
    return sp in {"operator", "agent", "operatoru", "operator:", "operator ", "müştəri xidməti"} or "operator" in sp or "agent" in sp

def format_snippet(seg: Segment) -> str:
    st = 0.0 if seg.start_time is None else float(seg.start_time)
    et = st if seg.end_time is None else float(seg.end_time)
    return f"[{st:.1f}-{et:.1f}] {seg.speaker}: {seg.text}"

def flatten_transcript(segments: List[Segment], limit_chars: int = 6000) -> str:
    parts: List[str] = []
    total = 0
    for seg in segments:
        line = f"{seg.speaker}: {seg.text}"
        if total + len(line) + 1 > limit_chars:
            break
        parts.append(line)
        total += len(line) + 1
    return "\n".join(parts)
