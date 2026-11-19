# Load Balancer Setup Guide

## Quick Start

### 1. Install Dependencies

```bash
cd backend
npm install
```

### 2. Configure Environment

```bash
# Copy example environment file
cp ../.env.example ../.env

# Enable load balancer
# Edit .env and set:
LOAD_BALANCER_ENABLED=true

# Configure backend URLs (optional - defaults to localhost for development)
BACKEND_US_EAST=http://localhost:3001
BACKEND_US_WEST=http://localhost:3002
# ... etc
```

### 3. Start the Server

```bash
# Development mode
npm run dev

# Production mode
npm run build
npm start
```

### 4. Test Load Balancer

```bash
# Check health
curl http://localhost:3000/health

# Check load balancer status (requires admin auth)
curl http://localhost:3000/api/loadbalancer/status

# Test geographic routing
curl -H "CF-IPCountry: US" http://localhost:3000/api/test
curl -H "CF-IPCountry: GB" http://localhost:3000/api/test
curl -H "CF-IPCountry: JP" http://localhost:3000/api/test
```

## Development Setup

### Running Multiple Backend Instances Locally

For testing, you can run multiple backend instances on different ports:

```bash
# Terminal 1 - Main instance (with load balancer)
PORT=3000 npm run dev

# Terminal 2 - US East backend
PORT=3001 npm run dev

# Terminal 3 - US West backend
PORT=3002 npm run dev

# Terminal 4 - EU West backend
PORT=3003 npm run dev
```

### Mock Backend for Testing

Create a simple mock backend:

```typescript
// mock-backend.ts
import express from 'express';

const app = express();
const region = process.env.REGION || 'unknown';
const port = process.env.PORT || 3001;

app.get('/health', (req, res) => {
  res.json({
    success: true,
    data: {
      region,
      timestamp: new Date().toISOString(),
    },
  });
});

app.get('*', (req, res) => {
  res.json({
    success: true,
    data: {
      message: `Handled by ${region} backend`,
      region,
      path: req.path,
    },
  });
});

app.listen(port, () => {
  console.log(`Mock backend (${region}) listening on port ${port}`);
});
```

Run multiple instances:

```bash
REGION=us-east PORT=3001 ts-node mock-backend.ts
REGION=us-west PORT=3002 ts-node mock-backend.ts
REGION=eu-west PORT=3003 ts-node mock-backend.ts
```

## Production Deployment

### AWS Multi-Region Setup

#### 1. Infrastructure Setup

```yaml
# docker-compose.yml
version: '3.8'

services:
  loadbalancer:
    image: financeai:latest
    ports:
      - "3000:3000"
    environment:
      - NODE_ENV=production
      - LOAD_BALANCER_ENABLED=true
      - BACKEND_US_EAST=${BACKEND_US_EAST}
      - BACKEND_US_WEST=${BACKEND_US_WEST}
      - BACKEND_EU_WEST=${BACKEND_EU_WEST}
      - BACKEND_EU_CENTRAL=${BACKEND_EU_CENTRAL}
      - BACKEND_ASIA_NORTHEAST=${BACKEND_ASIA_NORTHEAST}
      - BACKEND_ASIA_SOUTHEAST=${BACKEND_ASIA_SOUTHEAST}
      - BACKEND_ASIA_SOUTH=${BACKEND_ASIA_SOUTH}
      - BACKEND_AUS_SOUTHEAST=${BACKEND_AUS_SOUTHEAST}
      - BACKEND_SA_EAST=${BACKEND_SA_EAST}
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:3000/health"]
      interval: 30s
      timeout: 10s
      retries: 3
    restart: unless-stopped
```

#### 2. CloudFront Configuration

```json
{
  "Distribution": {
    "Origins": [
      {
        "Id": "loadbalancer",
        "DomainName": "lb.financeai.com",
        "CustomOriginConfig": {
          "HTTPPort": 80,
          "HTTPSPort": 443,
          "OriginProtocolPolicy": "https-only"
        }
      }
    ],
    "DefaultCacheBehavior": {
      "TargetOriginId": "loadbalancer",
      "ViewerProtocolPolicy": "redirect-to-https",
      "AllowedMethods": ["GET", "HEAD", "OPTIONS", "PUT", "POST", "PATCH", "DELETE"],
      "ForwardedValues": {
        "QueryString": true,
        "Cookies": {
          "Forward": "all"
        },
        "Headers": ["CF-IPCountry", "CloudFront-Viewer-Country"]
      }
    }
  }
}
```

#### 3. Backend Deployment (per region)

```yaml
# backend-deployment.yml (deploy in each region)
version: '3.8'

services:
  backend:
    image: financeai-backend:latest
    environment:
      - NODE_ENV=production
      - REGION=${AWS_REGION}
      - DATABASE_URL=${DATABASE_URL}
      - REDIS_URL=${REDIS_URL}
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:3000/health"]
      interval: 30s
      timeout: 10s
      retries: 3
    deploy:
      replicas: 3
      update_config:
        parallelism: 1
        delay: 10s
      restart_policy:
        condition: on-failure
```

### Kubernetes Deployment

#### 1. Load Balancer Deployment

```yaml
# loadbalancer-deployment.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: financeai-loadbalancer
spec:
  replicas: 3
  selector:
    matchLabels:
      app: loadbalancer
  template:
    metadata:
      labels:
        app: loadbalancer
    spec:
      containers:
      - name: loadbalancer
        image: financeai:latest
        ports:
        - containerPort: 3000
        env:
        - name: NODE_ENV
          value: "production"
        - name: LOAD_BALANCER_ENABLED
          value: "true"
        - name: BACKEND_US_EAST
          valueFrom:
            configMapKeyRef:
              name: loadbalancer-config
              key: backend-us-east
        # ... more backend configs
        livenessProbe:
          httpGet:
            path: /health
            port: 3000
          initialDelaySeconds: 30
          periodSeconds: 10
        readinessProbe:
          httpGet:
            path: /health
            port: 3000
          initialDelaySeconds: 5
          periodSeconds: 5
        resources:
          requests:
            memory: "512Mi"
            cpu: "500m"
          limits:
            memory: "1Gi"
            cpu: "1000m"
---
apiVersion: v1
kind: Service
metadata:
  name: loadbalancer-service
spec:
  type: LoadBalancer
  ports:
  - port: 80
    targetPort: 3000
  selector:
    app: loadbalancer
---
apiVersion: v1
kind: ConfigMap
metadata:
  name: loadbalancer-config
data:
  backend-us-east: "https://us-east.financeai.com"
  backend-us-west: "https://us-west.financeai.com"
  backend-eu-west: "https://eu-west.financeai.com"
  backend-eu-central: "https://eu-central.financeai.com"
  backend-asia-northeast: "https://asia-northeast.financeai.com"
  backend-asia-southeast: "https://asia-southeast.financeai.com"
  backend-asia-south: "https://asia-south.financeai.com"
  backend-aus-southeast: "https://aus-southeast.financeai.com"
  backend-sa-east: "https://sa-east.financeai.com"
```

#### 2. Horizontal Pod Autoscaler

```yaml
# loadbalancer-hpa.yaml
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: loadbalancer-hpa
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: financeai-loadbalancer
  minReplicas: 3
  maxReplicas: 10
  metrics:
  - type: Resource
    resource:
      name: cpu
      target:
        type: Utilization
        averageUtilization: 70
  - type: Resource
    resource:
      name: memory
      target:
        type: Utilization
        averageUtilization: 80
```

## Monitoring

### Prometheus Metrics

```typescript
// Add to loadbalancer.service.ts
import { Registry, Counter, Histogram, Gauge } from 'prom-client';

const register = new Registry();

// Metrics
const requestCounter = new Counter({
  name: 'lb_requests_total',
  help: 'Total number of requests',
  labelNames: ['backend', 'status'],
  registers: [register],
});

const requestDuration = new Histogram({
  name: 'lb_request_duration_seconds',
  help: 'Request duration in seconds',
  labelNames: ['backend'],
  registers: [register],
});

const activeConnections = new Gauge({
  name: 'lb_active_connections',
  help: 'Number of active connections',
  labelNames: ['backend'],
  registers: [register],
});

// Metrics endpoint
app.get('/metrics', (req, res) => {
  res.set('Content-Type', register.contentType);
  res.end(register.metrics());
});
```

### Grafana Dashboard

```json
{
  "dashboard": {
    "title": "FinanceAI Load Balancer",
    "panels": [
      {
        "title": "Request Rate",
        "targets": [
          {
            "expr": "rate(lb_requests_total[5m])"
          }
        ]
      },
      {
        "title": "Backend Health",
        "targets": [
          {
            "expr": "lb_backend_health"
          }
        ]
      },
      {
        "title": "Response Time",
        "targets": [
          {
            "expr": "histogram_quantile(0.95, lb_request_duration_seconds)"
          }
        ]
      },
      {
        "title": "Active Sessions",
        "targets": [
          {
            "expr": "lb_active_sessions"
          }
        ]
      }
    ]
  }
}
```

## Testing

### Unit Tests

```bash
# Run all tests
npm test

# Run load balancer tests
npm test -- loadbalancer

# Run with coverage
npm test -- loadbalancer --coverage
```

### Integration Tests

```bash
# Start test environment
docker-compose -f docker-compose.test.yml up -d

# Run integration tests
npm run test:integration

# Cleanup
docker-compose -f docker-compose.test.yml down
```

### Load Testing

```bash
# Install k6
brew install k6  # macOS
# or
choco install k6  # Windows

# Run load test
k6 run loadtests/basic.js

# Run stress test
k6 run loadtests/stress.js
```

Example k6 script:

```javascript
// loadtests/basic.js
import http from 'k6/http';
import { check, sleep } from 'k6';

export const options = {
  stages: [
    { duration: '2m', target: 100 },  // Ramp up to 100 users
    { duration: '5m', target: 100 },  // Stay at 100 users
    { duration: '2m', target: 0 },    // Ramp down to 0 users
  ],
  thresholds: {
    http_req_duration: ['p(95)<500'],  // 95% of requests should be below 500ms
    http_req_failed: ['rate<0.01'],    // Error rate should be below 1%
  },
};

export default function () {
  const countries = ['US', 'GB', 'JP', 'DE', 'AU'];
  const country = countries[Math.floor(Math.random() * countries.length)];

  const res = http.get('http://localhost:3000/api/test', {
    headers: {
      'CF-IPCountry': country,
    },
  });

  check(res, {
    'status is 200': (r) => r.status === 200,
    'response time < 500ms': (r) => r.timings.duration < 500,
  });

  sleep(1);
}
```

## Troubleshooting

### Common Issues

#### 1. All backends showing as unhealthy

**Symptoms:**
- 503 errors on all requests
- `/api/loadbalancer/status` shows 0 healthy backends

**Solutions:**
```bash
# Check backend connectivity
curl http://us-east.example.com/health
curl http://us-west.example.com/health

# Check firewall rules
# Check DNS resolution
# Review backend logs
```

#### 2. Session not persisting

**Symptoms:**
- Different backend on each request
- Session cookie not being set

**Solutions:**
```bash
# Verify cookie settings in browser DevTools
# Check SESSION_CONFIG in config
# Verify domain matches
# Ensure secure flag matches protocol (http/https)
```

#### 3. High latency

**Symptoms:**
- Slow response times
- P95 latency > 1s

**Solutions:**
```bash
# Check metrics
curl http://localhost:3000/api/loadbalancer/metrics

# Review backend load distribution
# Add more backend instances if needed
# Check network latency to backends
# Review backend performance
```

### Debug Mode

Enable detailed logging:

```bash
# Set log level
export LOG_LEVEL=debug

# Start server
npm run dev
```

View load balancer logs:

```bash
# Filter load balancer logs
npm run dev 2>&1 | grep "LoadBalancer"

# Watch real-time routing decisions
npm run dev 2>&1 | grep "Request routed to backend"
```

## Performance Tuning

### Backend Configuration

```typescript
// Adjust based on your backend capacity
{
  maxLoad: 2000,  // Increase for powerful backends
  responseTime: 100,  // Target response time
}
```

### Health Check Tuning

```typescript
// For stable backends, reduce check frequency
HEALTH_CHECK_CONFIG = {
  interval: 60000,  // Check every minute instead of 30s
  timeout: 10000,   // Allow longer timeout
}
```

### Rate Limiting

```typescript
// Adjust based on backend capacity
RATE_LIMIT_CONFIG = {
  windowMs: 60000,
  maxRequests: 5000,  // Increase for high-capacity backends
}
```

## Security Checklist

- [ ] Enable HTTPS for all backend communication
- [ ] Use secure session cookies (`secure: true, httpOnly: true`)
- [ ] Implement rate limiting per IP
- [ ] Secure admin endpoints with proper authentication
- [ ] Regular security audits
- [ ] Keep dependencies updated
- [ ] Monitor for suspicious patterns
- [ ] Implement CORS properly
- [ ] Use helmet.js for security headers
- [ ] Regular backup of configuration

## Support & Resources

- **Documentation**: `/docs/LOAD_BALANCER.md`
- **API Reference**: `/docs/API.md`
- **GitHub Issues**: https://github.com/yourusername/financeai/issues
- **Slack Community**: #financeai-support
- **Email**: support@financeai.com

## License

MIT License - see LICENSE file for details
