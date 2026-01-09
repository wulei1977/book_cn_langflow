"""
RAG 应用的 FastAPI 集成示例

这个示例展示如何将 Langflow Flow 集成到 FastAPI 应用中，
提供 REST API 接口供其他服务调用。
"""

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import requests
from typing import Optional

app = FastAPI(title="RAG API", version="1.0.0")


class QueryRequest(BaseModel):
    """查询请求模型"""
    question: str
    conversation_id: Optional[str] = None  # 用于多轮对话


class QueryResponse(BaseModel):
    """查询响应模型"""
    answer: str
    sources: list[str]  # 检索到的文档来源


# Langflow API 配置
LANGFLOW_API_URL = "http://localhost:7860/api/v1"
FLOW_ID = "your-flow-id"  # 替换为实际的 Flow ID


@app.post("/query", response_model=QueryResponse)
async def query(request: QueryRequest):
    """
    处理用户查询
    
    这个接口会调用 Langflow Flow 来处理查询请求。
    """
    try:
        # 调用 Langflow API
        response = requests.post(
            f"{LANGFLOW_API_URL}/run/{FLOW_ID}",
            json={
                "inputs": {
                    "question": request.question,
                    "conversation_id": request.conversation_id
                }
            },
            timeout=30
        )
        response.raise_for_status()
        
        result = response.json()
        
        # 解析响应（根据实际 Flow 输出调整）
        return QueryResponse(
            answer=result.get("outputs", {}).get("answer", ""),
            sources=result.get("outputs", {}).get("sources", [])
        )
        
    except requests.exceptions.RequestException as e:
        raise HTTPException(status_code=500, detail=f"Langflow API 调用失败: {str(e)}")


@app.get("/health")
async def health_check():
    """健康检查接口"""
    try:
        # 检查 Langflow 服务是否可用
        response = requests.get(f"{LANGFLOW_API_URL}/health", timeout=5)
        response.raise_for_status()
        return {"status": "healthy", "langflow": "connected"}
    except:
        return {"status": "unhealthy", "langflow": "disconnected"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

