# Tazvera AI — स्वतःचे स्वतंत्र AI Model आणि Architecture (Roadmap)

**निर्णय:** कोणत्याही बाह्य कंपनीच्या (Gemini, OpenAI, Sarvam इ.) API Key वर अवलंबून न राहता स्वतःचे स्वतंत्र Tazvera AI Model, Architecture आणि Intelligence Core उभे करणे.

**आवृत्ती:** 1.1 · **दिनांक:** 15 डिसेंबर 2026 · **स्थिती:** अंमलबजावणी सुरू — टप्पा 1 चा प्राथमिक कोड तयार; प्रत्यक्ष Ollama व Chain node वरची चाचणी बाकी

---

## १. सध्याच्या Repository ची तपासणी (Status Check)

- **तयार असलेला पाया:** FastAPI सर्व्हर, Encrypted Local Memory (SQLite + Fernet), Permission Gate (वापरकर्त्याच्या मंजुरीशिवाय कोणतीही कृती न होणे), rate limiting व request-size मर्यादा, आणि मराठी-हिंदी-इंग्रजी भाषा ओळखण्याची प्राथमिक प्रणाली.
- **आजची स्थिती:** बाह्य AI API वर अवलंबित्व **आधीच शून्य** आहे. `AI_PROVIDER=none` असताना कोणतीही बाह्य सेवा कॉल होत नाही. `AI_PROVIDER=local` दिल्यास `local_provider.py` फक्त loopback वरील Ollama शी बोलतो; timeout, retries, secret scrubbing आणि मॉडेल-इन्स्टॉल तपासणी (`scripts/verify_local_runtime.py`) आहेत.
- **बदलण्याची गरज असलेला भाग:** त्या जागेत स्थानिक (local) मॉडेल बसवणे — म्हणजे `LocalModelProvider`. Architecture बदलण्याची गरज नाही.

### आज कोडमध्ये काय आहे आणि काय नाही

| Roadmap मधील भाग | आजची स्थिती |
| --- | --- |
| FastAPI interface layer | ✅ तयार (`main.py`) |
| Encrypted memory (SQLite + Fernet) | ✅ तयार (`memory.py`), संमतीशिवाय लेखन नाही |
| Permission Gate (मंजुरीशिवाय कृती नाही) | ✅ तयार (`permissions.py`) |
| भाषा ओळख (मराठी/हिंदी/इंग्रजी) | ✅ तयार, marker-आधारित |
| स्थानिक मॉडेल (llama.cpp / Ollama) | 🟡 प्राथमिक कोड तयार (`local_provider.py`, `AI_PROVIDER=local`) — प्रत्यक्ष Ollama वर अजून तपासलेले नाही |
| Local Voice (faster-whisper / Piper) | 🟡 API + consent + size limits तयार (`local_voice.py`); runtime backend optional, 503 when missing |
| Local Vision (OpenCV Haar presence) | 🟡 API + consent + honest presence-only signals (`local_vision.py`); attention/posture = unknown until real pose model; no face recognition, no storage |
| Tazvera Dataset व fine-tuned SLM | 🟡 dataset pipeline तयार (`dataset.py`, ६ seed samples) — प्रशिक्षित मॉडेल नाही |
| Chain Intelligence (read-only) | 🟡 read-only endpoint तयार (`GET /chain/status`) — प्रत्यक्ष node वर अजून तपासलेले नाही |
| Local Vector DB (FAISS / Chroma) | ❌ नाही |

---

## २. स्वतंत्र Tazvera AI Architecture (Zero External API Dependency)

```text
+-------------------------------------------------------------------+
| 1. INTERFACE LAYER (Desktop / Mobile / Future Robot UI)           |
|    - Microphone (Local Whisper STT) & Speaker (Local Piper TTS)   |
|    - Camera (Consent-gated MediaPipe Face & Body Language)        |
+---------------------------------+---------------------------------+
                                  | (Local WebSocket / REST)
+---------------------------------v---------------------------------+
| 2. TAZVERA INTELLIGENCE CORE (Custom Router & Orchestrator)       |
|    - Language & Intent Classifier (Marathi / Hindi / English)     |
|    - Context Builder (Retrieves Encrypted Local Memory)           |
|    - Safety Guardrail (Blocks Private Key / Signing / Consensus)  |
+----------------+---------------------------------+----------------+
                 |                                 |
+----------------v----------------+ +--------------v----------------+
| 3. SOVEREIGN MODEL ENGINE       | | 4. TAZVERA CHAIN INTELLIGENCE |
|    - Phase A: Local Open-Weight | |    - Read-only RPC / Log Node |
|      Base (Gemma/Llama/Qwen     | |    - Validator & Peer Monitor |
|      via llama.cpp / Ollama)    | |    - Anomaly & Security Alert |
|    - Phase B: Tazvera-SLM       | +-------------------------------+
|      (Fine-tuned on Tazvera     |
|       Marathi/Hindi/Chain Data) |
+---------------------------------+
                 |
+----------------v--------------------------------------------------+
| 5. PRIVACY & PERMISSION VAULT                                     |
|    - Encrypted SQLite + Local Vector DB (FAISS / Chroma)          |
|    - Human-in-the-Loop Approval Gate (Zero Autonomous Signing)    |
+-------------------------------------------------------------------+
```

### महत्त्वाचे सुरक्षा नियम (Non-Negotiable):

1. **Zero Autonomous Control:** AI ला कधीही Private Keys, Wallet Signing किंवा Blockchain Consensus वर स्वतंत्र नियंत्रण नसेल.
2. **Read-Only Chain Intelligence:** Tazvera Chain Module फक्त लॉग्स, ब्लॉक वेग आणि व्हॅलिडेटर स्थिती तपासून धोक्याची सूचना देईल.
3. **Consent-First Sensors:** Camera आणि Microphone फक्त वापरकर्त्याच्या स्पष्ट संमतीनेच सुरू होतील.
4. **No Ownership Claims:** स्थानिक open-weight मॉडेल आपले आहे असे कधीही म्हटले जाणार नाही; त्यांचे परवाने पाळले जातील.

---

## ३. टप्प्याटप्प्याने अंमलबजावणी Roadmap

### टप्पा १: Local Open-Weight Base चालवणे (Zero External API)
- **Inference Engine:** `llama.cpp` किंवा `Ollama` (पूर्णपणे Offline).
- **Local Voice:** `faster-whisper` (STT) आणि `Piper TTS` (मराठी, हिंदी, इंग्रजी).
- **Local Vision:** `MediaPipe` आणि `OpenCV` (चेहऱ्याचे हावभाव आणि देहबोली).
- **Base Model अभ्यास:** `Gemma-2-2B / Gemma-3-4B`, `Qwen-2.5-3B`, किंवा `Llama-3.2-3B` (GGUF फॉरमॅटमध्ये). *(टीप: हे फक्त अभ्यासासाठी व सुरुवातीच्या पायासाठी आहेत, आपले स्वतःचे मॉडेल नाहीत.)*
- **कोडमधील पहिले पाऊल:** `brain.py` मध्ये `LocalModelProvider` — स्थानिक HTTP (Ollama / llama.cpp) शी बोलणारा provider, बाह्य key शिवाय.

### टप्पा २: स्वतःचा Tazvera Dataset तयार करणे
1. **मराठी-हिंदी-इंग्रजी संभाषण डेटा:** शुद्ध व्याकरण व नैसर्गिक संवादाचे `JSONL` डेटासेट्स.
2. **Tazvera Ecosystem व Chain डेटा:** Tazvera Wallet, Tazvera Chain नियम, Guardian सुरक्षा आणि फसवणूक (Scam) ओळखण्याचे प्रश्नोत्तरे.
3. **सुरक्षा आणि नकार (Refusal) डेटा:** Private Key किंवा अनधिकृत कृती मागितल्यास स्पष्ट नकार देण्याची उदाहरणे.
4. **संमती व परवाना:** वापरकर्त्याच्या संमतीशिवाय डेटा प्रशिक्षणासाठी वापरला जाणार नाही; प्रत्येक स्रोताचा परवाना नोंदवला जाईल.

### टप्पा ३: स्वतःचे Fine-Tuning आणि Evaluation (Tazvera-SLM v1)
- **QLoRA ट्रेनिंग:** `Unsloth` किंवा `Hugging Face PEFT` वापरून स्वतःच्या डेटावर मॉडेल प्रशिक्षित करणे.
- **Benchmark Evaluation:** मराठी-हिंदी अचूकता, Chain ज्ञान आणि १००% सुरक्षा नकार चाचणी.
- **गेट:** मूल्यांकनाचे आकडे खाली आले तर तो बदल merge केला जाणार नाही.

### टप्पा ४: Hardware नियोजन
- **Local Inference (दररोज वापरण्यासाठी):** 16GB RAM असलेला लॅपटॉप/पीसी (शक्य असल्यास 6GB–8GB VRAM GPU).
- **Fine-Tuning (ट्रेनिंगसाठी):** 24GB VRAM GPU (RTX 3090 / 4090 किंवा तात्पुरते भाड्याचे Cloud GPU फक्त ट्रेनिंगच्या वेळेपुरते).

### टप्पा ५: पूर्णपणे स्वतंत्र Tazvera AI
- **Custom Devnagari Tokenizer:** मराठी आणि हिंदी वेगवान व अचूक वाचण्यासाठी खास टोकनायझर.
- **Modular Models:** `Tazvera-Chat`, `Tazvera-Vision-Voice`, आणि `Tazvera-Chain-Guard` या तीन स्वतंत्र तज्ञ मॉडेल्सची एकत्रित प्रणाली.

---

## ४. पुढील पाऊल

टप्पा १ मधील पहिले काम पूर्ण झाले आहे: `local_provider.py` आणि `AI_PROVIDER=local`. उरलेले: खऱ्या Ollama वर smoke test (`python scripts/verify_local_runtime.py --model <model> --live-prompt`), आणि त्यानंतर डेटासेटवरचे पहिले fine-tune.
