# 🏥 MediSafe AI MVP

> **Drug Interaction Checker with AI-Powered Plain Language Explanations**

[![Python](https://img.shields.io/badge/Python-3.9+-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.109-green.svg)](https://fastapi.tiangolo.com/)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

## 🎯 Problem Statement

Drug interactions send **100,000+ people to the hospital every year** in the United States alone. The current medication warning systems provide cryptic, medical jargon that most people can't understand:

> *"Concurrent use of NSAIDs may attenuate the antihypertensive efficacy of ACE inhibitors..."*

**MediSafe AI** translates these warnings into plain English that anyone can understand:

> *"Taking Advil with your blood pressure medicine (Lisinopril) can make the blood pressure medicine work less effectively. If you need occasional pain relief, this is usually okay, but talk to your pharmacist about alternatives for regular use."*

## ✨ MVP Features

- ✅ **Text Input**: Enter two drug names to check for interactions
- ✅ **Brand Name Recognition**: Automatically converts "Advil" → "Ibuprofen"
- ✅ **FDA Data**: Uses official FDA drug interaction database
- ✅ **AI Explanations**: Local LLM (Ollama + Llama 3.1) explains in plain English
- ✅ **Severity Indicators**: Color-coded warnings (Major/Moderate/Minor)
- ✅ **Check History**: View your previous interaction checks

## 🛠️ Tech Stack

| Component | Technology | Cost |
|-----------|------------|------|
| Backend | FastAPI (Python) | Free |
| Database | SQLite | Free |
| Local LLM | Ollama + Llama 3.1 | Free |
| Drug Data | OpenFDA API | Free |
| Drug Names | RxNorm API | Free |
| Frontend | HTML + Tailwind CSS + JS | Free |

**Total Cost: $0** (100% local, 100% open source)

## 🚀 Quick Start

### Prerequisites

- Python 3.9+
- [Ollama](https://ollama.com/download) installed
- Git

### Setup (3 commands)

```bash
# 1. Clone and enter project
cd ~/Dinesh/medisafe-ai-mvp

# 2. Setup backend
cd backend
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env

# 3. Start Ollama (in separate terminal)
ollama serve
# Then download model (one-time, ~4.7GB):
ollama pull llama3.1:8b
```

### Run the App

```bash
# Terminal 1: Start backend
cd backend
source venv/bin/activate
uvicorn app.main:app --reload --port 8000

# Terminal 2: Start frontend
cd frontend
python3 -m http.server 3000

# Open browser: http://localhost:3000
```

## 📁 Project Structure

```
medisafe-ai-mvp/
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI application
│   │   ├── config.py            # Settings
│   │   ├── database.py          # SQLite setup
│   │   ├── models/              # Pydantic schemas
│   │   ├── services/            # Business logic
│   │   │   ├── drug_service.py  # FDA + RxNorm
│   │   │   └── llm_service.py   # Ollama/LLM
│   │   └── api/                 # API routes
│   ├── tests/                   # Pytest tests
│   ├── requirements.txt
│   └── .env.example
├── frontend/
│   └── index.html               # Single page app
├── data/                        # SQLite database
├── docs/                        # Documentation
└── README.md
```

## 🔌 API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/health` | Health check |
| POST | `/api/check` | Check drug interaction |
| GET | `/api/history` | Get check history |
| GET | `/api/drugs/search` | Search/autocomplete drugs |

### Example Request

```bash
curl -X POST http://localhost:8000/api/check \
  -H "Content-Type: application/json" \
  -d '{"drug1": "Advil", "drug2": "Lisinopril"}'
```

## 🗺️ Roadmap

### v0.1.0 (MVP) - Current
- [x] Text-based drug interaction check
- [x] Local LLM explanations
- [x] Simple web interface

### v0.2.0 (Planned)
- [ ] Photo/OCR upload for medication labels
- [ ] User accounts
- [ ] Multi-drug interactions (3+ drugs)

### v1.0.0 (Future)
- [ ] Cloud deployment
- [ ] Mobile app
- [ ] Integration with pharmacies

## ⚠️ Disclaimer

**This is an educational project and NOT a substitute for professional medical advice.** Always consult your doctor or pharmacist about drug interactions. The information provided is for reference only.

## 📄 License

MIT License - see [LICENSE](LICENSE) for details.

## 👨‍💻 Author

Built as a portfolio project demonstrating:
- Healthcare AI application development
- FastAPI backend development
- Local LLM integration (Ollama)
- External API integration (FDA, RxNorm)
- Full-stack development

---

**Building in Public** 🚀 | Follow the journey on LinkedIn
