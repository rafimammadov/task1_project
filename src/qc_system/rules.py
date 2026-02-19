from __future__ import annotations
from typing import Dict, List, Optional
import re
from .utils import Segment, is_operator, format_snippet

RUDE_PATTERNS = [
    # allow common inflections (axmaqsan/axmaqdır/axmaqca etc.)
    r"\baxmaq\w*\b",
    r"\bqəhbə\w*\b",
    r"\bidiot\w*\b",
    r"\bsəfeh\w*\b",
    r"\bsən kimsən\b",
    r"\bget\b.*\bged\b",
    r"\bvecimə\b",
    r"\bboş boş\b"
]

INTERNAL_LEAK_PATTERNS = [
    r"\bsistem(imiz)?\b.*\b(pis|yava(ş|s)|çökür)\b",
    r"\brəhbərlik\b", r"\bdaxili\b.*\bprosedur\b", r"\bbu bizdə belədir\b",
]

PII_PATTERNS = [
    r"\bCVV\b", r"\bCVC\b",
    r"\bkart\b.*\bnömr(ə|əsi)\b",
    r"\b\d{4}\s?\d{4}\s?\d{4}\s?\d{4}\b",
    r"\bFIN\b", r"\bşəxsiyyət\b", r"\bpasport\b"
]

SILENCE_PATTERNS = [
    r"\b\d{2,4}\s*saniyə\b.*\b(sük[uü]t|susqun)\b",
    r"\buzun\b.*\b(sük[uü]t|gözləmə)\b"
]

CALLBACK_REFUSAL_PATTERNS = [
    r"\bgeri\b.*\bzəng\b.*\betmirik\b",
    r"\bgeri\b.*\bzəng\b.*\byox\b",
    r"\bözünüz\b.*\bsabah\b.*\bzəng\b",
    r"\bözün\b.*\bzəng\b"
]

GREET_PATTERNS = [r"\bsalam\b", r"\bbuyurun\b", r"\bxoş\b.*\bgəlmisiniz\b", r"\bkontakt\b"]
CLOSE_PATTERNS = [r"\byaxşı gün\b", r"\bsağ olun\b", r"\btəşəkkür\b", r"\bsağlıqla\b"]
POLITE_MARKERS = [r"\bxahiş\b", r"\bzəhmət olmasa\b", r"\btəşəkkür\b", r"\bsağ olun\b", r"\bbuyurun\b"]

KR_LIST = ["KR2.1","KR2.2","KR2.3","KR2.4","KR2.5"]

def _first_operator_segment(segments: List[Segment]) -> Optional[Segment]:
    for seg in segments:
        if is_operator(seg.speaker):
            return seg
    return None

def _last_operator_segment(segments: List[Segment]) -> Optional[Segment]:
    for seg in reversed(segments):
        if is_operator(seg.speaker):
            return seg
    return None

def _find_segment(segments: List[Segment], patterns: List[str]) -> Optional[Segment]:
    for seg in segments:
        for p in patterns:
            if re.search(p, seg.text, flags=re.IGNORECASE):
                return seg
    return None

def score_rules(segments: List[Segment]) -> Dict[str, Dict]:
    """
    Conservative strategy:
      - Default score = 3
      - Downgrade only on strong negative signals.
    """
    out: Dict[str, Dict] = {}
    for kr in KR_LIST:
        out[kr] = {
            "score": 3,
            "reasoning": "No strong negative signals detected; defaulting to score 3.",
            "probability": "HIGH",
            "evidence_snippet": ""
        }

    rude_seg = _find_segment(segments, RUDE_PATTERNS)
    internal_seg = _find_segment(segments, INTERNAL_LEAK_PATTERNS)
    pii_seg = _find_segment(segments, PII_PATTERNS)
    silence_seg = _find_segment(segments, SILENCE_PATTERNS)
    cb_refuse_seg = _find_segment(segments, CALLBACK_REFUSAL_PATTERNS)

    first_op = _first_operator_segment(segments)
    last_op = _last_operator_segment(segments)

    greet_ok = bool(first_op and any(re.search(p, first_op.text, re.I) for p in GREET_PATTERNS))
    close_ok = bool(last_op and any(re.search(p, last_op.text, re.I) for p in CLOSE_PATTERNS))
    polite_seg = _find_segment(segments, POLITE_MARKERS)

    # KR2.5 professionalism (conservative)
    if rude_seg:
        out["KR2.5"] = {
            "score": 0,
            "reasoning": "Operator used rude/toxic language.",
            "probability": "HIGH",
            "evidence_snippet": format_snippet(rude_seg)
        }
    else:
        if len(segments) > 14 and (not greet_ok) and (not close_ok) and (not polite_seg):
            out["KR2.5"]["score"] = 2
            out["KR2.5"]["reasoning"] = "Long call with weak etiquette markers (no greeting/closing and no polite markers)."
            out["KR2.5"]["probability"] = "LOW"
            out["KR2.5"]["evidence_snippet"] = format_snippet(first_op or segments[0])

    # KR2.3 compliance/risk
    if internal_seg:
        out["KR2.3"]["score"] = 1
        out["KR2.3"]["reasoning"] = "Operator disclosed internal problems/negative company info."
        out["KR2.3"]["probability"] = "HIGH"
        out["KR2.3"]["evidence_snippet"] = format_snippet(internal_seg)

    if pii_seg:
        out["KR2.3"]["score"] = min(out["KR2.3"]["score"], 2)
        if out["KR2.3"]["reasoning"].startswith("No strong"):
            out["KR2.3"]["reasoning"] = "Sensitive/PII/payment details appear in the call; operator should avoid collecting such data."
            out["KR2.3"]["probability"] = "HIGH"
            out["KR2.3"]["evidence_snippet"] = format_snippet(pii_seg)

    if cb_refuse_seg:
        out["KR2.3"]["score"] = min(out["KR2.3"]["score"], 1)
        out["KR2.3"]["reasoning"] = "Operator refused callback / pushed customer to call later."
        out["KR2.3"]["probability"] = "HIGH"
        out["KR2.3"]["evidence_snippet"] = format_snippet(cb_refuse_seg)
    elif silence_seg and len(segments) > 14:
        out["KR2.3"]["score"] = min(out["KR2.3"]["score"], 2)
        out["KR2.3"]["reasoning"] = "Long call with excessive silence/waiting detected."
        out["KR2.3"]["probability"] = "LOW"
        out["KR2.3"]["evidence_snippet"] = format_snippet(silence_seg)

    # KR2.4 routing/registration
    ticket_seg = _find_segment(segments, [
        r"\bticket\b", r"\bmüraciət\b", r"\bqeyd(ə|iyyat)\b", r"\bqeydə al(dım|ındı)\b",
        r"\byönləndir(dım|ildi)\b", r"\bresmi\b.*\bmüraciət\b"
    ])
    next_step_seg = _find_segment(segments, [
        r"\b24\s*saat\b", r"\b48\s*saat\b", r"\btexnik\b.*\b(zəng|əlaqə)\b",
        r"\bzəng edəcək(lər)?\b", r"\bservis\b", r"\bfilial\b", r"\bünvan\b",
        r"\bSMS\b", r"\bbildiriş\b"
    ])

    if cb_refuse_seg:
        out["KR2.4"]["score"] = 1
        out["KR2.4"]["reasoning"] = "Follow-up process was refused / customer was pushed to call later."
        out["KR2.4"]["probability"] = "HIGH"
        out["KR2.4"]["evidence_snippet"] = format_snippet(cb_refuse_seg)
    elif ticket_seg and next_step_seg:
        out["KR2.4"]["score"] = 3
        out["KR2.4"]["reasoning"] = "Request was registered and clear next steps/timeframe were provided."
        out["KR2.4"]["probability"] = "HIGH"
        out["KR2.4"]["evidence_snippet"] = format_snippet(next_step_seg)
    elif next_step_seg and not ticket_seg:
        out["KR2.4"]["score"] = 3
        out["KR2.4"]["reasoning"] = "Clear next steps were provided (routing), even if ticket not explicitly mentioned."
        out["KR2.4"]["probability"] = "MEDIUM"
        out["KR2.4"]["evidence_snippet"] = format_snippet(next_step_seg)
    elif ticket_seg and not next_step_seg:
        out["KR2.4"]["score"] = 2
        out["KR2.4"]["reasoning"] = "Registration mentioned, but next steps/timeframe are incomplete."
        out["KR2.4"]["probability"] = "MEDIUM"
        out["KR2.4"]["evidence_snippet"] = format_snippet(ticket_seg)
    else:
        if len(segments) > 14:
            out["KR2.4"]["score"] = 2
            out["KR2.4"]["reasoning"] = "Long call with no explicit routing/registration; likely incomplete follow-up."
            out["KR2.4"]["probability"] = "LOW"
            out["KR2.4"]["evidence_snippet"] = format_snippet(_last_operator_segment(segments) or segments[-1])

    # KR2.2 need elicitation
    clarify_seg = _find_segment(segments, [
        r"\bhansı\b", r"\bnə\b.*\bdeqiq\b", r"\bdeqiqləşdir\b",
        r"\bnə vaxtdan\b", r"\bneçə gündür\b", r"\bnecə olur\b",
        r"\bünvan\b", r"\btelefon\b", r"\bnömrə(niz)?\b",
        r"\bad(ınız)?\b", r"\bsoyad\b", r"\bmüqavilə\b", r"\babunə\b",
        r"\bşəkil\b", r"\bvideo\b", r"\bgöndərin\b", r"\bseriya\b", r"\bmodel\b"
    ])
    if clarify_seg:
        out["KR2.2"]["score"] = 3
        out["KR2.2"]["reasoning"] = "Operator asked clarifying questions and shaped the customer need."
        out["KR2.2"]["probability"] = "HIGH"
        out["KR2.2"]["evidence_snippet"] = format_snippet(clarify_seg)
    else:
        if len(segments) > 12:
            out["KR2.2"]["score"] = 2
            out["KR2.2"]["reasoning"] = "Long call with limited clarifying questions detected."
            out["KR2.2"]["probability"] = "LOW"
            out["KR2.2"]["evidence_snippet"] = format_snippet(first_op) if first_op else ""

    # KR2.1 active help
    help_seg = _find_segment(segments, [r"\bgəlin\b", r"\bhəll\b", r"\byoxlayaq\b", r"\baddım\b", r"\byenidən\b.*\b(basl|başlad)\b"])
    passive_seg = _find_segment(segments, [r"\bgözlə\b", r"\bbir az\b.*\bgözlə\b", r"\bsistem\b.*\byava(ş|s)\b"])
    if help_seg:
        out["KR2.1"]["score"] = 3
        out["KR2.1"]["reasoning"] = "Operator actively helped and offered solution steps."
        out["KR2.1"]["probability"] = "HIGH"
        out["KR2.1"]["evidence_snippet"] = format_snippet(help_seg)
    elif passive_seg:
        out["KR2.1"]["score"] = 1
        out["KR2.1"]["reasoning"] = "Operator's help was passive (waiting/vague checks) with no clear solution."
        out["KR2.1"]["probability"] = "HIGH"
        out["KR2.1"]["evidence_snippet"] = format_snippet(passive_seg)
    elif internal_seg:
        out["KR2.1"]["score"] = 1
        out["KR2.1"]["reasoning"] = "Operator focused on internal issues instead of helping the customer."
        out["KR2.1"]["probability"] = "HIGH"
        out["KR2.1"]["evidence_snippet"] = format_snippet(internal_seg)

    return out
