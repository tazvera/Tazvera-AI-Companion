# Reasoning Engine (Brain component #1)

## What it does
- Splits a question into ordered steps (understand → gather/work/compare/explain → check)
- Self-checks a draft answer (empty, off-topic, unverified action claims)
- Optional `generate_fn` can call the existing local provider — this module never opens the network

## What it does not do
- Train or load a Tazvera model
- Replace `brain.py` / `local_provider.py`
- Claim OS or wallet actions were executed

## Usage
```python
from reasoning import ReasoningEngine

engine = ReasoningEngine()
plan = engine.plan("मी चहा कसा बनवू?", language="mr")
result = engine.run("How do I boil rice?", language="en", generate_fn=my_provider_fn)
```

## Tests
```bash
pytest test_reasoning.py -q
```
