import json
from src.qc_system.preprocess import parse_input

def test_parse_input_handles_missing_segments_key():
    call_id, segs = parse_input({"call_id": "x"})
    assert call_id == "x"
    assert segs == []

def test_parse_input_handles_non_list_segments():
    call_id, segs = parse_input({"call_id": "x", "segments": "bad"})
    assert segs == []

def test_parse_input_drops_empty_text_segments():
    payload = {"call_id": "x", "segments": [
        {"speaker": "Operator", "text": "   "},
        {"speaker": "Customer", "text": "\n\t"},
        {"speaker": "Operator", "text": "Salam"}
    ]}
    _, segs = parse_input(payload)
    assert len(segs) == 1
    assert segs[0].text == "Salam"

def test_parse_input_coerces_times():
    payload = {"call_id": "x", "segments": [
        {"speaker":"Operator","text":"Salam","start_time":"1.2","end_time":"2.4"},
        {"speaker":"Operator","text":"Test","start_time":"bad","end_time":None},
    ]}
    _, segs = parse_input(payload)
    assert segs[0].start_time == 1.2
    assert segs[0].end_time == 2.4
    assert segs[1].start_time is None
