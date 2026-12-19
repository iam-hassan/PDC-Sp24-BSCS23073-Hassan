# Resilient Distributed Systems — FastAPI Circuit Breaker

![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![Python](https://img.shields.io/badge/Python-3.8+-3776AB?logo=python&logoColor=white)

**Parallel and Distributed Computing — Assignment 2** · Hassan (BSCS23073)

A small FastAPI service that shows how a circuit breaker protects an application from a slow or failing external LLM API. The repository includes the design report, a mock LLM dependency with configurable latency and failures, and a simulation script that contrasts a naive client with a resilient one.

## What's inside

- **`main.py`** — FastAPI backend with:
  - custom middleware that adds an `X-Student-ID` header to every response
  - a **circuit breaker** around calls to the external service
  - a **mock LLM endpoint** that simulates latency and random failures
- **`simulate.py`** — exercises both the naive path and the resilient path so the behaviour difference is visible
- **`Report.md` / `Report.pdf`** — Part 1 analysis and Part 2 design with sequence diagrams

## Circuit breaker states

```text
            failure threshold reached
 CLOSED ──────────────────────────────► OPEN
   ▲                                     │
   │ successful probe          cooldown expires
   │                                     ▼
   └──────────────────────────────── HALF-OPEN
```

- **CLOSED** — requests flow through; consecutive failures are counted.
- **OPEN** — calls fail fast without touching the downstream service.
- **HALF-OPEN** — after the cooldown, a limited probe decides whether to close again.

## Getting started

### Prerequisites

- Python 3.8+
- `pip install fastapi uvicorn requests`

### Start the backend

```bash
python main.py
```

The API listens on `http://127.0.0.1:8000`.

### Run the simulation

With the server running in one terminal:

```bash
python simulate.py
```

The script runs the naive flow and the circuit-breaker flow, printing timings and outcomes so the difference in behaviour (fast failures vs. repeated timeouts) is easy to compare.

## API sketch

| Method | Path | Description |
| --- | --- | --- |
| `GET` | `/` | Health / service info |
| `GET`/`POST` | LLM routes | Call the mock LLM through the naive and resilient clients |

> Exact paths are defined in `main.py`; check the route decorators there if you change the port or prefix.

## Project structure

```text
PDC-Sp24-BSCS23073-Hassan/
├── main.py        # FastAPI app, middleware, circuit breaker, mock LLM
├── simulate.py    # Failure vs. resilience demonstration
├── Report.md      # Written analysis and design
└── Report.pdf     # Printable version of the report
```

## Notes

- The mock LLM lives in the same process so the project runs without any API key.
- The `X-Student-ID` header is an assignment requirement and is applied globally through middleware.
