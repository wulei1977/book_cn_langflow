# 第六章：API 集成与生产部署

在前面的章节中，我们学习了如何在 Langflow UI 中构建和测试 Flow。但在实际生产环境中，我们通常需要将 Flow 暴露为 API 服务，供其他系统调用。本章我们将学习如何将 Langflow Flow 集成到生产环境中，包括 API 集成、容器化部署、监控等企业级实践。

## 6.1 Langflow API 架构

### 6.1.1 API 服务模式

Langflow 提供了两种 API 服务模式：

1. **内置 API 服务**：Langflow Backend 本身提供 REST API
2. **独立 API 服务**：将 Flow 导出为独立的 FastAPI 服务

### 6.1.2 内置 API 的使用

Langflow Backend 提供了完整的 REST API：

```bash
# 启动 Langflow（默认包含 API）
langflow run --host 0.0.0.0 --port 7860
```

API 端点：

- `GET /api/v1/flows`：获取所有 Flow
- `POST /api/v1/flows/{flow_id}/run`：运行指定的 Flow
- `GET /api/v1/flows/{flow_id}`：获取 Flow 定义
- `POST /api/v1/flows`：创建新 Flow

**运行 Flow 示例**：

```python
import requests

# Flow 运行端点
url = "http://localhost:7860/api/v1/run/flow-id"

# 请求数据
payload = {
    "inputs": {
        "question": "什么是 Langflow？"
    },
    "tweaks": {}  # 可选：覆盖 Flow 中的参数
}

# 发送请求
response = requests.post(url, json=payload)
result = response.json()

print(result["outputs"])
```

**设计思考**：为什么 Langflow 提供内置 API？

这种设计的优势：

1. **快速部署**：无需额外配置，启动即可使用
2. **统一管理**：Flow 和 API 在同一服务中管理
3. **开发友好**：开发和部署使用同一套 API

但缺点是：
- UI 和 API 耦合，无法独立扩展
- 资源占用较大（UI 服务通常不需要在生产环境）

### 6.1.3 独立 API 服务

对于生产环境，更推荐将 Flow 导出为独立的 API 服务。

**导出 Flow 为 API**：

```python
from langflow.api import export_flow_to_api

# 加载 Flow
flow_data = load_flow_from_json("my-flow.json")

# 导出为 FastAPI 应用
app = export_flow_to_api(flow_data)

# 运行服务
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
```

生成的 API 服务会自动：
- 解析 Flow 定义
- 生成对应的 API 端点
- 处理输入输出转换
- 提供 OpenAPI 文档

## 6.2 FastAPI 集成

### 6.2.1 手动集成 Langflow Flow

虽然 Langflow 提供了自动导出功能，但手动集成可以更好地控制 API 的行为。

**基础集成示例**：

```python
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional
import langflow
from langflow.flow import Flow

app = FastAPI(title="RAG API Service", version="1.0.0")

# 加载 Flow（启动时加载，避免每次请求都加载）
flow = None

@app.on_event("startup")
async def load_flow():
    """启动时加载 Flow"""
    global flow
    flow = Flow.from_json("flows/rag-flow.json")
    # 预编译 Flow（如果需要）
    flow.compile()

class QueryRequest(BaseModel):
    """查询请求模型"""
    question: str
    conversation_id: Optional[str] = None
    stream: bool = False

class QueryResponse(BaseModel):
    """查询响应模型"""
    answer: str
    sources: Optional[list] = None
    metadata: Optional[dict] = None

@app.post("/query", response_model=QueryResponse)
async def query(request: QueryRequest):
    """
    处理查询请求
    
    - **question**: 用户问题
    - **conversation_id**: 对话 ID（用于多轮对话）
    - **stream**: 是否使用流式输出
    """
    try:
        # 准备输入
        inputs = {
            "question": request.question,
            "conversation_id": request.conversation_id
        }
        
        # 运行 Flow
        if request.stream:
            # 流式输出
            return StreamingResponse(
                stream_flow_output(flow, inputs),
                media_type="text/event-stream"
            )
        else:
            # 同步输出
            result = flow.run(inputs)
            
            # 解析结果
            return QueryResponse(
                answer=result.get("answer", ""),
                sources=result.get("sources", []),
                metadata=result.get("metadata", {})
            )
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

def stream_flow_output(flow: Flow, inputs: dict):
    """流式输出生成器"""
    for chunk in flow.stream(inputs):
        yield f"data: {json.dumps(chunk)}\n\n"
```

### 6.2.2 流式输出实现

流式输出对于长文本生成非常重要：

```python
from fastapi.responses import StreamingResponse
import json

@app.post("/query/stream")
async def query_stream(request: QueryRequest):
    """流式查询接口"""
    
    async def generate():
        """异步生成器"""
        try:
            inputs = {"question": request.question}
            
            # 如果 Flow 支持流式输出
            async for chunk in flow.stream_async(inputs):
                data = {
                    "chunk": chunk,
                    "done": False
                }
                yield f"data: {json.dumps(data, ensure_ascii=False)}\n\n"
            
            # 发送结束标记
            yield f"data: {json.dumps({'done': True}, ensure_ascii=False)}\n\n"
            
        except Exception as e:
            error_data = {
                "error": str(e),
                "done": True
            }
            yield f"data: {json.dumps(error_data, ensure_ascii=False)}\n\n"
    
    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive"
        }
    )
```

**客户端使用示例**：

```javascript
// JavaScript 客户端
const eventSource = new EventSource('/query/stream?question=什么是Langflow?');

eventSource.onmessage = (event) => {
    const data = JSON.parse(event.data);
    if (data.done) {
        eventSource.close();
    } else {
        console.log(data.chunk);
        // 更新 UI
    }
};
```

### 6.2.3 中间件与认证

在生产环境中，需要添加认证和授权：

```python
from fastapi import Depends, HTTPException, status
from fastapi.security import APIKeyHeader
from functools import wraps

# API Key 认证
API_KEY_HEADER = APIKeyHeader(name="X-API-Key")

# 存储有效的 API Keys（生产环境应该使用数据库或密钥管理服务）
VALID_API_KEYS = {"your-secret-api-key-1", "your-secret-api-key-2"}

def verify_api_key(api_key: str = Depends(API_KEY_HEADER)):
    """验证 API Key"""
    if api_key not in VALID_API_KEYS:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid API Key"
        )
    return api_key

@app.post("/query", dependencies=[Depends(verify_api_key)])
async def query(request: QueryRequest):
    """需要认证的查询接口"""
    # ... 实现逻辑
    pass
```

**JWT 认证示例**：

```python
from jose import JWTError, jwt
from datetime import datetime, timedelta

SECRET_KEY = "your-secret-key"
ALGORITHM = "HS256"

def create_access_token(data: dict, expires_delta: timedelta = None):
    """创建访问令牌"""
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(hours=1)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

def verify_token(token: str):
    """验证令牌"""
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return payload
    except JWTError:
        return None
```

### 6.2.4 限流与配额管理

防止 API 滥用，实现限流：

```python
from fastapi import Request
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded

limiter = Limiter(key_func=get_remote_address)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

@app.post("/query")
@limiter.limit("10/minute")  # 每分钟最多 10 次请求
async def query(request: Request, query_data: QueryRequest):
    """带限流的查询接口"""
    # ... 实现逻辑
    pass
```

**基于用户的配额管理**：

```python
from collections import defaultdict
from datetime import datetime, timedelta

# 用户配额跟踪（生产环境应该使用 Redis）
user_quotas = defaultdict(lambda: {"count": 0, "reset_at": datetime.now() + timedelta(hours=1)})

def check_quota(user_id: str, limit: int = 100) -> bool:
    """检查用户配额"""
    quota = user_quotas[user_id]
    
    # 检查是否需要重置
    if datetime.now() > quota["reset_at"]:
        quota["count"] = 0
        quota["reset_at"] = datetime.now() + timedelta(hours=1)
    
    # 检查是否超限
    if quota["count"] >= limit:
        return False
    
    quota["count"] += 1
    return True

@app.post("/query")
async def query(request: QueryRequest, user_id: str = Depends(get_user_id)):
    """带配额管理的查询接口"""
    if not check_quota(user_id, limit=100):
        raise HTTPException(
            status_code=429,
            detail="Quota exceeded. Please try again later."
        )
    # ... 实现逻辑
    pass
```

## 6.3 Docker 容器化部署

### 6.3.1 为什么需要容器化？

容器化部署的优势：

1. **环境一致性**：开发、测试、生产环境一致
2. **易于扩展**：可以轻松横向扩展
3. **资源隔离**：不同服务之间互不干扰
4. **简化部署**：一键部署，无需手动配置环境

### 6.3.2 Dockerfile 编写

**基础 Dockerfile**：

```dockerfile
# 使用 Python 官方镜像
FROM python:3.10-slim

# 设置工作目录
WORKDIR /app

# 安装系统依赖
RUN apt-get update && apt-get install -y \
    build-essential \
    curl \
    && rm -rf /var/lib/apt/lists/*

# 复制依赖文件
COPY requirements.txt .

# 安装 Python 依赖
RUN pip install --no-cache-dir -r requirements.txt

# 复制应用代码
COPY . .

# 复制 Flow 文件
COPY flows/ ./flows/

# 暴露端口
EXPOSE 8000

# 设置环境变量
ENV PYTHONUNBUFFERED=1
ENV LANGFLOW_HOST=0.0.0.0
ENV LANGFLOW_PORT=8000

# 启动命令
CMD ["python", "app.py"]
```

**requirements.txt**：

```
langflow>=1.0.0
fastapi>=0.100.0
uvicorn[standard]>=0.23.0
pydantic>=2.0.0
python-dotenv>=1.0.0
```

### 6.3.3 多阶段构建优化

对于生产环境，可以使用多阶段构建减小镜像大小：

```dockerfile
# 构建阶段
FROM python:3.10-slim as builder

WORKDIR /app

# 安装构建依赖
RUN apt-get update && apt-get install -y \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# 安装 Python 依赖（包括构建工具）
COPY requirements.txt .
RUN pip install --user --no-cache-dir -r requirements.txt

# 运行阶段
FROM python:3.10-slim

WORKDIR /app

# 从构建阶段复制依赖
COPY --from=builder /root/.local /root/.local

# 复制应用代码
COPY . .

# 确保使用用户安装的包
ENV PATH=/root/.local/bin:$PATH
ENV PYTHONUNBUFFERED=1

EXPOSE 8000

CMD ["python", "app.py"]
```

### 6.3.4 Docker Compose 配置

对于需要多个服务的应用（如数据库、缓存），使用 Docker Compose：

```yaml
version: '3.8'

services:
  # Langflow API 服务
  langflow-api:
    build: .
    ports:
      - "8000:8000"
    environment:
      - OPENAI_API_KEY=${OPENAI_API_KEY}
      - DATABASE_URL=postgresql://user:pass@db:5432/langflow
      - REDIS_URL=redis://redis:6379/0
    volumes:
      - ./flows:/app/flows
      - ./data:/app/data
    depends_on:
      - db
      - redis
    restart: unless-stopped

  # PostgreSQL 数据库（用于存储 Flow 和会话数据）
  db:
    image: postgres:15
    environment:
      - POSTGRES_USER=langflow
      - POSTGRES_PASSWORD=changeme
      - POSTGRES_DB=langflow
    volumes:
      - postgres_data:/var/lib/postgresql/data
    restart: unless-stopped

  # Redis 缓存（用于缓存和会话管理）
  redis:
    image: redis:7-alpine
    volumes:
      - redis_data:/data
    restart: unless-stopped

  # Nginx 反向代理（可选）
  nginx:
    image: nginx:alpine
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./nginx.conf:/etc/nginx/nginx.conf
      - ./ssl:/etc/nginx/ssl
    depends_on:
      - langflow-api
    restart: unless-stopped

volumes:
  postgres_data:
  redis_data:
```

### 6.3.5 环境变量管理

使用 `.env` 文件管理环境变量：

```bash
# .env
OPENAI_API_KEY=your-api-key
DATABASE_URL=postgresql://user:pass@db:5432/langflow
REDIS_URL=redis://redis:6379/0
LOG_LEVEL=INFO
ENVIRONMENT=production
```

在 Docker Compose 中引用：

```yaml
services:
  langflow-api:
    env_file:
      - .env
```

## 6.4 Kubernetes 部署

### 6.4.1 为什么使用 Kubernetes？

Kubernetes 提供了：

1. **自动扩缩容**：根据负载自动调整实例数量
2. **服务发现**：自动管理服务间的通信
3. **滚动更新**：零停机更新
4. **健康检查**：自动重启不健康的容器

### 6.4.2 基本 Kubernetes 配置

**Deployment**：

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: langflow-api
  labels:
    app: langflow-api
spec:
  replicas: 3  # 副本数
  selector:
    matchLabels:
      app: langflow-api
  template:
    metadata:
      labels:
        app: langflow-api
    spec:
      containers:
      - name: langflow-api
        image: your-registry/langflow-api:latest
        ports:
        - containerPort: 8000
        env:
        - name: OPENAI_API_KEY
          valueFrom:
            secretKeyRef:
              name: langflow-secrets
              key: openai-api-key
        resources:
          requests:
            memory: "512Mi"
            cpu: "500m"
          limits:
            memory: "2Gi"
            cpu: "2000m"
        livenessProbe:
          httpGet:
            path: /health
            port: 8000
          initialDelaySeconds: 30
          periodSeconds: 10
        readinessProbe:
          httpGet:
            path: /ready
            port: 8000
          initialDelaySeconds: 5
          periodSeconds: 5
```

**Service**：

```yaml
apiVersion: v1
kind: Service
metadata:
  name: langflow-api-service
spec:
  selector:
    app: langflow-api
  ports:
  - protocol: TCP
    port: 80
    targetPort: 8000
  type: LoadBalancer
```

**HorizontalPodAutoscaler（HPA）**：

```yaml
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: langflow-api-hpa
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: langflow-api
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

### 6.4.3 ConfigMap 和 Secret

**ConfigMap（非敏感配置）**：

```yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: langflow-config
data:
  log_level: "INFO"
  environment: "production"
  default_model: "gpt-3.5-turbo"
```

**Secret（敏感信息）**：

```yaml
apiVersion: v1
kind: Secret
metadata:
  name: langflow-secrets
type: Opaque
stringData:
  openai-api-key: "your-api-key"
  database-password: "changeme"
```

## 6.5 监控与日志

### 6.5.1 健康检查端点

实现健康检查端点：

```python
from fastapi import FastAPI
from pydantic import BaseModel

class HealthStatus(BaseModel):
    status: str
    version: str
    checks: dict

@app.get("/health")
async def health_check():
    """健康检查"""
    checks = {
        "database": check_database(),
        "redis": check_redis(),
        "llm_api": check_llm_api()
    }
    
    all_healthy = all(checks.values())
    
    return HealthStatus(
        status="healthy" if all_healthy else "unhealthy",
        version="1.0.0",
        checks=checks
    )

@app.get("/ready")
async def readiness_check():
    """就绪检查（Kubernetes）"""
    # 检查是否准备好接收流量
    return {"status": "ready"}
```

### 6.5.2 日志记录

结构化日志记录：

```python
import logging
import json
from datetime import datetime

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)

def log_request(request_id: str, endpoint: str, user_id: str, **kwargs):
    """记录请求日志"""
    log_data = {
        "timestamp": datetime.utcnow().isoformat(),
        "request_id": request_id,
        "endpoint": endpoint,
        "user_id": user_id,
        **kwargs
    }
    logger.info(json.dumps(log_data))

@app.post("/query")
async def query(request: QueryRequest, request_id: str = None):
    """带日志记录的查询"""
    if not request_id:
        request_id = str(uuid.uuid4())
    
    log_request(request_id, "/query", "user123", question=request.question)
    
    try:
        result = process_query(request)
        log_request(request_id, "/query", "user123", status="success")
        return result
    except Exception as e:
        log_request(request_id, "/query", "user123", status="error", error=str(e))
        raise
```

### 6.5.3 指标收集

使用 Prometheus 收集指标：

```python
from prometheus_client import Counter, Histogram, generate_latest
from fastapi import Response

# 定义指标
request_count = Counter('requests_total', 'Total requests', ['endpoint', 'status'])
request_duration = Histogram('request_duration_seconds', 'Request duration', ['endpoint'])

@app.post("/query")
@request_duration.labels(endpoint="/query").time()
async def query(request: QueryRequest):
    """带指标收集的查询"""
    try:
        result = process_query(request)
        request_count.labels(endpoint="/query", status="success").inc()
        return result
    except Exception as e:
        request_count.labels(endpoint="/query", status="error").inc()
        raise

@app.get("/metrics")
async def metrics():
    """Prometheus 指标端点"""
    return Response(content=generate_latest(), media_type="text/plain")
```

## 6.6 安全最佳实践

### 6.6.1 API 安全

1. **HTTPS**：生产环境必须使用 HTTPS
2. **认证授权**：实现 API Key 或 JWT 认证
3. **输入验证**：验证所有输入，防止注入攻击
4. **限流**：防止 API 滥用
5. **CORS**：正确配置跨域资源共享

### 6.6.2 密钥管理

不要将密钥硬编码在代码中：

1. **环境变量**：使用环境变量存储密钥
2. **密钥管理服务**：使用 AWS Secrets Manager、HashiCorp Vault 等
3. **Kubernetes Secrets**：在 K8s 中使用 Secret 对象

### 6.6.3 数据隐私

1. **数据加密**：敏感数据加密存储
2. **访问控制**：限制数据访问权限
3. **审计日志**：记录所有数据访问操作
4. **数据保留策略**：定期清理不需要的数据

## 6.7 本章小结

本章我们学习了 Langflow 的生产部署实践：

1. **API 集成**：内置 API 和独立 API 服务的使用
2. **FastAPI 集成**：手动集成、流式输出、认证授权
3. **容器化部署**：Docker 和 Docker Compose 配置
4. **Kubernetes 部署**：Deployment、Service、HPA 配置
5. **监控与日志**：健康检查、日志记录、指标收集
6. **安全实践**：API 安全、密钥管理、数据隐私

这些实践确保了 Langflow 应用可以在生产环境中稳定、安全地运行。

## 思考题

1. 在选择内置 API 和独立 API 服务时，应该考虑哪些因素？
2. 如何实现跨多个 Langflow 实例的负载均衡？
3. 在 Kubernetes 环境中，如何实现 Flow 的热更新（不中断服务）？
4. 如何设计一个高可用的 Langflow 部署架构？

---

**下一章预告**：我们将深入学习向量数据库的集成，包括多种向量数据库的对比、选择标准、性能优化等。

