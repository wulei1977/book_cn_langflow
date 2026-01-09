# 第八章：多 Agent 协作系统

在前面的章节中，我们主要学习了如何构建单一的 Flow 来处理特定任务。但在复杂的业务场景中，单个 Agent 往往无法完成所有工作，需要多个 Agent 协作完成。本章我们将学习如何设计和构建多 Agent 协作系统，实现更复杂的 AI 应用逻辑。

## 8.1 Agent 基础回顾

### 8.1.1 什么是 Agent？

Agent 是一个能够自主决策和执行任务的 AI 系统。与传统的 Chain 不同，Agent 可以：

1. **自主决策**：根据当前状态决定下一步行动
2. **工具调用**：可以调用外部工具（如搜索、计算、API）
3. **循环执行**：可以多次迭代，直到任务完成或达到限制

**Agent 的基本组成**：

- **LLM**：决策大脑
- **Tools**：可用工具集
- **Memory**：记忆机制（对话历史、任务状态）
- **Executor**：执行引擎

### 8.1.2 Langflow 中的 Agent

在 Langflow 中，Agent 是一个特殊类型的组件：

```json
{
  "type": "Agent",
  "data": {
    "llm": "OpenAI",
    "tools": ["SearchTool", "CalculatorTool"],
    "memory": "ConversationBufferMemory",
    "max_iterations": 10
  }
}
```

**设计思考**：为什么 Agent 需要工具？

LLM 本身只能进行文本生成，但很多任务需要：
- 获取实时信息（搜索）
- 进行计算（计算器）
- 操作外部系统（API 调用）
- 访问数据库

通过工具，Agent 可以扩展自己的能力边界。

## 8.2 为什么需要多 Agent 协作？

### 8.2.1 单一 Agent 的局限性

**能力限制**：
- 单个 Agent 可能不擅长所有任务
- 复杂任务需要分解为多个子任务

**效率问题**：
- 某些任务可以并行执行
- 单一 Agent 只能串行处理

**可维护性**：
- 单一大型 Agent 难以维护和调试
- 模块化的 Agent 更容易理解和改进

### 8.2.2 多 Agent 协作的优势

**专业化**：
- 每个 Agent 专注于特定领域
- 可以在各自领域达到更高水平

**并行处理**：
- 多个 Agent 可以同时工作
- 显著提升整体效率

**错误隔离**：
- 单个 Agent 失败不影响其他 Agent
- 更容易定位和修复问题

**可扩展性**：
- 容易添加新的 Agent
- 不影响现有系统

## 8.3 多 Agent 架构模式

### 8.3.1 主从模式（Master-Slave）

**架构**：

```
[主 Agent] → 协调和决策
    ├─ [Agent A] → 执行任务 A
    ├─ [Agent B] → 执行任务 B
    └─ [Agent C] → 执行任务 C
```

**主 Agent 的职责**：
- 理解用户需求
- 分解任务
- 分配给子 Agent
- 汇总结果

**实现示例**：

```python
class MasterAgent:
    """主 Agent：协调多个子 Agent"""
    
    def __init__(self):
        self.sub_agents = {
            "research": ResearchAgent(),
            "writing": WritingAgent(),
            "review": ReviewAgent()
        }
    
    def execute(self, task: str) -> str:
        """执行任务"""
        # 1. 理解任务
        task_plan = self.plan_task(task)
        
        # 2. 分配给子 Agent
        results = {}
        for step in task_plan.steps:
            agent = self.sub_agents[step.agent_type]
            results[step.name] = agent.execute(step.description)
        
        # 3. 汇总结果
        return self.synthesize(results)
    
    def plan_task(self, task: str) -> TaskPlan:
        """规划任务"""
        # 使用 LLM 分解任务
        prompt = f"""
        将以下任务分解为多个子任务：
        
        任务：{task}
        
        请返回 JSON 格式的任务分解：
        {{
            "steps": [
                {{"name": "步骤1", "agent_type": "research", "description": "..."}},
                {{"name": "步骤2", "agent_type": "writing", "description": "..."}},
                {{"name": "步骤3", "agent_type": "review", "description": "..."}}
            ]
        }}
        """
        # 调用 LLM 并解析结果
        # ...
```

**适用场景**：
- 任务有明确的执行顺序
- 需要统一的协调和控制
- 结果需要汇总和整合

### 8.3.2 对等模式（Peer-to-Peer）

**架构**：

```
[Agent A] ←→ [Agent B] ←→ [Agent C]
   ↑                           ↓
   └─────────── 消息传递 ────────┘
```

**特点**：
- Agent 之间直接通信
- 没有中央协调者
- 通过消息传递协作

**实现示例**：

```python
class PeerAgent:
    """对等 Agent"""
    
    def __init__(self, agent_id: str, neighbors: List[str]):
        self.agent_id = agent_id
        self.neighbors = neighbors
        self.message_queue = []
    
    def send_message(self, target_id: str, message: dict):
        """发送消息给其他 Agent"""
        # 通过消息总线发送
        message_bus.send(target_id, {
            "from": self.agent_id,
            "content": message
        })
    
    def receive_message(self, message: dict):
        """接收消息"""
        self.message_queue.append(message)
    
    def process(self):
        """处理消息并执行任务"""
        while self.message_queue:
            message = self.message_queue.pop(0)
            response = self.handle_message(message)
            
            # 如果需要，发送响应
            if response:
                self.send_message(message["from"], response)
```

**适用场景**：
- Agent 之间需要频繁交互
- 不需要中央控制
- 动态协作关系

### 8.3.3 管道模式（Pipeline）

**架构**：

```
[输入] → [Agent 1] → [Agent 2] → [Agent 3] → [输出]
```

**特点**：
- Agent 按顺序执行
- 每个 Agent 处理上一步的输出
- 类似于数据处理管道

**Langflow 实现**：

在 Langflow 中，这实际上就是多个 Agent 组件的顺序连接：

```
[输入] → [Agent A] → [中间结果] → [Agent B] → [最终结果]
```

**适用场景**：
- 任务有明显的处理阶段
- 每个阶段需要不同类型的处理
- 数据流是单向的

### 8.3.4 分层模式（Hierarchical）

**架构**：

```
[顶层 Agent] → 战略决策
    ├─ [中层 Agent 1] → 战术决策
    │   ├─ [执行 Agent A]
    │   └─ [执行 Agent B]
    └─ [中层 Agent 2] → 战术决策
        ├─ [执行 Agent C]
        └─ [执行 Agent D]
```

**特点**：
- 多层次的决策结构
- 高层负责战略，低层负责执行
- 适合复杂系统

**适用场景**：
- 大型复杂系统
- 需要多层次决策
- 不同层次的 Agent 有不同的职责

## 8.4 Langflow 中的多 Agent 实现

### 8.4.1 使用多个 Agent 组件

最简单的方式是在 Flow 中放置多个 Agent 组件：

```json
{
  "nodes": [
    {
      "id": "agent-1",
      "type": "Agent",
      "data": {
        "llm": "OpenAI",
        "tools": ["SearchTool"],
        "system_message": "你是一个研究助手，负责搜索信息。"
      }
    },
    {
      "id": "agent-2",
      "type": "Agent",
      "data": {
        "llm": "OpenAI",
        "tools": ["CalculatorTool"],
        "system_message": "你是一个数据分析师，负责分析数据。"
      },
      "inputs": ["agent-1"]  // 接收 agent-1 的输出
    }
  ]
}
```

### 8.4.2 使用 Python 组件协调

对于复杂的协调逻辑，使用 Python 组件：

```python
class MultiAgentOrchestrator(Component):
    """多 Agent 协调器"""
    
    display_name = "多 Agent 协调器"
    description = "协调多个 Agent 执行任务"
    
    inputs = [
        StrInput(name="task", display_name="任务描述"),
        DataInput(name="agent_configs", display_name="Agent 配置")
    ]
    
    outputs = [
        Output(display_name="结果", name="result", method="orchestrate")
    ]
    
    def orchestrate(self) -> Data:
        """协调执行"""
        task = self.task
        agent_configs = self.agent_configs
        
        # 1. 任务分解
        subtasks = self.decompose_task(task)
        
        # 2. 分配给 Agent
        results = []
        for subtask in subtasks:
            agent_type = subtask["agent_type"]
            agent_config = agent_configs[agent_type]
            
            # 调用对应的 Agent
            result = self.call_agent(agent_config, subtask["description"])
            results.append(result)
        
        # 3. 整合结果
        final_result = self.synthesize_results(results)
        
        return Data(data=final_result)
    
    def decompose_task(self, task: str) -> List[dict]:
        """分解任务"""
        # 使用 LLM 分解任务
        # ...
        pass
    
    def call_agent(self, agent_config: dict, subtask: str) -> dict:
        """调用 Agent"""
        # 根据配置创建并运行 Agent
        # ...
        pass
    
    def synthesize_results(self, results: List[dict]) -> str:
        """整合结果"""
        # 使用 LLM 整合结果
        # ...
        pass
```

## 8.5 实战案例：内容创作系统

让我们构建一个多 Agent 内容创作系统，包含以下 Agent：

1. **研究 Agent**：搜索和收集信息
2. **写作 Agent**：基于研究结果撰写内容
3. **编辑 Agent**：审核和优化内容

### 8.5.1 系统架构

```
[用户输入] → [主协调器] → [任务分解]
                              ├─ [研究 Agent] → [信息收集]
                              ├─ [写作 Agent] → [内容创作] → [编辑 Agent] → [最终输出]
                              └─ [质量检查 Agent] → [质量评估]
```

### 8.5.2 实现步骤

**步骤一：定义 Agent 配置**

```python
AGENT_CONFIGS = {
    "researcher": {
        "llm": "gpt-4",
        "tools": ["SearchTool", "WebScraperTool"],
        "system_message": """你是一个专业的研究助手。你的任务是：
1. 根据主题搜索相关信息
2. 筛选和整理重要信息
3. 以结构化的方式输出研究结果"""
    },
    "writer": {
        "llm": "gpt-4",
        "tools": [],
        "system_message": """你是一个专业的内容创作者。你的任务是：
1. 基于研究结果撰写高质量内容
2. 确保内容逻辑清晰、结构合理
3. 使用恰当的语言风格"""
    },
    "editor": {
        "llm": "gpt-4",
        "tools": [],
        "system_message": """你是一个专业的内容编辑。你的任务是：
1. 审核内容的准确性和逻辑性
2. 优化语言表达
3. 确保内容符合要求"""
    }
}
```

**步骤二：实现主协调器**

```python
class ContentCreationOrchestrator:
    """内容创作协调器"""
    
    def __init__(self):
        self.agents = {
            "researcher": self.create_agent(AGENT_CONFIGS["researcher"]),
            "writer": self.create_agent(AGENT_CONFIGS["writer"]),
            "editor": self.create_agent(AGENT_CONFIGS["editor"])
        }
    
    def create_content(self, topic: str, requirements: dict) -> dict:
        """创建内容"""
        # 1. 研究阶段
        research_result = self.agents["researcher"].run(
            f"请研究以下主题：{topic}。"
            f"要求：{requirements.get('research_requirements', '')}"
        )
        
        # 2. 写作阶段
        writing_result = self.agents["writer"].run(
            f"基于以下研究结果撰写内容：\n{research_result}\n\n"
            f"主题：{topic}\n"
            f"要求：{requirements.get('writing_requirements', '')}"
        )
        
        # 3. 编辑阶段
        final_result = self.agents["editor"].run(
            f"请审核和优化以下内容：\n{writing_result}\n\n"
            f"要求：{requirements.get('editing_requirements', '')}"
        )
        
        return {
            "topic": topic,
            "research": research_result,
            "draft": writing_result,
            "final": final_result
        }
```

**步骤三：在 Langflow 中实现**

在 Langflow Flow 中：

1. 创建三个 Agent 组件（研究、写作、编辑）
2. 使用 Python 组件作为协调器
3. 连接各个组件

### 8.5.3 优化：并行执行

某些任务可以并行执行，例如：

- 研究阶段可以同时搜索多个信息源
- 质量检查可以在编辑的同时进行

**并行实现**：

```python
import asyncio

async def create_content_parallel(self, topic: str, requirements: dict) -> dict:
    """并行执行的内容创作"""
    
    # 并行研究多个方面
    research_tasks = [
        self.agents["researcher"].arun(f"研究 {topic} 的历史背景"),
        self.agents["researcher"].arun(f"研究 {topic} 的现状"),
        self.agents["researcher"].arun(f"研究 {topic} 的未来趋势")
    ]
    
    research_results = await asyncio.gather(*research_tasks)
    combined_research = "\n\n".join(research_results)
    
    # 后续步骤...
```

## 8.6 Agent 通信与消息传递

### 8.6.1 消息格式

定义标准的消息格式：

```python
from dataclasses import dataclass
from typing import Any, Optional
from enum import Enum

class MessageType(Enum):
    REQUEST = "request"
    RESPONSE = "response"
    NOTIFICATION = "notification"
    ERROR = "error"

@dataclass
class AgentMessage:
    """Agent 消息"""
    sender_id: str
    receiver_id: str
    message_type: MessageType
    content: Any
    metadata: Optional[dict] = None
    timestamp: Optional[str] = None
```

### 8.6.2 消息总线

实现消息总线来管理 Agent 间的通信：

```python
class MessageBus:
    """消息总线"""
    
    def __init__(self):
        self.queues = {}  # {agent_id: queue}
        self.subscribers = {}  # {message_type: [agent_ids]}
    
    def register_agent(self, agent_id: str):
        """注册 Agent"""
        self.queues[agent_id] = asyncio.Queue()
    
    def subscribe(self, agent_id: str, message_type: MessageType):
        """订阅消息类型"""
        if message_type not in self.subscribers:
            self.subscribers[message_type] = []
        self.subscribers[message_type].append(agent_id)
    
    async def send(self, message: AgentMessage):
        """发送消息"""
        # 点对点发送
        if message.receiver_id:
            if message.receiver_id in self.queues:
                await self.queues[message.receiver_id].put(message)
        # 广播
        elif message.message_type in self.subscribers:
            for agent_id in self.subscribers[message.message_type]:
                if agent_id != message.sender_id:
                    await self.queues[agent_id].put(message)
    
    async def receive(self, agent_id: str) -> AgentMessage:
        """接收消息"""
        return await self.queues[agent_id].get()
```

## 8.7 错误处理与容错

### 8.7.1 Agent 失败处理

单个 Agent 可能失败，需要处理：

```python
def execute_with_fallback(self, agent, task: str, max_retries: int = 3):
    """带重试和降级的执行"""
    for attempt in range(max_retries):
        try:
            return agent.run(task)
        except Exception as e:
            if attempt == max_retries - 1:
                # 最后一次尝试失败，使用降级方案
                return self.fallback_agent.run(f"任务失败，请提供简化版本：{task}")
            
            # 重试
            time.sleep(2 ** attempt)  # 指数退避
```

### 8.7.2 超时控制

Agent 可能陷入循环，需要超时控制：

```python
import signal

def run_with_timeout(agent, task: str, timeout: int = 60):
    """带超时的执行"""
    def timeout_handler(signum, frame):
        raise TimeoutError("Agent execution timeout")
    
    signal.signal(signal.SIGALRM, timeout_handler)
    signal.alarm(timeout)
    
    try:
        result = agent.run(task)
        signal.alarm(0)  # 取消超时
        return result
    except TimeoutError:
        return {"error": "Execution timeout", "task": task}
```

## 8.8 性能优化

### 8.8.1 Agent 池化

创建 Agent 池来复用 Agent 实例：

```python
class AgentPool:
    """Agent 池"""
    
    def __init__(self, agent_type: str, pool_size: int = 5):
        self.agent_type = agent_type
        self.pool = [self.create_agent() for _ in range(pool_size)]
        self.available = list(range(pool_size))
        self.lock = asyncio.Lock()
    
    async def acquire(self):
        """获取 Agent"""
        async with self.lock:
            while not self.available:
                await asyncio.sleep(0.1)
            agent_id = self.available.pop()
            return self.pool[agent_id], agent_id
    
    async def release(self, agent_id: int):
        """释放 Agent"""
        async with self.lock:
            self.available.append(agent_id)
```

### 8.8.2 结果缓存

缓存 Agent 的执行结果：

```python
from functools import lru_cache
import hashlib

class CachedAgent:
    """带缓存的 Agent"""
    
    def __init__(self, agent):
        self.agent = agent
        self.cache = {}
    
    def run(self, task: str) -> str:
        """带缓存的运行"""
        cache_key = hashlib.md5(task.encode()).hexdigest()
        
        if cache_key in self.cache:
            return self.cache[cache_key]
        
        result = self.agent.run(task)
        self.cache[cache_key] = result
        return result
```

## 8.9 本章小结

本章我们学习了多 Agent 协作系统：

1. **Agent 基础**：Agent 的组成和特点
2. **为什么需要多 Agent**：单一 Agent 的局限性和多 Agent 的优势
3. **架构模式**：主从、对等、管道、分层等模式
4. **Langflow 实现**：在 Langflow 中实现多 Agent 系统
5. **实战案例**：内容创作系统的完整实现
6. **通信机制**：消息传递和消息总线
7. **错误处理**：失败处理和超时控制
8. **性能优化**：Agent 池化和结果缓存

多 Agent 协作让 AI 应用能够处理更复杂的任务，实现更高的智能水平。

## 思考题

1. 在什么场景下应该使用主从模式，什么场景下应该使用对等模式？
2. 如何避免 Agent 之间的冲突和重复工作？
3. 多 Agent 系统的性能瓶颈通常在哪里？如何优化？
4. 如何设计一个可以动态添加和删除 Agent 的系统？

---

**下一章预告**：我们将学习企业级应用的架构设计，包括微服务架构、服务治理、数据一致性等高级主题。

