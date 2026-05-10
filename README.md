Hassan | BSCS23073

# PDC Assignment 2: Resilient Distributed Systems

This repository contains the solution for PDC Assignment 2, focusing on building resilient distributed systems using FastAPI.

## Project Structure
- `Report.md`: Contains Part 1 (Analysis) and Part 2 (Design/Sequence Diagram).
- `main.py`: FastAPI backend implementation featuring:
    - **Custom Middleware**: Injects `X-Student-ID` header into every response.
    - **Circuit Breaker (Problem 3)**: A robust implementation to handle external LLM API failures.
    - **Mock LLM Service**: Simulates latency and failures.
- `simulate.py`: A testing script that demonstrates the system failure (naive) and the system success (resilient).

## How to Run

### 1. Prerequisites
- Python 3.8+
- Install dependencies:
```bash
pip install fastapi uvicorn requests
```

### 2. Start the Backend
Run the FastAPI server:
```bash
python main.py
```
The server will start at `http://127.0.0.1:8000`.

### 3. Run the Simulation
Open another terminal and run the simulation script to see the Circuit Breaker in action:
```bash
python simulate.py
```

## Problem Solved: Fault Tolerance (Circuit Breaker)
I chose to implement **Problem 3**.
- **The Issue**: Synchronous calls to a slow LLM API block the server, leading to cascading failures.
- **The Fix**: A Circuit Breaker pattern. When the failure threshold is met (3 failed/slow requests), the circuit opens and immediately returns a "Fallback" response without attempting to call the broken service. This protects system resources and maintains availability.

## Custom Header Verification
Every response from this API includes the header `X-Student-ID: BSCS23073`.
- Verification command: `curl -I http://127.0.0.1:8000/`
