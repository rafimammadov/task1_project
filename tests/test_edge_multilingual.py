from src.qc_system.utils import Segment
from src.qc_system.rules import score_rules

def test_multilingual_does_not_crash_and_defaults():
    segs = [
        Segment("Operator", "Здравствуйте, чем могу помочь?"),
        Segment("Customer", "Интернет не работает"),
        Segment("Operator", "Проверим, пожалуйста, перезагрузите роутер."),
    ]
    out = score_rules(segs)
    assert out["KR2.1"]["score"] in [0, 1, 2, 3]
    assert out["KR2.5"]["score"] in [0, 1, 2, 3]
