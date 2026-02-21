# 🏥 MediSafe AI MVP

> **Drug Interaction Checker with AI-Powered Plain Language Explanations**

[![Python](https://img.shields.io/badge/Python-3.9+-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.109+-green.svg)](https://fastapi.tiangolo.com/)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Tests](https://img.shields.io/badge/Tests-Pytest-orange.svg)](backend/tests/)

---

## 🎯 Problem Statement

Drug interactions send **100,000+ people to the hospital every year** in the United States alone. Current medication warning systems provide cryptic, medical jargon that most people can't understand:

> *"Concurrent use of NSAIDs may attenuate the antihypertensive efficacy of ACE inhibitors..."*

**MediSafe AI** translates these warnings into plain English:

> *"Taking Advil with your blood pressure medicine (Lisinopril) can make the blood pressure medicine work less effectively. If you need occasional pain relief, this is usually okay, but talk to your pharmacist about alternatives for regular use."*

---

## ✨ Features

### Core Functionality
- ✅ **Drug Interaction Check** - Enter two drug names to check for interactions
- ✅ **Brand Name Recognition** - Automatically converts "Advil" → "Ibuprofen"
- ✅ **Spelling Correction** - Handles common typos ("ibuprofin" → "ibuprofen")
- ✅ **FDA Data Integration** - Uses official OpenFDA drug interaction database
- ✅ **AI Explanations** - Plain language explanations for every interaction
- ✅ **Severity Indicators** - Color-coded warnings (Major 🔴 / Moderate 🟡 / Minor 🟢)
- ✅ **Check History** - View and repeat previous interaction checks

### Technical Features
- ✅ **Pluggable LLM Architecture** - Switch between mock/Ollama/Groq/OpenAI
- ✅ **RxNorm Integration** - Drug name normalization and lookup
- ✅ **Autocomplete Search** - Quick drug name suggestions
- ✅ **Responsive UI** - Works on desktop and mobile
- ✅ **Zero Cloud Cost** - 100% local operation possible

---

## 🛠️ Tech Stack

| Component | Technology | Cost |
|-----------|------------|------|
| Backend | FastAPI (Python) | Free |
| Database | SQLite + aiosqlite | Free |
| Drug Data | OpenFDA API | Free |
| Drug Names | RxNorm API | Free |
| LLM (default) | Mock Provider | Free |
| LLM (optional) | Ollama / Groq / OpenAI | Free-Paid |
| Frontend | HTML + TailwindCSS + Vanilla JS | Free |

**Total Cost: $0** (100% local, 100% open source)

---

## 🚀 Quick Start

### Prerequisites

- Python 3.9+
- pip (Python package manager)
- Git

### Installation

```bash
# 1. Clone the repository
git clone https://github.com/Dineshsept20/medisafe-ai-mvp.git
cd medisafe-ai-mvp

# 2. Create and activate virtual environment
cd backend
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Configure environment
cp .env.example .env
# Edit .env if needed (defaults work for local development)
```

### Running the Application

```bash
# Terminal 1: Start the backend API server
cd backend
source venv/bin/activate
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

# Terminal 2: Start the frontend server
cd frontend
python3 -m http.server 3000

# Open your browser to: http://localhost:3000
```

### Verify Installation

```bash
# Check API health
curl http://localhost:8000/health

# Expected response:
# {"status": "healthy", "version": "0.1.0", "llm_provider": "mock", ...}
```

---

## 📁 Project Structure

```
medisafe-ai-mvp/
├── backend/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py              # FastAPI application entry point
│   │   ├── config.py            # Pydantic settings configuration
│   │   ├── database.py          # SQLite async database setup
│   │   ├── models/
│   │   │   └── schemas.py       # Pydantic request/response models
│   │   ├── services/
│   │   │   ├── drug_service.py  # FDA + drug interaction logic
│   │   │   ├── rxnorm_service.py # RxNorm drug normalization
│   │   │   └── llm_service.py   # LLM providers (mock/ollama/groq)
│   │   └── api/
│   │       └── routes.py        # API endpoint definitions
│   ├── tests/
│   │   ├── conftest.py          # Pytest configuration
│   │   └── test_services.py     # Unit and integration tests
│   ├── requirements.txt
│   ├── .env.example
│   └── run.sh                   # Startup script
├── frontend/
│   └── index.html               # Single page application
├── data/
│   └── interactions.db          # SQLite database (auto-created)
├── docs/
│   └── API.md                   # API documentation
├── PROJECT_PLAN.md              # Development roadmap
├── .gitignore
└── README.md
```

---

## 🔌 API Reference

### Base URL
```
http://localhost:8000
```

### Endpoints

#### Health Check
```http
GET /health
```

**Response:**
```json
{
  "status": "healthy",
  "version": "0.1.0",
  "timestamp": "2024-01-27T12:00:00.000Z",
  "database": "connected",
  "llm_provider": "mock"
}
```

#### Check Drug Interaction
```http
POST /api/check
Content-Type: application/json

{
  "drug1": "Aspirin",
  "drug2": "Warfarin"
}
```

**Response:**
```json
{
  "success": true,
  "drugs": {
    "drug1": {
      "input": "Aspirin",
      "normalized": "Aspirin",
      "found": true
    },
    "drug2": {
      "input": "Warfarin",
      "normalized": "Warfarin",
      "found": true
    }
  },
  "interaction": {
    "found": true,
    "severity": "major",
    "fda_description": "Concurrent use increases bleeding risk...",
    "ai_explanation": "⚠️ **IMPORTANT WARNING**: Taking Aspirin and Warfarin together is potentially dangerous..."
  },
  "processing_time_ms": 1234.56
}
```

#### Search Drugs
```http
GET /api/drugs/search?q=ibup&limit=10
```

**Response:**
```json
{
  "query": "ibup",
  "suggestions": [
    {
      "name": "Ibuprofen",
      "generic_name": null,
      "category": "Pain Relief/Anti-inflammatory"
    },
    {
      "name": "Advil",
      "generic_name": "Ibuprofen",
      "category": "Pain Relief/Anti-inflammatory"
    }
  ],
  "total": 2
}
```

#### Get History
```http
GET /api/history?limit=20
```

#### Get Statistics
```http
GET /api/stats
```

---

## 🧪 Running Tests

```bash
cd backend
source venv/bin/activate

# Run all tests
pytest tests/ -v

# Run with coverage
pytest tests/ -v --cov=app --cov-report=html

# Run specific test file
pytest tests/test_services.py -v

# Run specific test class
pytest tests/test_services.py::TestDrugInteractionService -v
```

---

## ⚙️ Configuration

### Environment Variables

Create a `.env` file in the `backend/` directory:

```env
# Application
DEBUG=true
APP_TITLE=MediSafe AI MVP
APP_VERSION=0.1.0

# Database
DATABASE_URL=sqlite+aiosqlite:///./data/interactions.db

# LLM Provider: mock | ollama | groq | openai
LLM_PROVIDER=mock

# Ollama (if using)
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=llama3.1:8b

# Groq (if using - get free API key at https://console.groq.com)
GROQ_API_KEY=your-api-key-here
GROQ_MODEL=llama-3.1-8b-instant

# API Timeouts
EXTERNAL_API_TIMEOUT=30.0
```

### Switching LLM Providers

#### Mock (Default - No setup required)
```env
LLM_PROVIDER=mock
```

#### Ollama (Local LLM)
```bash
# Install Ollama
curl -fsSL https://ollama.com/install.sh | sh

# Download model
ollama pull llama3.1:8b

# Update .env
LLM_PROVIDER=ollama
```

#### Groq (Free Cloud API)
```env
LLM_PROVIDER=groq
GROQ_API_KEY=gsk_your_api_key_here
```

---

## 🗺️ Roadmap

### ✅ v0.1.0 (Current - MVP)
- [x] Text-based drug interaction check
- [x] OpenFDA API integration
- [x] RxNorm drug name normalization
- [x] Pluggable LLM architecture
- [x] Web-based user interface
- [x] Check history and statistics

### 🔜 v0.2.0 (Planned)
- [ ] Photo/OCR upload for medication labels
- [ ] User accounts and saved medications
- [ ] Multi-drug interactions (3+ drugs)
- [ ] Email alerts for dangerous combinations

### 🔮 v1.0.0 (Future)
- [ ] Cloud deployment (AWS/Azure)
- [ ] Mobile application (React Native)
- [ ] Integration with pharmacy systems
- [ ] Multi-language support

---

## ⚠️ Disclaimer

**This is an educational project and NOT a substitute for professional medical advice.**

- Always consult your doctor or pharmacist about drug interactions
- The information provided is for educational and reference purposes only
- This tool does not provide medical diagnoses or treatment recommendations
- Drug interaction data may not be complete or up-to-date

---

## 🤝 Contributing

Contributions are welcome! Please:

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

---

## 📄 License

MIT License - see [LICENSE](LICENSE) for details.

---

## 👨‍💻 Author

**Dinesh** - Portfolio Project

Built to demonstrate:
- 🏥 Healthcare AI application development
- ⚡ FastAPI backend with async operations
- 🤖 Pluggable LLM integration patterns
- 🔗 External API integration (FDA, RxNorm)
- 🧪 Comprehensive testing with pytest
- 📱 Responsive frontend development

---

## 📚 Resources

- [OpenFDA API Documentation](https://open.fda.gov/apis/)
- [RxNorm API Documentation](https://lhncbc.nlm.nih.gov/RxNav/APIs/RxNormAPIs.html)
- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [Ollama Documentation](https://ollama.com/library)
- [TailwindCSS Documentation](https://tailwindcss.com/docs)

---

**⭐ Star this repo if you find it useful!**
