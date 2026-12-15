# Tazvera Universal Language Engine — Phase 1

## Overview
`language_engine/` is a standalone, zero-conflict, 100% offline multilingual detection and brain-routing package built for Tazvera AI Companion and future custom `tazvera-slm` models.

- **Zero Conflict with PR #16:** Implemented entirely under the new `language_engine/` package without modifying files currently under review in PR #16.
- **Offline & Sovereign:** Zero external network calls, zero third-party AI APIs, and strict separation from Wallet Private Keys and Blockchain Consensus.
- **Supported Capabilities:**
  - Core Marathi (`mr`), Hindi (`hi`), and English (`en`) disambiguation.
  - Major Indian and low-resource languages (`gu`, `ta`, `bn`, `pa`, `or`, `te`, `kn`, `ml`, `kok`, `ne`, `ur`, `sw`, etc.).
  - Global scripts & languages (`es`, `fr`, `de`, `pt`, `ar`, `ru`, `uk`, `ja`, `ko`, `zh`, `id`, etc.).
  - Multi-language / Code-Mixed single sentence segmentation.
  - Calibrated confidence scoring with explicit user confirmation when confidence is below `0.65`.
  - `VoiceLanguageHook` interface ready for future local STT integration.
