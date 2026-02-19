from __future__ import annotations
from typing import Any, Dict, List
from .utils import Segment, normalize_text

def parse_input(payload: Dict[str, Any]) -> tuple[str, List[Segment]]:
    """
    Expected input:
      {"call_id": "...", "segments": [{"speaker": "...", "text": "...", "start_time": 0.0, "end_time": 1.2}, ...]}
    """
    call_id = str(payload.get("call_id", payload.get("conversation_id", "unknown")))
    raw_segments = payload.get("segments", [])
    segments: List[Segment] = []

    if not isinstance(raw_segments, list):
        raw_segments = []

    for s in raw_segments:
        if not isinstance(s, dict):
            continue
        speaker = normalize_text(str(s.get("speaker", ""))) or "Unknown"
        text = normalize_text(str(s.get("text", "")))
        if not text:
            continue
        st = s.get("start_time", None)
        et = s.get("end_time", None)
        try:
            st = None if st is None else float(st)
        except Exception:
            st = None
        try:
            et = None if et is None else float(et)
        except Exception:
            et = None
        segments.append(Segment(speaker=speaker, text=text, start_time=st, end_time=et))

    return call_id, segments
