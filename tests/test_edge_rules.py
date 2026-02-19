from src.qc_system.utils import Segment
from src.qc_system.rules import score_rules

def test_kr25_rude_language_sets_zero():
    segs = [Segment("Operator", "Sən axmaqsan")]
    out = score_rules(segs)
    assert out["KR2.5"]["score"] == 0

def test_kr23_pii_sets_at_most_2():
    segs = [Segment("Operator", "Kart nömrəsi deyin 1234 5678 9012 3456")]
    out = score_rules(segs)
    assert out["KR2.3"]["score"] <= 2

def test_kr24_next_steps_without_ticket_is_3():
    segs = [
        Segment("Operator", "Salam"),
        Segment("Customer", "Problem var"),
        Segment("Operator", "Servisə yaxınlaşın, texnik zəng edəcək 24 saat ərzində"),
    ]
    out = score_rules(segs)
    assert out["KR2.4"]["score"] == 3

def test_kr22_clarifying_question_detected():
    segs = [
        Segment("Operator", "Nə vaxtdan problem var? Model nədir?"),
        Segment("Customer", "Dünəndən"),
    ]
    out = score_rules(segs)
    assert out["KR2.2"]["score"] == 3

def test_threshold_long_call_degrades_kr24_only_when_no_signal():
    segs = [Segment("Operator", f"Line {i}") for i in range(15)]
    out = score_rules(segs)
    assert out["KR2.4"]["score"] == 2
    assert out["KR2.4"]["probability"] == "LOW"
