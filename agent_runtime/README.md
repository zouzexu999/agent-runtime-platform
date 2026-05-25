# Customer Support Agent Runtime MVP

This project is an interview-ready MVP for an enterprise customer-support Agent Runtime.

## Features

- Agent Loop: `LLM -> tool_call -> tool_result -> LLM`
- Tool Registry with schemas, retry, timeout, and handlers
- Mock RAG: search support docs
- Mock order query
- Ticket creation and status updates
- Session memory abstraction
- Context compaction for old tool results
- Trace logging in SQLite
- Lightweight MessageBus with `request_id`

## Run

```bash
pip install -r requirements.txt
uvicorn agent_runtime.app.main:app --port 8000
```

If you are using the repository-local virtual environment on Windows:

```bash
venv\Scripts\python -m uvicorn agent_runtime.app.main:app --port 8000
```

## Gemini

Create a `.env` file in the repository root:

```env
GEMINI_API_KEY=your_key
GEMINI_MODEL=gemini-2.5-flash
AGENT_HTTP_PROXY=http://127.0.0.1:7897
```

Then call `/chat` with `fake: false` and `provider: "gemini"` to use the real Gemini API.
`AGENT_HTTP_PROXY` is optional, but useful on Windows because Python HTTP clients may not read the system proxy setting automatically.

## Demo

```bash
curl -X POST http://127.0.0.1:8000/chat ^
  -H "Content-Type: application/json" ^
  -d "{\"session_id\":\"s1\",\"user_id\":\"u_001\",\"message\":\"order O1001 refund has not arrived, please check and create a ticket\",\"fake\":true}"
```

Expected response includes:

```json
{
  "answer": "...",
  "ticket_id": "T...",
  "trace_id": "tr_..."
}
```

## API

- `GET /health`
- `POST /chat`
- `GET /tickets/{ticket_id}`
- `PATCH /tickets/{ticket_id}`

## Interview Talking Points

This is not a normal RAG chatbot. The runtime lets the model decide whether to search docs, query orders, create tickets, or stop with a final answer.

Guardrails include:

- maximum iterations
- duplicate tool-call detection
- tool timeout
- retry
- trace logging
- deterministic context compaction

The MVP uses SQLite and mock JSON data for fast local demonstration. The boundaries are designed so SQLite can be replaced by MySQL, mock RAG can be replaced by a vector database, and the in-memory session store can be replaced by Redis.
