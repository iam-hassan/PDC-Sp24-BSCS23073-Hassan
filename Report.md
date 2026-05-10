# Part 1: Analysis of the Distributed System Failures

## 1. Synchronization Issues: The Lost Update Anomaly
The "Lost Update" anomaly in StudySync occurs because the application follows a **Last-Write-Wins (LWW)** strategy without any concurrency control. 
- **Root Cause:** When two users open the same document, both fetch the same initial state (e.g., Version A). User 1 submits a change. The database updates the record to Version B. Meanwhile, User 2 (who still has Version A in their local state) submits their change. The database, unaware that User 2 is working on stale data, simply overwrites Version B with User 2's data.
- **Location:** This occurs at the **Database-API interface** during the `UPDATE` operation, where the application fails to verify if the record has been modified between the `READ` and `WRITE` phases.

## 2. Coordination Issues: Webhook Delivery Failures
The inconsistency in subscription status arises from the **At-Most-Once delivery** semantics often found in naive webhook implementations.
- **Root Cause:** When Clerk sends a webhook for a cancellation, it expects an HTTP 200 response. If the StudySync server is down or a network blip occurs, the HTTP request fails. Without a **Retry Mechanism** or an **Idempotency Layer**, the backend never processes the "cancel" event. Because the system is "event-driven" but lacks "event-durability," the database remains in the "Premium" state indefinitely, while the source of truth (Clerk) has already changed.
- **State Inconsistency:** This is a violation of **Eventual Consistency**.

## 3. Fault Tolerance: Synchronous Blocking and Cascading Failure
The application hangs because it lacks a **Timeout and Isolation strategy** for external dependencies.
- **Root Cause:** FastAPI (and most Python web frameworks) handles requests in a thread pool (for `def` routes) or an event loop (for `async def` routes). When the LLM API takes 60 seconds to respond, the specific thread/task remains occupied. As more users request LLM features, all available threads/workers become "blocked" waiting for the slow API.
- **Single Point of Failure:** The LLM API is acting as a bottleneck. Once the request queue fills up, the server can no longer accept *any* requests (even those not involving the LLM), leading to a total system outage.

---

# Part 2: Architectural Design for Resilience

## 1. Synchronization: Optimistic Locking
To solve the Lost Update, we will implement **Optimistic Locking** using a versioning scheme.
- **Solution:** Add a `version` column to the document table. When a client reads a document, they receive the `version` ID. When updating, the client must send the version they edited.
- **Logic:** `UPDATE documents SET content = :new_content, version = version + 1 WHERE id = :id AND version = :old_version`.
- **Outcome:** If the version has changed, the query updates 0 rows, and the API returns a `409 Conflict`, allowing the user to merge changes.

### UML Sequence Diagram (Concurrent Update)
```mermaid
sequenceDiagram
    participant U1 as User 1
    participant U2 as User 2
    participant API as FastAPI Backend
    participant DB as Database

    U1->>API: GET Document (ID: 1)
    API->>DB: SELECT * FROM docs WHERE id=1
    DB-->>API: {content: "Hello", version: 1}
    API-->>U1: {content: "Hello", version: 1}

    U2->>API: GET Document (ID: 1)
    API->>DB: SELECT * FROM docs WHERE id=1
    DB-->>API: {content: "Hello", version: 1}
    API-->>U2: {content: "Hello", version: 1}

    U1->>API: UPDATE Document (content: "Hi!", version: 1)
    API->>DB: UPDATE docs SET content="Hi!", version=2 WHERE id=1 AND version=1
    DB-->>API: SUCCESS (1 row affected)
    API-->>U1: 200 OK

    U2->>API: UPDATE Document (content: "Hey", version: 1)
    API->>DB: UPDATE docs SET content="Hey", version=2 WHERE id=1 AND version=1
    DB-->>API: FAILURE (0 rows affected - Version is now 2)
    API-->>U2: 409 Conflict (Please refresh)
```

## 2. Coordination: Fault-Tolerant Webhook Handler
We will implement an **Idempotency-aware Message Queue**.
- **Idempotency Keys:** Every Clerk event has a unique ID. We store these IDs in a `processed_events` table. If the same event arrives twice (due to retries), we ignore it.
- **Dead Letter Queue (DLQ):** If a webhook fails repeatedly, it is moved to a DLQ for manual inspection or secondary retry logic, ensuring no event is ever truly "dropped."

## 3. Fault Tolerance: Circuit Breaker & Fallback
To prevent the LLM from crashing the whole system, we implement a **Circuit Breaker**.
- **Closed State:** Requests flow to the LLM normally.
- **Open State:** If 50% of requests fail or time out, the circuit "opens." Subsequent requests bypass the LLM entirely and return a **Fallback Response** (e.g., "AI is currently busy, please try again in a moment").
- **Half-Open:** After a timeout period, the system allows one trial request to see if the LLM is healthy.

## 4. CAP Theorem Trade-offs
In these designs, we are prioritizing:
- **Consistency over Availability (Sync):** By using Optimistic Locking, we ensure data integrity (Consistency) even if it means some users occasionally get an error and must retry (slightly reduced Availability during high contention).
- **Availability over Latency (Fault Tolerance):** The Circuit Breaker ensures the system stays "Up" (Availability) by failing fast. We trade the "Correctness/Completeness" of an AI response for the "Responsiveness" of the rest of the application.
- **Consistency (Coordination):** The webhook fix aims for **Eventual Consistency**, ensuring that while the systems might be out of sync for a few seconds, they will eventually reach the same state.
