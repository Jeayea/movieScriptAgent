import os
from datetime import datetime
from typing import TypedDict, Literal
from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.graph import StateGraph, END
from search_tool import search_with_playwright

MODEL_NAME = "gemini-2.5-flash"

class AgentState(TypedDict):
    mode: Literal["new", "continue"]
    topic: str
    style: str
    previous_content: str
    summary: str
    search_query: str
    research_data: str
    outline: str
    script: str

def save_to_file(topic: str, content: str, mode: str):
    output_dir = "output"
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    safe_topic = "".join([c for c in topic if c.isalnum() or c in (' ', '-', '_')]).strip()[:10]
    prefix = "continuation" if mode == "continue" else "script"
    filename = f"{output_dir}/{prefix}_{timestamp}_{safe_topic}.md"
    
    with open(filename, "w", encoding="utf-8") as f:
        f.write(content)
    return filename

def load_local_files():
    output_dir = "output"
    if not os.path.exists(output_dir):
        return []
    files = [f for f in os.listdir(output_dir) if f.endswith(".md")]
    return sorted(files, reverse=True)

def read_file_content(filename):
    path = os.path.join("output", filename)
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            return f.read()
    return ""

def research_node(state: AgentState):
    topic = state['topic']
    llm = ChatGoogleGenerativeAI(model=MODEL_NAME, temperature=0)
    query_msg = llm.invoke(f"为'{topic}'生成一个搜索关键词，只返回关键词。")
    search_query = query_msg.content.strip()
    research_context = search_with_playwright(search_query)
    return {"search_query": search_query, "research_data": research_context}

def summarize_node(state: AgentState):
    prev_content = state['previous_content']
    llm = ChatGoogleGenerativeAI(model=MODEL_NAME, temperature=0.5)
    prompt = f"""
    阅读以下已有的剧本内容，生成一份详细摘要。
    包含：当前剧情进展、角色状态、未解决的冲突。
    
    剧本内容:
    {prev_content[:20000]}
    """
    response = llm.invoke(prompt)
    return {"summary": response.content}

def architect_node(state: AgentState):
    mode = state['mode']
    topic = state['topic']
    style = state['style']
    llm = ChatGoogleGenerativeAI(model=MODEL_NAME, temperature=0.7)
    
    if mode == "new":
        research = state['research_data']
        prompt = f"""
        创作一个新电影大纲。
        主题: {topic}
        风格: {style}
        背景资料: {research}
        要求: 包含Logline, 角色小传, 三幕式结构详情。
        """
    else:
        summary = state['summary']
        prompt = f"""
        基于前作摘要，为下一幕设计大纲。
        续写方向: {topic}
        风格: {style}
        前情摘要: {summary}
        要求: 设计紧接上文的剧情大纲，包含新冲突和场景列表。
        """
    
    response = llm.invoke(prompt)
    return {"outline": response.content}

def writer_node(state: AgentState):
    outline = state['outline']
    style = state['style']
    mode = state['mode']
    llm = ChatGoogleGenerativeAI(model=MODEL_NAME, temperature=0.8)
    
    task_desc = "编写完整剧本" if mode == "new" else "编写续集剧本"
    
    prompt = f"""
    {task_desc}
    大纲: {outline}
    风格: {style}
    要求: 使用标准Screenplay格式，内容充实。
    """
    
    response = llm.invoke(prompt)
    return {"script": response.content}

def route_start(state: AgentState):
    if state['mode'] == 'continue':
        return "summarizer"
    return "researcher"

def build_graph():
    workflow = StateGraph(AgentState)

    workflow.add_node("researcher", research_node)
    workflow.add_node("summarizer", summarize_node)
    workflow.add_node("architect", architect_node)
    workflow.add_node("writer", writer_node)

    workflow.set_conditional_entry_point(
        route_start,
        {
            "researcher": "researcher",
            "summarizer": "summarizer"
        }
    )

    workflow.add_edge("researcher", "architect")
    workflow.add_edge("summarizer", "architect")
    workflow.add_edge("architect", "writer")
    workflow.add_edge("writer", END)

    return workflow.compile()