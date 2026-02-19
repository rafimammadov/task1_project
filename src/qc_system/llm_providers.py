from __future__ import annotations
from typing import Any, Dict
import json
import requests

class LLMError(RuntimeError):
    pass

def call_ollama(
    model: str,
    prompt: str,
    temperature: float = 0.0,
    host: str = "http://localhost:11434",
    timeout_s: int = 180
) -> Dict[str, Any]:
    """
    Calls a LOCAL Ollama server and expects JSON-only output.
    """
    url = host.rstrip("/") + "/api/generate"
    payload = {
        "model": model,
        "prompt": prompt,
        "stream": False,
        "options": {"temperature": temperature},
    }
    try:
        r = requests.post(url, json=payload, timeout=timeout_s)
        r.raise_for_status()
    except Exception as e:
        raise LLMError(f"Ollama call failed: {e}") from e

    txt = (r.json().get("response") or "").strip()

    # Extract JSON object if model included extra text
    start = txt.find("{")
    end = txt.rfind("}")
    candidate = txt[start:end+1] if (start != -1 and end != -1 and end > start) else txt

    try:
        return json.loads(candidate)
    except Exception as e:
        raise LLMError(f"Model did not return valid JSON. Raw starts: {txt[:200]!r}") from e
