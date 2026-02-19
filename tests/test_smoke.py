from src.qc_system.preprocess import parse_input
from src.qc_system.scorer import score_call

def test_smoke_parse_score():
    payload = {
        "call_id": "t1",
        "segments": [
            {"speaker":"Operator","text":"Salam, buyurun, necə kömək edə bilərəm?","start_time":0,"end_time":2},
            {"speaker":"Customer","text":"Internet işləmir.","start_time":2,"end_time":3},
            {"speaker":"Operator","text":"Nə vaxtdan problem var? Model nədir?","start_time":3,"end_time":6},
            {"speaker":"Operator","text":"Gəlin yoxlayaq: modemi yenidən başladın.","start_time":6,"end_time":10},
            {"speaker":"Operator","text":"Texnik 24 saat ərzində zəng edəcək.","start_time":10,"end_time":12},
            {"speaker":"Operator","text":"Sağ olun, yaxşı gün!","start_time":12,"end_time":13},
        ]
    }
    _, segs = parse_input(payload)
    out = score_call(segs, use_llm=False)
    assert set(out.keys()) == {"KR2.1","KR2.2","KR2.3","KR2.4","KR2.5"}
    for kr in out:
        assert 0 <= out[kr]["score"] <= 3
