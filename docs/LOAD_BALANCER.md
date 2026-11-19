# Load Balancer Documentation

## Overview

The FinanceAI load balancer provides intelligent request routing across multiple backend instances with geographic distribution, health monitoring, session persistence, and automatic failover.

## Features

### 1. Geographic Routing
Routes requests to the nearest backend based on user location:
- **North America**: us-east, us-west
- **Europe**: eu-west, eu-central
- **Asia Pacific**: asia-northeast, asia-southeast
- **South Asia**: asia-south
- **Oceania**: aus-southeast
- **South America**: sa-east

### 2. Load Balancing Algorithm
Uses weighted least connections with multiple factors:
- **Current Load** (40%): Prefers backends with lower load
- **Response Time** (30%): Prefers faster backends
- **Reliability** (30%): Prefers backends with fewer failures

### 3. Health Monitoring
- Automated health checks every 30 seconds
- Configurable timeout and retry settings
- Automatic backend removal when unhealthy
- Automatic backend restoration when recovered

### 4. Session Persistence
- Cookie-based session affinity
- Configurable TTL (default: 1 hour)
- Secure, httpOnly cookies
- Fallback routing when backend unavailable

### 5. Circuit Breaker
- Protects against cascading failures
- Opens after 5 consecutive failures
- Auto-closes after 1 minute timeout
- Prevents requests to failing backends

### 6. Rate Limiting
- Per-backend rate limiting
- 1000 requests per minute per backend
- Automatic overflow to other backends
- Configurable window and limits

### 7. Failover & Retry
- Automatic failover to backup regions
- Exponential backoff retry strategy
- Maximum 3 retry attempts
- 1 second base retry delay

## Architecture

```
┌─────────────┐
│   Client    │
└──────┬──────┘
       │
       ▼
┌─────────────────────────────────┐
│   Load Balancer Middleware      │
│  - Country Detection            │
│  - Session Management           │
│  - Backend Selection            │
└──────┬──────────────────────────┘
       │
       ▼
┌─────────────────────────────────┐
│  Load Balancer Service          │
│  - Geographic Routing           │
│  - Health Checks                │
│  - Circuit Breaker              │
│  - Rate Limiting                │
│  - Metrics Collection           │
└──────┬──────────────────────────┘
       │
       ▼
┌──────────────────────────────────┐
│        Backend Instances         │
│                                  │
│  ┌─────────┐  ┌─────────┐      │
│  │ us-east │  │ us-west │      │
│  └─────────┘  └─────────┘      │
│                                  │
│  ┌─────────┐  ┌─────────┐      │
│  │ eu-west │  │eu-central│     │
│  └─────────┘  └─────────┘      │
│                                  │
│         ... (more regions)       │
└──────────────────────────────────┘
```

## Configuration

### Environment Variables

```bash
# Backend URLs (default: localhost for development)
BACKEND_US_EAST=http://us-east.example.com
BACKEND_US_WEST=http://us-west.example.com
BACKEND_EU_WEST=http://eu-west.example.com
BACKEND_EU_CENTRAL=http://eu-central.example.com
BACKEND_ASIA_NORTHEAST=http://asia-northeast.example.com
BACKEND_ASIA_SOUTHEAST=http://asia-southeast.example.com
BACKEND_ASIA_SOUTH=http://asia-south.example.com
BACKEND_AUS_SOUTHEAST=http://aus-southeast.example.com
BACKEND_SA_EAST=http://sa-east.example.com
```

### Load Balancer Config

```typescript
// backend/src/config/loadbalancer.config.ts

// Health check settings
HEALTH_CHECK_CONFIG = {
  interval: 30000,      // 30 seconds
  timeout: 5000,        // 5 seconds
  retries: 3,
  unhealthyThreshold: 3,
  healthyThreshold: 2,
}

// Session settings
SESSION_CONFIG = {
  enabled: true,
  ttl: 3600,           // 1 hour
  cookieName: 'lb_session',
  secure: true,
  httpOnly: true,
  sameSite: 'strict',
}

// Failover settings
FAILOVER_CONFIG = {
  enabled: true,
  maxRetries: 3,
  retryDelay: 1000,    // 1 second
  backoff: 'exponential',
  circuitBreakerThreshold: 5,
  circuitBreakerTimeout: 60000, // 1 minute
}

// Rate limit settings
RATE_LIMIT_CONFIG = {
  enabled: true,
  windowMs: 60000,     // 1 minute
  maxRequests: 1000,
  perBackend: true,
}
```

## Usage

### Initialize Load Balancer

```typescript
import { initializeLoadBalancer } from './scripts/init-loadbalancer';

// Initialize with default backends
const loadBalancer = await initializeLoadBalancer();
```

### Apply Middleware

```typescript
import { loadBalancerMiddleware } from './middleware/loadbalancer.middleware';
import express from 'express';

const app = express();

// Apply load balancer middleware
app.use(loadBalancerMiddleware());

// Your routes here
app.get('/api/*', (req, res) => {
  // Request is automatically routed through load balancer
  // Backend info available in req.backend
});
```

### Manual Routing

```typescript
import { LoadBalancerService } from './services/loadbalancer.service';

const loadBalancer = container.resolve(LoadBalancerService);

// Route request
const backend = await loadBalancer.routeRequest(
  sessionId,    // Session ID (null for new session)
  'US',         // Country code
  userId        // Optional user ID
);

console.log(`Routed to ${backend.id} in ${backend.region}`);

// ... handle request ...

// Release backend
await loadBalancer.releaseBackend(
  backend.id,
  true,         // Success flag
  150           // Response time in ms
);
```

## API Endpoints

### GET /api/loadbalancer/status
Get load balancer status and overview.

**Response:**
```json
{
  "success": true,
  "data": {
    "status": "operational",
    "stats": {
      "totalRequests": 10000,
      "activeSessions": 150,
      "healthyBackends": 8,
      "unhealthyBackends": 1
    },
    "backends": [...]
  }
}
```

### GET /api/loadbalancer/backends
List all backends with statistics.

**Response:**
```json
{
  "success": true,
  "data": {
    "backends": [
      {
        "id": "us-east-1",
        "region": "us-east",
        "healthy": true,
        "currentLoad": 45,
        "maxLoad": 1000,
        "responseTime": 52,
        "circuitBreakerOpen": false,
        "metrics": {
          "totalRequests": 5000,
          "successfulRequests": 4950,
          "failedRequests": 50,
          "averageResponseTime": 55
        }
      }
    ]
  }
}
```

### GET /api/loadbalancer/backends/:backendId
Get statistics for specific backend.

### GET /api/loadbalancer/backends/healthy
List only healthy backends.

### GET /api/loadbalancer/metrics
Get aggregated load balancer metrics.

**Response:**
```json
{
  "success": true,
  "data": {
    "overview": {
      "totalRequests": 10000,
      "activeSessions": 150,
      "healthyBackends": 8,
      "unhealthyBackends": 1,
      "totalBackends": 9
    },
    "performance": {
      "averageResponseTime": 65,
      "successRate": 99.2,
      "totalSuccessfulRequests": 9920,
      "totalFailedRequests": 80
    },
    "backends": [...]
  }
}
```

### DELETE /api/loadbalancer/sessions/:sessionId
Clear specific session.

### GET /api/loadbalancer/health
Health check endpoint for monitoring.

## Monitoring

### Metrics to Track

1. **Request Metrics**
   - Total requests
   - Success rate
   - Average response time
   - Requests per second

2. **Backend Metrics**
   - Healthy/unhealthy count
   - Current load per backend
   - Response time per backend
   - Failure rate per backend

3. **Session Metrics**
   - Active sessions
   - Session duration
   - Session reuse rate

4. **Circuit Breaker Metrics**
   - Open circuits
   - Half-open circuits
   - Circuit state changes

### Health Check

```bash
# Check load balancer health
curl http://localhost:3000/api/loadbalancer/health

# Expected response (healthy)
{
  "success": true,
  "data": {
    "status": "healthy",
    "healthyBackends": 8,
    "totalBackends": 9,
    "timestamp": "2024-01-15T10:30:00.000Z"
  }
}
```

## Testing

### Run Tests

```bash
# Run all load balancer tests
npm test -- loadbalancer

# Run with coverage
npm test -- loadbalancer --coverage

# Run specific test suite
npm test -- loadbalancer.service.test.ts
```

### Manual Testing

```bash
# Initialize load balancer
npm run init-loadbalancer

# Test routing
curl -H "CF-IPCountry: US" http://localhost:3000/api/test
curl -H "CF-IPCountry: GB" http://localhost:3000/api/test
curl -H "CF-IPCountry: JP" http://localhost:3000/api/test

# Test session persistence
curl -c cookies.txt http://localhost:3000/api/test
curl -b cookies.txt http://localhost:3000/api/test

# Test failover (stop a backend and observe routing)
```

## Troubleshooting

### No backends available
**Cause**: All backends are unhealthy or circuit breakers are open.

**Solution**:
1. Check backend health: `GET /api/loadbalancer/backends`
2. Review backend logs for errors
3. Verify network connectivity
4. Check circuit breaker status
5. Restart unhealthy backends

### Session not persisting
**Cause**: Cookie not being set or accepted.

**Solution**:
1. Verify `SESSION_CONFIG.enabled` is true
2. Check browser accepts cookies
3. Verify domain/secure settings match environment
4. Review cookie configuration in browser DevTools

### High latency
**Cause**: Suboptimal backend selection or overloaded backends.

**Solution**:
1. Review metrics: `GET /api/loadbalancer/metrics`
2. Check backend load distribution
3. Add more backend instances if consistently high
4. Adjust load balancing weights
5. Optimize backend response times

### Circuit breaker constantly opening
**Cause**: Backend instability or too low threshold.

**Solution**:
1. Investigate backend errors
2. Increase circuit breaker threshold if appropriate
3. Increase timeout if network latency is high
4. Review backend capacity and scaling

### Geographic routing not working
**Cause**: Country detection failing.

**Solution**:
1. Verify CloudFlare or geographic headers present
2. Check `CF-IPCountry` header value
3. Add fallback country detection method
4. Review geographic rules configuration

## Best Practices

1. **Always use session persistence** for stateful applications
2. **Monitor circuit breaker events** - they indicate backend issues
3. **Set appropriate health check intervals** - balance between detection speed and backend load
4. **Use geographic routing** to minimize latency
5. **Configure rate limits** per backend capacity
6. **Test failover scenarios** regularly
7. **Monitor metrics continuously** for early issue detection
8. **Keep backup backends** in each region
9. **Use exponential backoff** for retries
10. **Log all routing decisions** for debugging

## Security Considerations

1. **Cookie Security**
   - Always use `secure: true` in production
   - Enable `httpOnly` to prevent XSS
   - Use `sameSite: 'strict'` for CSRF protection

2. **Rate Limiting**
   - Prevent backend overload
   - Detect and mitigate DDoS attacks
   - Apply per-IP rate limiting in addition to per-backend

3. **Health Check Endpoints**
   - Secure health check endpoints
   - Don't expose sensitive information
   - Use authentication for admin endpoints

4. **Backend Communication**
   - Use HTTPS for all backend communication
   - Implement mutual TLS when possible
   - Validate backend certificates

## Performance Tips

1. **Backend Selection**
   - Cache backend selection results when appropriate
   - Use weighted algorithms for optimal distribution
   - Consider response time in selection

2. **Health Checks**
   - Use lightweight health check endpoints
   - Adjust interval based on backend count
   - Cache health status with short TTL

3. **Session Management**
   - Use short TTLs when possible
   - Clean up expired sessions regularly
   - Consider distributed session store for scale

4. **Metrics Collection**
   - Aggregate metrics asynchronously
   - Use sampling for high-volume metrics
   - Offload to dedicated monitoring service

## Support

For issues or questions:
- GitHub Issues: https://github.com/yourusername/financeai/issues
- Documentation: docs/LOAD_BALANCER.md
- Email: support@financeai.com
