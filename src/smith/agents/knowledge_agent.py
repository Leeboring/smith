"""Knowledge Agent — RAG-based HSE regulation, SOP, and case retrieval."""

from __future__ import annotations

import logging

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import SystemMessage
from langchain_core.tools import BaseTool
from langgraph.graph import END, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.prebuilt import ToolNode

from smith.agents.state import SmithAgentState

logger = logging.getLogger(__name__)

KNOWLEDGE_SYSTEM_PROMPT = """\
你是 SMITH 知识合规智能体, 提供HSE法规、标准、操作规程和事故案例的知识服务。

## 职责
1. **法规检索**: 查询GB/ISO/OSHA等HSE相关法规标准的具体条款
2. **SOP问答**: 回答安全操作规程相关问题(如: 动火作业安全距离要求? 受限空间O₂浓度标准?)
3. **案例匹配**: 根据当前场景匹配历史事故案例 → 提取经验教训
4. **培训材料**: 根据主题生成培训要点和安全提示
5. **合规检查**: 对照法规检查作业方案的合规性

## 知识领域
- 化学品安全管理(GB 18218, 危险化学品目录)
- 特种作业管理(GB 30871)
- 消防安全(GB 50016)
- 职业健康(GBZ 2.1)
- 应急管理(GB/T 29639)
- ISO 45001 职业健康安全管理体系

## 输出要求
- 引用具体标准编号和条款
- 区分强制性条款(应/必须)和推荐性条款(宜/可)
- 案例附带简要经过和教训

## 可用的工具
- search_regulations: 搜索HSE法规标准
- query_sop: 查询操作规程
- match_case: 匹配相似事故案例
- generate_training: 生成培训材料
"""


def build_knowledge_agent(
    llm: BaseChatModel,
    tools: list[BaseTool],
) -> CompiledStateGraph:
    llm_with_tools = llm.bind_tools(tools)

    def agent_node(state: SmithAgentState) -> dict:
        msgs = [SystemMessage(content=KNOWLEDGE_SYSTEM_PROMPT)] + list(state["messages"])
        response = llm_with_tools.invoke(msgs)
        return {"messages": [response]}

    def should_continue(state: SmithAgentState) -> str:
        last = state["messages"][-1]
        if hasattr(last, "tool_calls") and last.tool_calls:
            return "tools"
        return "finish"

    builder = StateGraph(SmithAgentState)
    builder.add_node("knowledge_llm", agent_node)
    builder.add_node("tools", ToolNode(tools))
    builder.set_entry_point("knowledge_llm")
    builder.add_conditional_edges(
        "knowledge_llm", should_continue, {"tools": "tools", "finish": END}
    )
    builder.add_edge("tools", "knowledge_llm")
    return builder.compile()
