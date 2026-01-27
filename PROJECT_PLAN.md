# 🏥 MediSafe AI MVP - Project Implementation Plan

## Project Overview
**Goal:** Build a drug interaction checker that explains interactions in plain English using local AI (Ollama + Llama 3.1) - 100% free, zero cloud costs for MVP.

---

## 📁 Project Structure Created

```
~/Dinesh/medisafe-ai-mvp/
├── backend/
│   ├── app/
│   │   ├── models/          # Pydantic schemas
│   │   ├── services/        # Business logic (drug_service, llm_service)
│   │   └── api/             # FastAPI routes
│   └── tests/               # Pytest test files
├── frontend/                # HTML + CSS + JS
├── data/                    # SQLite database (auto-created)
└── docs/                    # Documentation
```

---

## 🛠️ Tech Stack (All Free)

| Component | Technology | Cost |
|-----------|------------|------|
| Backend Framework | FastAPI | Free |
| Local LLM | Ollama + Llama 3.1 (8B) | Free |
| LLM Orchestration | LangChain | Free |
| Database | SQLite | Free |
| Drug Data API | OpenFDA | Free (no auth) |
| Drug Normalization | RxNorm API | Free (no auth) |
| Frontend | HTML + Tailwind CDN + Vanilla JS | Free |

---

## 📅 WEEK 1: SETUP & CORE FUNCTIONALITY

### ✅ Phase 1: Day 1 - Environment Setup (30 mins)
**Prerequisite:** Approve this step before I proceed

**Tasks:**
1. Install Homebrew (if not installed)
2. Install Python 3.11 via Homebrew
3. Install Ollama (Local LLM runner)
4. Download Llama 3.1:8b model (~4.7GB)
5. Test Ollama works with a simple prompt
6. Create Python virtual environment
7. Create `requirements.txt`
8. Create `.gitignore`
9. Create `.env.example`
10. Initialize git repository

**Files to create:**
- `backend/requirements.txt`
- `.gitignore`
- `backend/.env.example`
- `README.md` (basic)

**Verification:**
- [ ] `ollama run llama3.1:8b "Hello"` responds
- [ ] `python --version` shows 3.11+
- [ ] Virtual environment activated

---

### ✅ Phase 2: Day 2 - FastAPI Backend Skeleton (30 mins)
**Prerequisite:** Phase 1 completed and tested

**Tasks:**
1. Create FastAPI app initialization
2. Add CORS middleware
3. Create health check endpoint
4. Setup Pydantic settings with config
5. Setup SQLite database with SQLAlchemy
6. Create base Pydantic schemas
7. Create startup script

**Files to create:**
- `backend/app/__init__.py`
- `backend/app/main.py`
- `backend/app/config.py`
- `backend/app/database.py`
- `backend/app/models/__init__.py`
- `backend/app/models/schemas.py`
- `backend/app/api/__init__.py`
- `backend/run.sh`

**Verification:**
- [ ] `http://localhost:8000/health` returns 200
- [ ] `http://localhost:8000/docs` shows Swagger UI

---

### ✅ Phase 3: Day 3 - OpenFDA Integration (30 mins)
**Prerequisite:** Phase 2 completed and tested

**Tasks:**
1. Create DrugInteractionService class
2. Implement OpenFDA API integration
3. Query drug labels for interactions
4. Extract severity information
5. Add error handling (timeouts, not found)
6. Add logging

**Files to create:**
- `backend/app/services/__init__.py`
- `backend/app/services/drug_service.py`

**Test cases:**
- Ibuprofen + Lisinopril (should find interaction)
- Unknown drug (should handle gracefully)

**Verification:**
- [ ] Test script successfully finds Ibuprofen+Lisinopril interaction
- [ ] Error handling works for invalid drugs

---

### ✅ Phase 4: Day 4 - RxNorm Drug Name Normalization (30 mins)
**Prerequisite:** Phase 3 completed and tested

**Tasks:**
1. Add normalize_drug_name() method to DrugService
2. Integrate RxNorm API
3. Convert brand names to generic (Advil → Ibuprofen)
4. Add fuzzy matching for misspellings
5. Update check_interaction to normalize first

**Files to update:**
- `backend/app/services/drug_service.py`

**Test cases:**
- "Advil" → "Ibuprofen"
- "Tylenol" → "Acetaminophen"
- "Zestril" → "Lisinopril"

**Verification:**
- [ ] Brand to generic conversion works
- [ ] Misspellings handled gracefully

---

### ✅ Phase 5: Day 5 - Ollama LLM Integration (30 mins)
**Prerequisite:** Phase 4 completed and tested

**Tasks:**
1. Create LLMService class
2. Integrate with Ollama via LangChain
3. Create prompt template for plain language explanations
4. Add timeout and fallback handling
5. Test with real interaction data

**Files to create:**
- `backend/app/services/llm_service.py`

**Verification:**
- [ ] AI generates clear, simple explanations
- [ ] Falls back gracefully if Ollama is down
- [ ] Response time < 5 seconds

---

### ✅ Phase 6: Day 6 - API Endpoint Integration (30 mins)
**Prerequisite:** Phase 5 completed and tested

**Tasks:**
1. Create POST /api/check endpoint
2. Integrate all services (normalize → check → explain)
3. Save check history to SQLite
4. Add GET /api/history endpoint
5. Add GET /api/stats endpoint
6. Error handling and logging

**Files to create:**
- `backend/app/api/routes.py`

**Update:**
- `backend/app/main.py` (include routes)

**Verification:**
- [ ] Full flow works via curl or Postman
- [ ] History saved to database
- [ ] API docs show all endpoints

---

### ✅ Phase 7: Day 7 - Frontend MVP (30 mins)
**Prerequisite:** Phase 6 completed and tested

**Tasks:**
1. Create single-page HTML app
2. Add Tailwind CSS via CDN
3. Create input form (Drug 1, Drug 2)
4. Add "Check Interaction" button
5. Display results with severity colors
6. Show AI explanation
7. Add local storage for history
8. Add medical disclaimer

**Files to create:**
- `frontend/index.html`

**Verification:**
- [ ] Can enter drugs and get results
- [ ] Results display correctly with colors
- [ ] AI explanation is readable
- [ ] Mobile responsive

---

## 📅 WEEK 2: TESTING, REFINEMENT, DOCUMENTATION

### ✅ Phase 8: Day 8 - Automated Testing (30 mins)
**Tasks:**
1. Create pytest test suite
2. Test health check endpoint
3. Test interaction checking
4. Test drug normalization
5. Test error handling
6. Mock external APIs for testing

**Files to create:**
- `backend/tests/test_api.py`
- `backend/tests/conftest.py`

---

### ✅ Phase 9: Day 9-10 - Edge Cases & Error Handling (60 mins)
**Tasks:**
1. Test with real drug combinations
2. Add fuzzy matching for misspellings
3. Improve error messages
4. Add retry logic
5. Handle Ollama not running gracefully

---

### ✅ Phase 10: Day 11 - UI Polish (30 mins)
**Tasks:**
1. Add step-by-step loading states
2. Add empty/success states
3. Improve error messages
4. Add accessibility (keyboard nav, ARIA)
5. Mobile improvements
6. Add example drug pairs

---

### ✅ Phase 11: Day 12 - Performance Optimization (30 mins)
**Tasks:**
1. Add response caching
2. Run normalizations in parallel
3. Add database indexing
4. Optimize LLM prompts
5. Add frontend caching

---

### ✅ Phase 12: Day 13 - Documentation (30 mins)
**Tasks:**
1. Complete README.md
2. Create docs/SETUP.md
3. Create docs/API.md
4. Create docs/ARCHITECTURE.md
5. Create CHANGELOG.md

---

### ✅ Phase 13: Day 14 - Demo & Review (30 mins)
**Tasks:**
1. Final QA checklist
2. Create demo video script
3. Record demo
4. Week 2 LinkedIn post

---

## 📅 WEEK 3: USER TESTING & ITERATION

### ✅ Phase 14: Day 15-17 - User Testing (3 days)
**Tasks:**
1. Create user testing guide
2. Test with 3-5 non-technical users
3. Collect and analyze feedback
4. Implement top 3 improvements

---

### ✅ Phase 15: Day 18-19 - Common Drugs Database (60 mins)
**Tasks:**
1. Create database of 100 common drugs
2. Add autocomplete API endpoint
3. Update frontend with autocomplete

---

### ✅ Phase 16: Day 20 - Example Interactions (30 mins)
**Tasks:**
1. Add "Try an Example" feature
2. Pre-load 3 example drug pairs
3. One-click testing

---

### ✅ Phase 17: Day 21 - Final MVP Polish (30 mins)
**Tasks:**
1. Final QA checklist
2. All tests passing
3. Documentation complete
4. Ready for deployment decision

---

## 🎯 Success Metrics

| Metric | Target |
|--------|--------|
| Response Time | < 3 seconds |
| Test Coverage | > 80% |
| User Testers | 5+ people |
| Critical Bugs | 0 |
| Cost | $0 |

---

## 📋 Approval Checklist

Please approve each phase before I implement:

- [ ] **Phase 1:** Environment Setup (Day 1)
- [ ] **Phase 2:** FastAPI Backend Skeleton (Day 2)
- [ ] **Phase 3:** OpenFDA Integration (Day 3)
- [ ] **Phase 4:** RxNorm Integration (Day 4)
- [ ] **Phase 5:** Ollama LLM Integration (Day 5)
- [ ] **Phase 6:** API Endpoint Integration (Day 6)
- [ ] **Phase 7:** Frontend MVP (Day 7)
- [ ] **Phase 8:** Automated Testing (Day 8)
- [ ] **Phase 9-10:** Edge Cases (Day 9-10)
- [ ] **Phase 11:** UI Polish (Day 11)
- [ ] **Phase 12:** Performance (Day 12)
- [ ] **Phase 13:** Documentation (Day 13)
- [ ] **Phase 14:** Demo & Review (Day 14)
- [ ] **Phase 15-17:** User Testing (Day 15-17)
- [ ] **Phase 18-19:** Common Drugs DB (Day 18-19)
- [ ] **Phase 20:** Example Interactions (Day 20)
- [ ] **Phase 21:** Final Polish (Day 21)

---

## 🚀 Ready to Start?

**Reply with:** "Approve Phase 1" to begin environment setup!

I will implement each phase, test it, and show you the results before moving to the next phase.
