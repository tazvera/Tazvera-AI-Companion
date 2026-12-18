# Optional Local Semantic Memory Retrieval

## Purpose

Find user-approved memories that match the **meaning** of a question, even when
the wording differs (including Marathi / Hindi / English paraphrases).

This layer is **optional** and **local-only**. It does not replace the lexical
retriever in `memory_retrieval.py`.

## Defaults

| Setting | Default | Meaning |
| --- | --- | --- |
| `MEMORY_SEMANTIC_ENABLED` | `false` | Semantic ranking off; lexical only |
| `MEMORY_EMBEDDING_MODEL_PATH` | empty | Path to an existing local model directory |
| `MEMORY_SEMANTIC_THRESHOLD` | `0.35` | Minimum cosine similarity to keep a memory |

## Offline guarantees

- No cloud embedding API.
- No automatic model download or `pull`.
- Loader uses `local_files_only=True` and `trust_remote_code=False`.
- Missing path / missing package → **lexical fallback**, `/chat` stays up.
- Embeddings are computed in RAM only; nothing is persisted as vectors.

## Setup

1. Download a multilingual sentence-transformers model **yourself** onto disk.
2. `pip install -r requirements-semantic.txt`
3. Set environment:

```bash
export MEMORY_ENABLED=true
export MEMORY_ENCRYPTION_KEY="..."  # Fernet key
export MEMORY_SEMANTIC_ENABLED=true
export MEMORY_EMBEDDING_MODEL_PATH="/models/paraphrase-multilingual-MiniLM-L12-v2"
```

## Fallback behaviour

1. Semantic disabled → lexical retriever only (unchanged).
2. Semantic enabled but model path missing / invalid → lexical.
3. Semantic enabled but embed raises → lexical.
4. Semantic never silently claims success after fallback.

## Limitations

- Quality depends entirely on the local model you provide.
- No hybrid score fusion in this version (semantic replaces lexical rank when
  it runs successfully).
- Not a trained Tazvera model; not vector DB; not cloud search.
- CI tests use fake embeddings only.

## Tests

```bash
pytest test_semantic_memory.py -q
pytest -q
```
