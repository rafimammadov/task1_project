from __future__ import annotations
from typing import Any, Dict, List
import json
from .utils import Segment, flatten_transcript
from .rules import score_rules, KR_LIST
from .llm_providers import call_ollama, LLMError

LLM_FOCUS = ["KR2.2", "KR2.4"]

def _llm_prompt(transcript: str, rules_out: Dict[str, Dict[str, Any]]) -> str:
    schema = {kr: {
        "score": rules_out[kr]["score"],
        "reasoning": rules_out[kr]["reasoning"],
        "probability": rules_out[kr]["probability"],
        "evidence_snippet": rules_out[kr]["evidence_snippet"]
    } for kr in KR_LIST}

    return f"""You are a strict QA rater for customer service calls. Language can be Azerbaijani/Russian/English.
You MUST output JSON only (no markdown).

Task:
- Review the transcript and the current rubric outputs (rules_out).
- Only change a score if you are confident the rules_out is wrong.
- Scores must be integers 0..3.
- probability must be one of HIGH, MEDIUM, LOW.
- evidence_snippet must quote a SHORT relevant line from the transcript (or keep existing).
- Pay special attention to KR2.2 (need elicitation) and KR2.4 (routing/next steps).

Return JSON with keys: KR2.1..KR2.5 each containing: score, reasoning, probability, evidence_snippet.

Transcript:
{transcript}

rules_out:
{json.dumps(schema, ensure_ascii=False)}
"""

def score_call(
    segments: List[Segment],
    use_llm: bool = False,
    llm_model: str = "llama3.1:8b",
    llm_host: str = "http://localhost:11434"
) -> Dict[str, Dict[str, Any]]:
    rules_out = score_rules(segments)

    if not use_llm:
        return rules_out

    low_focus = any(rules_out[kr]["probability"] == "LOW" for kr in LLM_FOCUS)
    long_tx = len(flatten_transcript(segments, limit_chars=999999)) > 2500
    if not (low_focus or long_tx):
        return rules_out

    transcript = flatten_transcript(segments, limit_chars=5500)
    prompt = _llm_prompt(transcript, rules_out)

    try:
        llm_out = call_ollama(model=llm_model, prompt=prompt, temperature=0.0, host=llm_host)
    except LLMError:
        return rules_out

    merged = dict(rules_out)
    for kr in KR_LIST:
        if kr not in llm_out or not isinstance(llm_out[kr], dict):
            continue
        try:
            score = int(llm_out[kr].get("score", merged[kr]["score"]))
            score = max(0, min(3, score))
        except Exception:
            score = merged[kr]["score"]

        prob = str(llm_out[kr].get("probability", merged[kr]["probability"])).upper()
        if prob not in {"HIGH","MEDIUM","LOW"}:
            prob = merged[kr]["probability"]

        reasoning = str(llm_out[kr].get("reasoning", merged[kr]["reasoning"]))[:800]
        ev = str(llm_out[kr].get("evidence_snippet", merged[kr]["evidence_snippet"]))[:300]

        merged[kr] = {"score": score, "reasoning": reasoning, "probability": prob, "evidence_snippet": ev}

    return merged
