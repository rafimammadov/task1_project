# Task 1 – QC prototype (Rules + Free Local LLM via Ollama)

This project scores call transcripts for **KR2.1–KR2.5** using a **rules-first** approach and an **optional** free local LLM (Ollama) for refinement.

The tuned rules in this repo achieved **~0.81 overall accuracy** on the provided evaluation dataset (your run).

---

## Scoring architecture

### 1) Rules-first (always)
- Preprocess input (normalize text, drop empty segments).
- Run deterministic pattern-based scoring.
- Output per criterion:
  - `score` (0..3)
  - `reasoning`
  - `probability` (HIGH/MEDIUM/LOW)
  - `evidence_snippet`

### 2) Conservative default strategy (dataset-skew friendly)
Core strategy:
- **Default score = 3**
- **Downgrade only on strong negative signals**

This reduces false penalties when the transcript lacks explicit keywords but the label still expects a high score.

### 3) Optional LLM refinement (only when enabled)
LLM is **never used** unless you pass `--use-llm`.

If enabled, the system still calls the LLM **only when needed**:
- if **KR2.2 or KR2.4** is `LOW` confidence, **or**
- transcript is long (> ~2500 chars)

Fail-safe: if Ollama is unavailable or returns invalid JSON, the system returns rule outputs.

---

## Criterion strategies

### KR2.1 — Active help / solution
- 3: active troubleshooting, steps, “let’s check”
- downgrade: passive “wait”, vague checks, internal-issue focus

### KR2.2 — Need elicitation / clarifying
- 3: clarifying questions (“which”, “since when”, model/serial, address, phone, contract, name/surname, send photo/video…)
- 2: only for long calls with no clarifying questions (LOW)

### KR2.3 — Compliance / risk
Strong downgrade on:
- internal-negative disclosures
- PII/payment info (CVV, full card, FIN/passport)
- callback refusal (“we don’t call back”, “you call tomorrow”)
Silence downgrade only for **long calls**.

### KR2.4 — Routing / registration / next steps
- 3: ticket/registration + next steps/timeframe, OR clear routing even without “ticket” (service/branch, technician will call, 24/48 hours, SMS…)
- downgrade: callback refusal; long calls with no routing signal

### KR2.5 — Professionalism / etiquette
- 0: rude/toxic language
- otherwise default 3
- 2 only when call is long and there is **no greeting, no closing, and no polite markers** (xahiş, zəhmət olmasa, təşəkkür, sağ olun, buyurun)

---

## Run (Windows PowerShell)

### Setup
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### Score a transcript
```powershell
python main.py --input .\sample.json
```

### Evaluate
```powershell
python .\scripts
un_eval.py --dataset "C:\path\Task_1_Eval_dataset.json"
```

---

## Ollama (free local LLM) – optional

### Install + pull a model
1) Install Ollama
2) Pull a model:
```powershell
ollama pull llama3.1:8b
```

### Run with LLM refinement
```powershell
python main.py --input .\sample.json --use-llm --llm-model llama3.1:8b
python .\scripts
un_eval.py --dataset "C:\path\Task_1_Eval_dataset.json" --use-llm --llm-model llama3.1:8b
```

---

## Docker

### Build
```powershell
docker build -t qc-task1 .
```

### Run scoring (rules)
```powershell
docker run --rm -v ${PWD}:/app qc-task1 python main.py --input /app/sample.json
```

### Run evaluation
(Place `Task_1_Eval_dataset.json` in the repo root or adjust the mount/path)
```powershell
docker run --rm -v ${PWD}:/app qc-task1 python scripts/run_eval.py --dataset /app/Task_1_Eval_dataset.json
```

### Using Ollama from Docker
If Ollama runs on your host machine, use:
- **Windows/Mac**: `http://host.docker.internal:11434`

Example:
```powershell
docker run --rm -v ${PWD}:/app qc-task1 python main.py --input /app/sample.json --use-llm --llm-model llama3.1:8b --llm-host http://host.docker.internal:11434
```

## Tests

Run unit tests (including edge cases):

```powershell
pytest -q
```

### If imports fail under pytest

This repo includes `tests/conftest.py` to fix Windows import paths.
As an alternative, you can also run:

```powershell
pip install -e .
```
