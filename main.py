from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import JSONResponse
import time
import asyncio
import random

app = FastAPI()

# --- MANDATORY STUDENT ID MIDDLEWARE ---
@app.middleware("http")
async def add_student_id_header(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Student-ID"] = "BSCS23073"
    return response

# --- CIRCUIT BREAKER IMPLEMENTATION ---
class CircuitBreaker:
    def __init__(self, failure_threshold=3, recovery_timeout=10):
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self.failure_count = 0
        self.last_failure_time = 0
        self.state = "CLOSED"  # CLOSED, OPEN, HALF-OPEN

    async def call(self, func, *args, **kwargs):
        if self.state == "OPEN":
            if time.time() - self.last_failure_time > self.recovery_timeout:
                print("Circuit Breaker: Switching to HALF-OPEN")
                self.state = "HALF-OPEN"
            else:
                raise HTTPException(status_code=503, detail="Circuit Breaker: OPEN (Service Unavailable)")

        try:
            result = await func(*args, **kwargs)
            
            if self.state == "HALF-OPEN":
                print("Circuit Breaker: Success in HALF-OPEN. Closing circuit.")
                self.state = "CLOSED"
                self.failure_count = 0
            
            return result
        except Exception as e:
            self.failure_count += 1
            self.last_failure_time = time.time()
            
            if self.failure_count >= self.failure_threshold:
                print(f"Circuit Breaker: Failure threshold reached. Opening circuit.")
                self.state = "OPEN"
            
            raise e

# Initialize Circuit Breaker
llm_breaker = CircuitBreaker(failure_threshold=3, recovery_timeout=15)

# --- MOCK LLM SERVICE ---
async def mock_llm_api(slow: bool = False):
    if slow:
        # Simulate a 60-second timeout/delay that would block naive servers
        await asyncio.sleep(10) # Reduced to 10 for demo purposes, but enough to feel it
        raise HTTPException(status_code=504, detail="LLM Gateway Timeout")
    
    # Simulate a healthy response
    return {"response": "This is a successful AI generated response."}

# --- ROUTES ---

@app.get("/")
def read_root():
    return {"message": "StudySync API is running", "status": "Healthy"}

@app.get("/llm/naive")
async def llm_naive(fail: bool = False):
    """
    Demonstrates the failure: This route will wait for the slow LLM
    and eventually time out, blocking resources.
    """
    return await mock_llm_api(slow=fail)

@app.get("/llm/resilient")
async def llm_resilient(fail: bool = False):
    """
    Demonstrates the fix: Uses a Circuit Breaker to fail fast
    and provide a fallback once the threshold is met.
    """
    try:
        return await llm_breaker.call(mock_llm_api, slow=fail)
    except HTTPException as e:
        if e.status_code == 503:
            return JSONResponse(
                status_code=200, 
                content={
                    "response": "Fallback: The AI is currently unavailable due to high latency. Using cached response.",
                    "note": "Circuit Breaker is OPEN"
                }
            )
        raise e

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
