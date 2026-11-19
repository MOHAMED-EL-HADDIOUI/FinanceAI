# Load Balancer Request Flow Diagram

## High-Level Architecture

```
                                  ┌─────────────────────┐
                                  │   Global CDN        │
                                  │  (CloudFront)       │
                                  └──────────┬──────────┘
                                             │
                                             ▼
                          ┌─────────────────────────────────────┐
                          │     Load Balancer Middleware        │
                          │                                     │
                          │  1. Extract country code            │
                          │  2. Get/create session ID           │
                          │  3. Route to optimal backend        │
                          │  4. Track performance metrics       │
                          └──────────┬──────────────────────────┘
                                     │
                                     ▼
                          ┌─────────────────────────────────────┐
                          │    Load Balancer Service            │
                          │                                     │
                          │  • Geographic routing rules         │
                          │  • Weighted backend selection       │
                          │  • Health monitoring                │
                          │  • Circuit breaker                  │
                          │  • Rate limiting                    │
                          │  • Session management               │
                          └──────────┬──────────────────────────┘
                                     │
                 ┌───────────────────┼───────────────────┐
                 │                   │                   │
                 ▼                   ▼                   ▼
    ┌────────────────────┐ ┌────────────────┐ ┌────────────────┐
    │   North America    │ │     Europe     │ │  Asia Pacific  │
    │                    │ │                │ │                │
    │  ┌──────────────┐  │ │ ┌────────────┐ │ │ ┌────────────┐ │
    │  │   us-east    │  │ │ │  eu-west   │ │ │ │asia-north  │ │
    │  └──────────────┘  │ │ └────────────┘ │ │ └────────────┘ │
    │  ┌──────────────┐  │ │ ┌────────────┐ │ │ ┌────────────┐ │
    │  │   us-west    │  │ │ │ eu-central │ │ │ │asia-south  │ │
    │  └──────────────┘  │ │ └────────────┘ │ │ └────────────┘ │
    └────────────────────┘ └────────────────┘ └────────────────┘
```

## Request Flow Sequence

```
Client                 Middleware          Service              Backend
  │                        │                  │                    │
  │  1. HTTP Request       │                  │                    │
  │  (CF-IPCountry: US)    │                  │                    │
  ├───────────────────────>│                  │                    │
  │                        │                  │                    │
  │                        │  2. Extract      │                    │
  │                        │     Country &    │                    │
  │                        │     Session      │                    │
  │                        │                  │                    │
  │                        │  3. Route Request│                    │
  │                        ├─────────────────>│                    │
  │                        │                  │                    │
  │                        │                  │  4. Check Session │
  │                        │                  │     (cache hit?)  │
  │                        │                  │                    │
  │                        │                  │  5. Get Preferred │
  │                        │                  │     Backends      │
  │                        │                  │     (US: us-east, │
  │                        │                  │      us-west)     │
  │                        │                  │                    │
  │                        │                  │  6. Filter Healthy│
  │                        │                  │     & Available   │
  │                        │                  │                    │
  │                        │                  │  7. Score Backends│
  │                        │                  │     (load, time,  │
  │                        │                  │      reliability) │
  │                        │                  │                    │
  │                        │  8. Selected:    │                    │
  │                        │     us-east-1    │                    │
  │                        │<─────────────────│                    │
  │                        │                  │                    │
  │                        │  9. Set Cookie   │                    │
  │                        │     (session)    │                    │
  │                        │                  │                    │
  │                        │  10. Proxy to    │                    │
  │                        │      Backend     │                    │
  │                        ├────────────────────────────────────>│
  │                        │                  │                    │
  │                        │                  │                    │
  │                        │  11. Response    │                    │
  │                        │<────────────────────────────────────│
  │                        │                  │                    │
  │                        │  12. Track       │                    │
  │                        │      Metrics     │                    │
  │                        ├─────────────────>│                    │
  │                        │                  │                    │
  │  13. Response          │                  │                    │
  │  + Session Cookie      │                  │                    │
  │<───────────────────────│                  │                    │
  │                        │                  │                    │
```

## Backend Selection Algorithm

```
┌────────────────────────────────────────────────────────────┐
│                 Backend Selection Logic                     │
└────────────────────────────────────────────────────────────┘

Step 1: Get Preferred Backends
┌──────────────────────────────────────┐
│ Country: US                          │
│ Preferred: [us-east, us-west]        │
│ Fallback: [eu-west]                  │
└──────────────────────────────────────┘
                  │
                  ▼
Step 2: Filter Available Backends
┌──────────────────────────────────────┐
│ Filter criteria:                     │
│ • healthy = true                     │
│ • circuitBreakerOpen = false         │
│ • currentLoad < maxLoad              │
│ • not rate limited                   │
└──────────────────────────────────────┘
                  │
                  ▼
Step 3: Score Each Backend
┌──────────────────────────────────────┐
│ Backend: us-east-1                   │
│                                      │
│ Load Score (40%):                    │
│   = (1 - 45/1000) = 0.955            │
│   × 0.4 = 0.382                      │
│                                      │
│ Response Time Score (30%):           │
│   = (1 - 52/1000) = 0.948            │
│   × 0.3 = 0.284                      │
│                                      │
│ Reliability Score (30%):             │
│   = (1 - 50/5000) = 0.990            │
│   × 0.3 = 0.297                      │
│                                      │
│ Total Score = 0.963                  │
└──────────────────────────────────────┘
                  │
                  ▼
Step 4: Select Highest Score
┌──────────────────────────────────────┐
│ us-east-1: 0.963  ← Selected         │
│ us-west-1: 0.941                     │
└──────────────────────────────────────┘
```

## Health Check Flow

```
┌─────────────────────────────────────────────────────────────┐
│              Health Check Cycle (Every 30s)                  │
└─────────────────────────────────────────────────────────────┘

  Timer (30s)
      │
      ▼
┌──────────────┐
│ For Each     │
│ Backend      │
└──────┬───────┘
       │
       ▼
┌──────────────────────────────────┐
│ Send GET /health                 │
│ Timeout: 5s                      │
└──────┬───────────────────────────┘
       │
       ├─────────────────┬─────────────────┐
       │                 │                 │
       ▼                 ▼                 ▼
   Success           Timeout          Error
   200 OK           (5s limit)        (network)
       │                 │                 │
       ▼                 ▼                 ▼
┌──────────────┐   ┌──────────────┐  ┌──────────────┐
│ healthy=true │   │failureCount++│  │failureCount++│
│failureCount--│   └──────┬───────┘  └──────┬───────┘
└──────────────┘          │                 │
                          ▼                 ▼
                  ┌─────────────────────────────┐
                  │ if failureCount >= 3        │
                  │    healthy = false          │
                  └─────────────────────────────┘
```

## Circuit Breaker State Machine

```
┌─────────────────────────────────────────────────────────────┐
│                Circuit Breaker States                        │
└─────────────────────────────────────────────────────────────┘

                    ┌─────────┐
                    │ CLOSED  │ ◄─── Initial State
                    │         │      (Normal Operation)
                    └────┬────┘
                         │
              Failures >= 5 threshold
                         │
                         ▼
                    ┌─────────┐
                    │  OPEN   │
                    │         │
                    └────┬────┘
                         │
                  After 60s timeout
                         │
                         ▼
                    ┌─────────┐
                    │HALF-OPEN│
                    │         │
                    └────┬────┘
                         │
            ┌────────────┼────────────┐
            │                         │
      Success probe              Failure probe
            │                         │
            ▼                         ▼
       ┌─────────┐              ┌─────────┐
       │ CLOSED  │              │  OPEN   │
       └─────────┘              └─────────┘
```

## Session Persistence Flow

```
First Request (No Session):
┌──────────────────────────────────────────────────────────┐
│                                                          │
│  Request   ──> No Session Cookie                        │
│                      │                                   │
│                      ▼                                   │
│                Generate UUID                             │
│             (e.g., "abc-123-xyz")                        │
│                      │                                   │
│                      ▼                                   │
│               Route to Backend                           │
│                (e.g., us-east-1)                         │
│                      │                                   │
│                      ▼                                   │
│            Store Session Mapping                         │
│         Map["abc-123-xyz"] = "us-east-1"                 │
│                      │                                   │
│                      ▼                                   │
│         Response + Set-Cookie Header                     │
│    lb_session=abc-123-xyz; Secure; HttpOnly             │
│                                                          │
└──────────────────────────────────────────────────────────┘

Subsequent Requests (With Session):
┌──────────────────────────────────────────────────────────┐
│                                                          │
│  Request   ──> Session Cookie Present                   │
│              (lb_session=abc-123-xyz)                    │
│                      │                                   │
│                      ▼                                   │
│            Lookup Session Mapping                        │
│         Map["abc-123-xyz"] = "us-east-1"                 │
│                      │                                   │
│                      ▼                                   │
│            Check Backend Health                          │
│                      │                                   │
│         ┌────────────┴────────────┐                      │
│         ▼                         ▼                      │
│     Healthy                  Unhealthy                   │
│  (Use cached)              (Re-route)                    │
│         │                         │                      │
│         ▼                         ▼                      │
│  Route to us-east-1     Select new backend               │
│                                   │                      │
│                                   ▼                      │
│                        Update session mapping            │
│                                                          │
└──────────────────────────────────────────────────────────┘
```

## Rate Limiting Flow

```
┌─────────────────────────────────────────────────────────┐
│              Per-Backend Rate Limiting                   │
└─────────────────────────────────────────────────────────┘

Request arrives for backend "us-east-1"
              │
              ▼
    ┌──────────────────┐
    │ Check rate limit │
    │ for us-east-1    │
    └────────┬─────────┘
             │
      ┌──────┴──────┐
      │             │
      ▼             ▼
  No limit     Limit exists
  entry        (count, resetAt)
      │             │
      │             ▼
      │        ┌──────────────┐
      │        │ Current time │
      │        │ > resetAt?   │
      │        └──────┬───────┘
      │               │
      │         ┌─────┴─────┐
      │         │           │
      │         ▼           ▼
      │       Yes         No
      │    (Expired)   (Active)
      │         │           │
      ▼         ▼           ▼
    ┌─────────────┐   ┌──────────┐
    │ Create new  │   │ count >= │
    │ limit entry │   │ 1000?    │
    │ count = 1   │   └────┬─────┘
    │ resetAt =   │        │
    │ now + 60s   │   ┌────┴────┐
    └──────┬──────┘   │         │
           │          ▼         ▼
           │        Yes       No
           │    (Limited)  (Allowed)
           │          │         │
           │          │         ▼
           │          │    Increment
           │          │    counter
           │          │         │
           ▼          ▼         ▼
        Allow      Block     Allow
       Request    Request   Request
                     │
                     ▼
              Try fallback
               backends
```

## Metrics Collection

```
┌─────────────────────────────────────────────────────────┐
│                   Metrics Flow                           │
└─────────────────────────────────────────────────────────┘

Every Request:
  │
  ├─> Increment totalRequests
  │
  ├─> Record backend assignment
  │   └─> backend.currentLoad++
  │   └─> backendStats[id].totalRequests++
  │
  ├─> Track session
  │   └─> activeSessions = sessions.size
  │
  └─> (wait for response)
       │
       ├─> Record duration
       ├─> Record success/failure
       │   ├─> Success: successfulRequests++
       │   └─> Failure: failedRequests++
       │
       ├─> Update averageResponseTime
       │   = (old_avg * (n-1) + new_time) / n
       │
       └─> Release backend
           └─> backend.currentLoad--

Health Checks (every 30s):
  │
  └─> Update backend.healthy
      └─> Recalculate:
          ├─> stats.healthyBackends
          └─> stats.unhealthyBackends
```

---

## Legend

```
┌─────────┐
│ Process │  = Decision/Action
└─────────┘

    │
    ▼        = Flow Direction

┌───┴───┐
│       │    = Branch/Split
▼       ▼

───────>     = Data/Request Flow

```
