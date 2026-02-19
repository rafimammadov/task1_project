from __future__ import annotations
import argparse
import json
from src.qc_system.preprocess import parse_input
from src.qc_system.scorer import score_call

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--input", required=True, help="Path to transcript JSON file")
    p.add_argument("--use-llm", action="store_true", help="Enable optional free local LLM refinement via Ollama")
    p.add_argument("--llm-model", default="llama3.1:8b", help="Ollama model name, e.g. llama3.1:8b, mistral:7b, phi3:mini")
    p.add_argument("--llm-host", default="http://localhost:11434", help="Ollama host URL")
    args = p.parse_args()

    with open(args.input, "r", encoding="utf-8") as f:
        payload = json.load(f)

    call_id, segments = parse_input(payload)
    scores = score_call(segments, use_llm=args.use_llm, llm_model=args.llm_model, llm_host=args.llm_host)

    out = {"call_id": call_id}
    out.update(scores)
    print(json.dumps(out, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()
