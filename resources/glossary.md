# 术语表

## A

**Agent（智能体）**
能够自主决策和执行任务的 AI 系统。在 Langflow 中，Agent 通常由 LLM、工具（Tools）和记忆（Memory）组成。

**API Key（API 密钥）**
用于访问外部服务（如 OpenAI、Anthropic）的认证密钥。在 Langflow 中，API Key 可以在组件级别配置，也可以通过环境变量设置。

## B

**Build 方法**
Langflow 组件的核心方法，定义了组件的执行逻辑。每个组件必须实现 `build` 方法，该方法接收输入参数并返回输出结果。

## C

**Chain（链）**
LangChain 中的核心概念，表示一系列组件的顺序执行。在 Langflow 中，Chain 被可视化为节点之间的连接。

**Component（组件）**
Langflow 中的基本构建单元。每个组件代表一个功能单元，如文本加载器、LLM、向量数据库等。

**Chunk（文本块）**
将长文本分割后得到的小段文本。在 RAG 应用中，文档通常被分割成多个 chunk，然后分别进行向量化。

## D

**DAG（有向无环图）**
Directed Acyclic Graph，Langflow Flow 的底层数据结构。DAG 确保了 Flow 的执行顺序是确定且无循环的。

**Document（文档）**
LangChain 中的文档对象，包含文本内容及其元数据。在 Langflow 中，文档在不同组件之间传递。

## E

**Edge（边）**
Flow 中连接两个节点的线，表示数据从源节点流向目标节点。

**Embedding（向量化/嵌入）**
将文本转换为数值向量的过程。向量化后的文本可以用于语义搜索、相似度计算等任务。

## F

**Flow（流程）**
Langflow 中的核心概念，表示一个完整的 AI 应用逻辑。Flow 由多个节点和连接它们的边组成。

**Field（字段）**
组件参数的配置定义。在 Langflow 中，Field 定义了参数的类型、默认值、描述等信息，并自动生成配置界面。

## G

**Graph（图）**
Flow 的另一种称呼，强调其图状结构。

## L

**LLM（大语言模型）**
Large Language Model，如 GPT-4、Claude 等。在 Langflow 中，LLM 通常作为生成节点使用。

**LangChain**
Langflow 的底层框架，提供了构建 AI 应用所需的各类组件和工具。

## M

**Memory（记忆）**
Agent 或 Chain 用于存储和检索历史对话信息的机制。在 Langflow 中，Memory 组件可以保存上下文信息。

## N

**Node（节点）**
Flow 中的基本单元，代表一个组件实例。每个节点都有输入端口和输出端口。

## P

**Prompt（提示词）**
发送给 LLM 的指令或问题。在 Langflow 中，Prompt 可以通过 PromptTemplate 组件动态构建。

**PromptTemplate（提示词模板）**
包含变量的提示词模板，可以在运行时填入具体的值。

## R

**RAG（检索增强生成）**
Retrieval-Augmented Generation，结合信息检索和文本生成的技术。RAG 首先从知识库中检索相关信息，然后将检索结果作为上下文输入 LLM 生成回答。

**Retriever（检索器）**
从向量数据库或知识库中检索相关文档的组件。

## T

**Token（令牌）**
LLM 处理文本的基本单位。不同模型的 token 定义可能不同，通常一个 token 对应几个字符或一个词。

**Tool（工具）**
Agent 可以调用的外部功能，如搜索、计算、API 调用等。在 Langflow 中，Tool 组件可以让 Agent 执行特定的操作。

**Type（类型）**
Langflow 中定义组件输入输出数据类型的方式。类型系统确保了组件之间数据传递的类型安全。

## V

**Vector（向量）**
文本经过向量化后得到的数值数组。向量可以用于计算文本之间的相似度。

**Vector Store（向量数据库）**
专门用于存储和检索向量的数据库，如 Chroma、Pinecone、Weaviate 等。

## W

**WebSocket**
Langflow UI 与 Backend 之间用于实时通信的协议，用于流式输出和实时日志。

