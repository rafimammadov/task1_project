from __future__ import annotations
import argparse
import json
import os
import sys

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

from src.qc_system.preprocess import parse_input
from src.qc_system.scorer import score_call

KR_LIST = ["KR2.1","KR2.2","KR2.3","KR2.4","KR2.5"]

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dataset", required=True, help="Path to Task_1_Eval_dataset.json")
    ap.add_argument("--use-llm", action="store_true")
    ap.add_argument("--llm-model", default="llama3.1:8b")
    ap.add_argument("--llm-host", default="http://localhost:11434")
    args = ap.parse_args()

    with open(args.dataset, encoding="utf-8") as f:
        ds = json.load(f)

    correct = {kr: 0 for kr in KR_LIST}
    total = {kr: 0 for kr in KR_LIST}

    for item in ds:
        inp = item["input"]
        exp = item["expected_output"]
        _, segments = parse_input(inp)
        pred = score_call(segments, use_llm=args.use_llm, llm_model=args.llm_model, llm_host=args.llm_host)

        for kr in KR_LIST:
            total[kr] += 1
            if int(pred[kr]["score"]) == int(exp[kr]["score"]):
                correct[kr] += 1

    print("Score accuracy by criterion:")
    overall_correct = 0
    overall_total = 0
    for kr in KR_LIST:
        c = correct[kr]
        t = total[kr]
        overall_correct += c
        overall_total += t
        print(f"  {kr}: {c/t:.3f} ({c}/{t})")
    print(f"Overall: {overall_correct/overall_total:.3f} ({overall_correct}/{overall_total})")

if __name__ == "__main__":
    main()
