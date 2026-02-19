from src.qc_system.utils import Segment
from src.qc_system import scorer as scorer_mod

def test_llm_failure_falls_back_to_rules(monkeypatch):
    segs = [Segment("Operator", "Line " + str(i)) for i in range(20)]  # long => would trigger LLM

    def boom(*args, **kwargs):
        raise scorer_mod.LLMError("down")

    monkeypatch.setattr(scorer_mod, "call_ollama", boom)

    out = scorer_mod.score_call(segs, use_llm=True)
    assert out["KR2.1"]["score"] in [0, 1, 2, 3]
    assert out["KR2.4"]["score"] in [0, 1, 2, 3]
