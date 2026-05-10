import requests
import time
import concurrent.futures

BASE_URL = "http://127.0.0.1:8000"

def test_endpoint(endpoint, fail=False):
    start_time = time.time()
    try:
        response = requests.get(f"{BASE_URL}{endpoint}?fail={fail}", timeout=15)
        duration = time.time() - start_time
        print(f"[{endpoint}] Status: {response.status_code} | Time: {duration:.2f}s | Response: {response.json().get('response', response.json().get('detail'))}")
        return response
    except Exception as e:
        duration = time.time() - start_time
        print(f"[{endpoint}] Request Failed after {duration:.2f}s: {e}")
        return None

def run_simulation():
    print("--- 1. Testing Naive Implementation (Wait and Timeout) ---")
    # This will take a long time and might block if we did many
    test_endpoint("/llm/naive", fail=True)
    
    print("\n--- 2. Testing Resilient Implementation (Circuit Breaker) ---")
    print("Failing 3 times to trigger the circuit...")
    for i in range(3):
        print(f"Attempt {i+1}:")
        test_endpoint("/llm/resilient", fail=True)
    
    print("\nCircuit should be OPEN now. Requests should fail FAST with fallback.")
    for i in range(3):
        print(f"Fast Fallback Attempt {i+1}:")
        test_endpoint("/llm/resilient", fail=True)

    print("\n--- 3. Checking for Custom Header ---")
    response = requests.get(BASE_URL + "/")
    student_id = response.headers.get("X-Student-ID")
    print(f"X-Student-ID Header Found: {student_id}")

if __name__ == "__main__":
    try:
        # Check if server is up
        requests.get(BASE_URL)
        run_simulation()
    except requests.exceptions.ConnectionError:
        print("ERROR: FastAPI server is not running. Please run 'python main.py' first in a separate terminal.")
