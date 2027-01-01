# Travel Support Multi-Agent System

A travel and tourism customer support chat application built with LangGraph and FastAPI. A supervisor routes each question to a specialised workflow, with live web search, session memory, safety guardrails and human approval for booking actions.

## Features

- **Multi-agent routing:** a supervisor sends each request to Support, Booking, Research or Approval.
- **Live web research:** current information (visa rules, baggage policies, flight status) is retrieved with [Ateve](https://ateve.ai/) web search and answered with numbered citations.
- **Session memory:** Pinecone stores conversation turns and recalls up to four relevant ones per question.
- **Guardrails:** NVIDIA NeMo Guardrails checks user input and generated answers.
- **Human-in-the-loop:** booking, cancellation and change requests pause for approval or rejection.
- **Evidence comparison:** optionally compare answers and token usage for search highlights against full text.

## Architecture

```mermaid
flowchart TD
    U[Chat UI] --> F[FastAPI]
    F --> G[Input guardrails]
    G -->|Blocked| X[Blocked response]
    G -->|Passed| M[Recall session memory]
    M --> S[Supervisor]
    S --> A[Support]
    S --> B[Booking]
    S --> R[Research]
    S --> H[Approval]
    R --> W[Ateve web search]
    W --> L[Response]
    A --> L
    B --> L
    L --> O[Output guardrails]
    O -->|Blocked| X
    O -->|Passed| V[Save to memory]
    H --> D{Approve or reject}
    D --> C[Fixed confirmation]
    C --> V
```

Direct booking actions are detected with a pattern check and sent to Approval; other requests are classified by the LLM.

## Tech stack

| Area | Tools |
|---|---|
| Agent orchestration | LangGraph, LangChain |
| LLM | Groq `openai/gpt-oss-120b` (default), DeepSeek (optional) |
| Web search | Ateve Search API |
| Safety | NVIDIA NeMo Guardrails |
| Vector memory | Pinecone (serverless, cosine) |
| Embeddings | `sentence-transformers/all-MiniLM-L6-v2` (384 dimensions, runs on CPU) |
| Backend | FastAPI, Uvicorn |
| Frontend | Jinja2, HTML, CSS, JavaScript |
| Deployment | Docker, GitHub Actions, Amazon ECR, Amazon EC2 |

## Project structure

```text
app/
  agents.py        Supervisor, specialist agents and approval node
  config.py        Environment and LLM provider setup
  graph.py         LangGraph workflow and result handling
  main.py          FastAPI app and endpoints
  services/        Web search, memory and guardrail integrations
  static/          JavaScript and CSS
  templates/       Chat page
guardrails/        NeMo Guardrails configuration and prompts
.github/workflows/ CI/CD pipeline
Dockerfile
requirements.txt
```

## Getting started

### Prerequisites

- Python 3.13 (matches `pyproject.toml`; the Docker image uses 3.12 with `requirements.txt`)
- API keys for Groq, Pinecone and Ateve

### Install

```bash
git clone https://github.com/sahilshirodkar30/Travel-Tourism-Customer-Support-Multi-Agent-System.git
cd Travel-Tourism-Customer-Support-Multi-Agent-System
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### Configure

Create a `.env` file in the project root:

```dotenv
GROQ_API_KEY=your_groq_api_key
PINECONE_API_KEY=your_pinecone_api_key
ATEVE_API_KEY=your_ateve_api_key

# Optional (defaults shown)
LLM_PROVIDER=groq
GROQ_MODEL=openai/gpt-oss-120b
PINECONE_INDEX_NAME=travel-support-memory-minilm
PINECONE_CLOUD=aws
PINECONE_REGION=us-east-1
```

To use DeepSeek for the agents, set `LLM_PROVIDER=deepseek` and `DEEPSEEK_API_KEY`. Guardrails still use Groq, so `GROQ_API_KEY` is always required.

The Pinecone index is created on startup if it does not exist.

### Run

```bash
uvicorn app.main:app --reload
```

Open http://127.0.0.1:8000. API docs are at `/docs`.

### Run with Docker

```bash
docker build -t travel-support .
docker run --env-file .env -p 8000:8000 travel-support
```

## Example prompts

| Prompt | Route |
|---|---|
| What should I pack for a long-haul flight? | Support |
| How do I change a hotel reservation? | Booking guidance |
| What are the visa requirements for an Indian citizen visiting Japan? | Research |
| Cancel my flight reservation. | Human approval |

## API

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/` | Chat page; sets the session cookie |
| POST | `/api/chat` | Body: `{"question": "...", "compare": false}` |
| POST | `/api/approve` | Body: `{"approved": true, "approval_id": "..."}` |

Call `GET /` first, because both POST endpoints require the session cookie.

## CI/CD

A push to `main` (except README-only changes) runs `.github/workflows/cicd.yaml`:

1. **Integration:** compiles the Python code.
2. **Build:** builds the image, runs an import smoke test and pushes it to Amazon ECR.
3. **Deploy:** a self-hosted runner on EC2 pulls the image, starts it, checks its health and rolls back to the previous container if the check fails.

Setup required:

- An ECR repository named `travelagent`
- An EC2 instance with Docker, an IAM role that can pull from ECR, and a self-hosted runner labelled `travelmultiagent-ec2`
- A GitHub environment named `production`
- Secrets: `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, `AWS_REGION`, `GROQ_API_KEY`, `PINECONE_API_KEY`, `ATEVE_API_KEY`
- Optional variables: `LLM_PROVIDER`, `GROQ_MODEL`, `PINECONE_INDEX_NAME`, `PINECONE_CLOUD`, `PINECONE_REGION`

## Limitations

- No airline, hotel or payment system is connected. Approving a request does not change any booking.
- Sessions, pending approvals and checkpoints are held in memory, so a restart clears them and the app runs as a single worker.
- There is no user authentication, rate limiting or HTTPS.
- Conversation text is stored in Pinecone, so avoid entering sensitive personal data.
- Verify important travel information with official providers.

## License

[Apache License 2.0](LICENSE)
