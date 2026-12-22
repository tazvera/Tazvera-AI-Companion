# Your own model, on your own machine

The companion runs on a model you own. Two things are needed: a model file, and a
way to run it. This page is the honest version of both.

## What already exists

- A LoRA adapter trained on this project's own data: base `Qwen/Qwen2.5-1.5B-Instruct`,
  r=16, alpha=32, about 74 MB. It is an adapter, not a model: it changes how the
  base model answers and cannot run on its own.
- The app already talks to any local model through Ollama. `AI_MODEL` picks one;
  with nothing set, the app asks Ollama what is installed and picks a local model,
  never a `:cloud` one.

## What still has to happen, and where

Merging and converting need a GPU. The sandbox this repository is built in has
none, so these two steps run on Colab, in this order:

1. `python training/merge_adapter.py --adapter ./adapter --out ./tazvera-merged`
2. `python training/convert_to_gguf.py --model ./tazvera-merged --quant q4_k_m`
3. `ollama create tazvera -f training/Modelfile`
4. `AI_MODEL=tazvera` before starting the app.

Step 3 needs the GGUF file on the machine that runs Ollama, and the path inside
`training/Modelfile` changed to wherever that file is.

## What this does not give you

- It is not a new model trained from nothing. It is Qwen2.5-1.5B with an adapter
  merged in, so its knowledge of the world is Qwen's, and its answers about this
  project are only as good as the data it was trained on.
- It is small on purpose: 1.5B parameters, about 1 GB as a q4 file, so it runs on
  a laptop without a graphics card.
- Multi-step reasoning stays weak at this size. The app compensates with facts,
  memory and checks, not with the model being clever.
