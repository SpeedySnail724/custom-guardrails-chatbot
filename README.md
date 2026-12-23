# Custom Guardrails Chatbot

A fully customizable AI chatbot where **you control the guardrails, personality, and behavior**.

## Features
- **Custom system prompt** – Set exact rules, personality, tone, and limits
- Local **Ollama** (free, private, offline) or **OpenAI API**
- Streaming responses
- Temperature control
- Session chat history
- Clean Streamlit UI

## Quick Start

### 1. Prerequisites
- Python 3.10+
- For local models: [Ollama](https://ollama.com) installed and running

### 2. Setup
```bash
git clone https://github.com/SpeedySnail724/custom-guardrails-chatbot.git
cd custom-guardrails-chatbot
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 3. Run
```bash
# Local (recommended first)
ollama pull llama3.2
ollama serve   # in another terminal if needed
streamlit run app.py
```

Or use an OpenAI API key in the sidebar.

## Customization Ideas
- Change the system prompt for different personas (fitness coach, philosophy tutor, meme generator, car expert, etc.)
- Add memory (save chats to SQLite)
- Add voice: speech-to-text + text-to-speech
- Add RAG (upload PDFs / notes)
- Multiple personalities / preset buttons
- Image generation or tool calling

## Deploy
Push to GitHub and deploy free on [Streamlit Community Cloud](https://streamlit.io/cloud).

---
Built for full control over your AI.
