import os
from typing import TypedDict, Literal, List
from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from langchain_neo4j import Neo4jGraph, Neo4jVector
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langgraph.graph import StateGraph, START, END

# ============================================================
# 1. 定义共享状态 (State)
# ============================================================
class GraphRAGState(TypedDict):
    question: str
    route: str                # 路由决策结果
    vector_context: str       # 向量检索得到的上下文
    graph_context: str        # 图谱查询得到的上下文
    answer: str               # 最终答案

# ============================================================
# 2. 初始化基础设施
# ============================================================
llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)

# 连接 Neo4j（假设已有图数据，若无数据也可先连上）
graph = Neo4jGraph(
    url=os.getenv("NEO4J_URI"),
    username=os.getenv("NEO4J_USERNAME"),
    password=os.getenv("NEO4J_PASSWORD"),
)

# 向量检索器（需确保 Neo4j 中已有向量索引；若无，可先跳过向量分支的测试）
try:
    vector_store = Neo4jVector.from_existing_graph(
        embedding=OpenAIEmbeddings(),
        url=os.getenv("NEO4J_URI"),
        username=os.getenv("NEO4J_USERNAME"),
        password=os.getenv("NEO4J_PASSWORD"),
        node_label="Chunk",
        text_node_properties=["text"],
        embedding_node_property="embedding",
    )
    retriever = vector_store.as_retriever(search_kwargs={"k": 4})
except Exception as e:
    print(f"向量检索器初始化失败（可能缺少索引）: {e}")
    retriever = None

# ============================================================
# 3. 定义节点函数
# ============================================================

def route_question(state: GraphRAGState) -> GraphRAGState:
    """路由节点：判断问题适合向量检索还是图谱查询"""
    prompt = ChatPromptTemplate.from_messages([
        ("system", "你是一个查询路由助手。判断用户问题更适合哪种检索方式：\n"
                   "- 'vector'：适合语义模糊、概念解释、文档内容查找的问题\n"
                   "- 'graph'：适合涉及具体实体关系、结构化查询的问题（如‘谁负责什么’）\n"
                   "只返回 'vector' 或 'graph'。"),
        ("human", "{question}")
    ])
    chain = prompt | llm | StrOutputParser()
    decision = chain.invoke({"question": state["question"]}).strip().lower()
    
    # 兜底：如果模型返回了意料之外的内容，默认走向量
    if decision not in ("vector", "graph"):
        decision = "vector"
    
    print(f"[路由决策] 问题: {state['question']} -> {decision}")
    return {"route": decision}


def vector_retrieve(state: GraphRAGState) -> GraphRAGState:
    """向量检索节点：从 Neo4j 向量索引中检索相关文档片段"""
    if retriever is None:
        return {"vector_context": "向量检索不可用（缺少索引或配置）。"}
    docs = retriever.invoke(state["question"])
    context = "\n\n".join([d.page_content for d in docs])
    print(f"[向量检索] 命中 {len(docs)} 条片段")
    return {"vector_context": context}


def graph_query(state: GraphRAGState) -> GraphRAGState:
    """图谱查询节点：让 LLM 生成 Cypher 并执行，获取结构化结果"""
    # 获取图 schema，帮助 LLM 生成正确的 Cypher
    schema = graph.schema
    
    cypher_prompt = ChatPromptTemplate.from_messages([
        ("system", "你是一位 Neo4j Cypher 专家。根据给定的图 schema，将用户问题转化为一条 Cypher 查询。\n"
                   "只返回 Cypher 语句本身，不要加任何解释或 markdown 标记。\n\n"
                   "图 Schema:\n{schema}"),
        ("human", "{question}")
    ])
    
    cypher_chain = cypher_prompt | llm | StrOutputParser()
    cypher = cypher_chain.invoke({"schema": schema, "question": state["question"]}).strip()
    
    # 清理可能出现的 markdown 代码块标记
    cypher = cypher.replace("```cypher", "").replace("```", "").strip()
    print(f"[图谱查询] 生成 Cypher: {cypher}")
    
    try:
        result = graph.query(cypher)
        graph_context = str(result) if result else "图谱查询未返回结果。"
    except Exception as e:
        graph_context = f"图谱查询执行失败: {e}"
    
    return {"graph_context": graph_context}


def generate_answer(state: GraphRAGState) -> GraphRAGState:
    """答案生成节点：汇总检索到的上下文，生成最终回答"""
    # 根据路由结果选择对应的上下文
    if state["route"] == "vector":
        context = state.get("vector_context", "")
        source_label = "文档片段"
    else:
        context = state.get("graph_context", "")
        source_label = "知识图谱"
    
    prompt = ChatPromptTemplate.from_messages([
        ("system", "你是一个知识助手。仅基于以下提供的上下文回答用户问题。\n"
                   "如果上下文不足以回答，请如实说明。\n\n"
                   f"上下文来源：{source_label}\n"
                   "上下文内容：\n{context}"),
        ("human", "{question}")
    ])
    
    chain = prompt | llm | StrOutputParser()
    answer = chain.invoke({"context": context, "question": state["question"]})
    return {"answer": answer}

# ============================================================
# 4. 构建 LangGraph 工作流
# ============================================================
builder = StateGraph(GraphRAGState)

# 添加节点
builder.add_node("router", route_question)
builder.add_node("vector_retrieve", vector_retrieve)
builder.add_node("graph_query", graph_query)
builder.add_node("generate", generate_answer)

# 入口：从 START 到路由节点
builder.add_edge(START, "router")

# 条件路由：根据 route 字段的值，决定走向量分支还是图谱分支
builder.add_conditional_edges(
    "router",
    lambda state: state["route"],  # 读取路由结果
    {
        "vector": "vector_retrieve",
        "graph": "graph_query",
    }
)

# 两条分支都汇入答案生成节点
builder.add_edge("vector_retrieve", "generate")
builder.add_edge("graph_query", "generate")

# 生成完成后结束
builder.add_edge("generate", END)

# 编译
graph_app = builder.compile()

# ============================================================
# 5. 运行示例
# ============================================================
if __name__ == "__main__":
    # 示例问题：你可以替换成与你 Neo4j 数据相关的内容
    test_questions = [
        "有哪些员工参与了 Spark 项目？",           # 预期走向 graph 分支
        "解释一下什么是数据血缘（data lineage）",  # 预期走向 vector 分支
    ]
    
    for q in test_questions:
        print("\n" + "="*60)
        print(f"用户问题: {q}")
        result = graph_app.invoke({
            "question": q,
            "route": "",
            "vector_context": "",
            "graph_context": "",
            "answer": ""
        })
        print(f"\n[最终答案]\n{result['answer']}")