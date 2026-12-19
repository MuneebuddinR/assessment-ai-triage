# Assessment AI

A multi-agent clinical decision support prototype for emergency department triage.

## Team Members

- **Yusuf Ghani** — project framing, backend integration, orchestration design
- **Muneebuddin Rizwan** — retrieval pipeline, knowledge components, evaluation planning
- **Zuhayr Saeed** — frontend interface, results presentation, end-to-end workflow

## Project Description

Assessment AI is a course project for CS 494 Agentic AI that explores how a coordinated multi-agent system can support emergency department triage. The system accepts structured patient intake information, interprets vitals and medication context, retrieves relevant clinical guidance, and produces an ESI-style triage recommendation with rationale and citations.

The project is designed as a **decision-support prototype**, not an autonomous medical system. Its purpose is to demonstrate agent coordination, retrieval-augmented generation (RAG), schema-validated orchestration, and a clinician-facing workflow.

## System Overview

The application has two main parts:

- **Frontend:** React + TypeScript + Vite + Tailwind CSS + Zustand
- **Backend:** FastAPI + LangGraph + Chroma + optional Anthropic/OpenAI/Tavily integrations

### Multi-Agent Pipeline

- **Agent 1 — Patient Intake and Assessment**
  - Processes the chief complaint, vitals, demographics, history, and medications
  - Produces a structured patient profile with urgency score, red flags, and differential diagnoses
- **Agent 2 — Clinical Knowledge Retrieval**
  - Retrieves relevant guideline-style evidence from a local Chroma vector store
  - Can reformulate the query when retrieval confidence is low
  - Can optionally supplement results with Tavily web search
- **Agent 3 — Recommendation Synthesis and Critique**
  - Produces an ESI-style recommendation, suggested workup, rationale, and inline citations
  - Runs critique and safety-oriented validation logic before returning the final output
- **Agent 4 — Orchestrator / Manager**
  - Coordinates the pipeline with LangGraph
  - Validates intermediate outputs and handles degraded execution paths

## Repository Structure

```text
.
├── backend
│   ├── .env.example
│   ├── requirements.txt
│   └── app
│       ├── agents
│       ├── rag
│       ├── tools
│       ├── config.py
│       ├── graph.py
│       ├── main.py
│       └── schemas.py
└── frontend
    ├── package.json
    ├── vite.config.ts
    └── src
        ├── api
        ├── components
        ├── App.tsx
        └── store.ts
```

## Environment Requirements

### Backend

- **Python 3.10+** recommended
- `pip`
- Packages listed in `backend/requirements.txt`

### Frontend

- **Node.js 18+** recommended
- `npm`

### Optional API Keys

The project can run in a local demo configuration without paid APIs, but external services improve behavior:

- **ANTHROPIC_API_KEY** — enables Claude-based reasoning for agents
- **OPENAI_API_KEY** — enables OpenAI embeddings for Chroma retrieval
- **TAVILY_API_KEY** — enables optional live web search supplements

## Installation

Clone the repository and install backend and frontend dependencies separately.

```bash
git clone https://github.com/MuneebuddinR/assessment-ai-triage.git
cd assessment-ai-triage
```

### 1) Backend setup

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

On Windows PowerShell, activate the virtual environment with:

```powershell
.\.venv\Scripts\Activate.ps1
```

### 2) Frontend setup

Open a new terminal:

```bash
cd frontend
npm install
```

## Configuration

Edit `backend/.env` before starting the backend.

### Minimal local demo configuration

```env
USE_MOCK_LLM=true
CHROMA_PATH=./data/chroma
```

### Optional full configuration

```env
ANTHROPIC_API_KEY=your_anthropic_key
ANTHROPIC_MODEL=claude-sonnet-4-6
OPENAI_API_KEY=your_openai_key
TAVILY_API_KEY=your_tavily_key
USE_MOCK_LLM=false
CHROMA_PATH=./data/chroma
```

### Notes on fallback behavior

- If **`USE_MOCK_LLM=true`**, the system uses mock reasoning outputs for Agent 1 and Agent 3.
- If no **Anthropic** key is provided, the backend also falls back to mock LLM behavior.
- If no **OpenAI** key is provided, the retrieval layer uses a deterministic local embedding fallback instead of OpenAI embeddings.
- On first run, Chroma seeds the local vector store from `backend/app/rag/corpus.json`.

## Running the Project

### Start the backend

From the `backend/` directory:

```bash
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

The backend will be available at:

- API base: `http://127.0.0.1:8000`
- Health check: `http://127.0.0.1:8000/health`

### Start the frontend

From the `frontend/` directory in a separate terminal:

```bash
npm run dev
```

The frontend runs at:

- `http://localhost:5173`

The Vite dev server proxies `/api` and `/health` requests to the FastAPI backend on port `8000`.

## How to Use the App

1. Open the frontend in your browser.
2. Enter a **chief complaint**.
3. Fill in any available **vitals**, **age/sex**, **past medical history**, and **medications**.
4. Click **Run multi-agent assessment**.
5. Review the returned:
   - ESI-style recommendation
   - urgency score
   - suggested workup
   - rationale
   - citations and evidence snippets
   - critique / orchestration notes when applicable

## Example API Request

You can test the backend directly with `curl`:

```bash
curl -X POST http://127.0.0.1:8000/api/assess \
  -H "Content-Type: application/json" \
  -d '{
    "chief_complaint": "Chest pressure radiating to the jaw for 20 minutes",
    "vitals": {
      "heart_rate": 112,
      "sbp": 92,
      "dbp": 60,
      "spo2": 94,
      "temp_c": 37.1,
      "rr": 24
    },
    "history": "Hypertension, diabetes, smoker",
    "medications": ["aspirin", "metformin"],
    "demographics": {
      "age": 63,
      "sex": "M"
    }
  }'
```

## Example Output

A typical response has this structure:

```json
{
  "patient_profile": {
    "urgency_score": 79.0,
    "differential_diagnoses": [
      "Acute coronary syndrome",
      "Pulmonary embolism"
    ],
    "red_flags": [
      "tachycardia",
      "hypotension"
    ]
  },
  "evidence_packet": {
    "chunks": [
      {
        "source": "AHA/ACC chest pain guidance",
        "year": 2022,
        "specialty": "cardiology",
        "similarity": 0.81
      }
    ],
    "reformulation_attempts": 0,
    "low_confidence": false,
    "web_supplements": []
  },
  "recommendation": {
    "esi_level": 2,
    "disposition": "ED stretcher with monitoring per acuity",
    "suggested_workup": [
      "ECG",
      "Troponin serial testing",
      "CXR",
      "IV access"
    ],
    "rationale": "The presentation may warrant urgent cardiopulmonary evaluation...",
    "inline_citations": [
      "[1] AHA/ACC chest pain guidance..."
    ]
  },
  "orchestration_meta": {
    "manager": "Agent4",
    "phase": "complete"
  }
}
```

## Retrieval

Retrieval is hybrid. A token-overlap lexical search always runs and needs no API key; its results are merged with ChromaDB vector search, keeping the best score for each guideline.

## Benchmark

A deterministic benchmark runs with no LLM, API keys or network: 10 retrieval cases, 5 triage cases and 5 behavior checks.

`ash
cd backend
pip install pytest
pytest tests
`

It checks the behavior of the pipeline on a small synthetic set. It is not a measure of clinical accuracy.

## Development Notes

- The backend validates request and response schemas with **Pydantic**.
- The orchestration graph is defined in `backend/app/graph.py`.
- The main API entry point is `backend/app/main.py`.
- Retrieval code lives in `backend/app/rag/`.
- Tooling for vitals, severity, plausibility, citations, and drug checks lives in `backend/app/tools/`.
- The frontend form and results display are implemented in `frontend/src/components/`.

## Troubleshooting

### Backend starts but frontend cannot connect

Make sure:

- the backend is running on port `8000`
- the frontend is running on port `5173`
- you started the frontend with `npm run dev`

### Chroma or embedding issues

If you change embedding configuration, delete the local Chroma directory and restart the backend so the collection can be rebuilt:

```bash
rm -rf backend/data/chroma
```

### API keys are missing

That is okay for a local demo. Set `USE_MOCK_LLM=true` and the project will still run with mock reasoning plus local fallback embeddings.

## Disclaimer

This project is an academic prototype created for CS 494. It is **not** a production medical device and must not be used for real clinical decision-making.