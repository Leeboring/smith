"""LangGraph Supervisor that routes user intent to the correct sub-agent."""

from __future__ import annotations

import logging
from typing import Literal

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from langgraph.graph import END, StateGraph
from langgraph.graph.state import CompiledStateGraph

from smith.agents.state import DutyContext, SmithAgentState, UserRole

logger = logging.getLogger(__name__)

ROUTER_SYSTEM_PROMPT = """\
你是 SMITH 安全值守智能体的调度器。根据用户输入判断应路由到哪个专业智能体。

路由规则:
- **permit**: 涉及作业票/许可证的申请、审批、签发、关闭，风险研判(JSA)，安全措施确认
- **inspection**: 涉及现场巡检、隐患排查、违章记录、整改跟踪、安全检查表
- **monitoring**: 涉及重大危险源监测、气体传感器数据、人员定位、电子围栏、实时告警
- **knowledge**: 涉及HSE法规标准查询、操作规程(SOP)问答、事故案例分析、培训材料
- **general**: 不属于以上任何一类，或为简单问候/闲聊

请只回复一个词作为路由目标: permit / inspection / monitoring / knowledge / general"""


def _make_router_node(llm: BaseChatModel):
    """Factory: returns a router node function."""

    def router(state: SmithAgentState) -> dict:
        messages = state["messages"]
        if not messages:
            return {"next_agent": "general", "context": DutyContext.GENERAL}

        last_msg = messages[-1]
        content = last_msg.content if hasattr(last_msg, "content") else str(last_msg)

        # Quick keyword pre-filter to skip LLM call for obvious cases
        keyword_map: dict[str, DutyContext] = {
            "许可": DutyContext.PERMIT,
            "作业票": DutyContext.PERMIT,
            "办票": DutyContext.PERMIT,
            "审批": DutyContext.PERMIT,
            "JSA": DutyContext.PERMIT,
            "动火": DutyContext.PERMIT,
            "受限空间": DutyContext.PERMIT,
            "高处作业": DutyContext.PERMIT,
            "巡检": DutyContext.INSPECTION,
            "检查": DutyContext.INSPECTION,
            "隐患": DutyContext.INSPECTION,
            "违章": DutyContext.INSPECTION,
            "整改": DutyContext.INSPECTION,
            "监测": DutyContext.MONITORING,
            "告警": DutyContext.MONITORING,
            "传感器": DutyContext.MONITORING,
            "定位": DutyContext.MONITORING,
            "电子围栏": DutyContext.MONITORING,
            "危险源": DutyContext.MONITORING,
            "法规": DutyContext.KNOWLEDGE,
            "标准": DutyContext.KNOWLEDGE,
            "SOP": DutyContext.KNOWLEDGE,
            "操作规程": DutyContext.KNOWLEDGE,
            "事故": DutyContext.KNOWLEDGE,
            "培训": DutyContext.KNOWLEDGE,
        }
        for kw, ctx in keyword_map.items():
            if kw in content:
                logger.info("Keyword route: %s -> %s", kw, ctx)
                return {"next_agent": ctx.value, "context": ctx}

        # Fallback: LLM-based routing
        try:
            response = llm.invoke([
                SystemMessage(content=ROUTER_SYSTEM_PROMPT),
                HumanMessage(content=content[:500]),
            ])
            route = str(response.content).strip().lower()  # type: ignore[arg-type]
            valid_routes = {c.value for c in DutyContext}
            if route not in valid_routes:
                route = DutyContext.GENERAL.value
            logger.info("LLM route: %s -> %s", content[:80], route)
            return {"next_agent": route, "context": DutyContext(route)}
        except Exception:
            logger.exception("Router LLM call failed")
            return {"next_agent": "general", "context": DutyContext.GENERAL}

    return router


def _make_subagent_node(graph: CompiledStateGraph, target_context: DutyContext):
    """Factory: wraps a compiled sub-agent graph as a supervisor node."""

    def node(state: SmithAgentState) -> dict:
        sub_state: dict = {
            "messages": state["messages"],
            "session_id": state["session_id"],
            "user": state["user"],
            "context": target_context,
            "multi_modal": state.get("multi_modal", []),
            "alerts": state.get("alerts", []),
        }
        result = graph.invoke(sub_state)
        response_msgs = result.get("messages", [])
        return {
            "messages": response_msgs,
            "context": target_context,
            "agent_outputs": result.get("agent_outputs", {}),
            "next_agent": "finish",
        }

    return node


def _route_after_router(state: SmithAgentState) -> Literal[
    "permit", "inspection", "monitoring", "knowledge", "general", "finish"
]:
    return state["next_agent"]  # type: ignore[return-value]


def build_supervisor(
    llm: BaseChatModel,
    permit_graph: CompiledStateGraph,
    inspection_graph: CompiledStateGraph,
    monitoring_graph: CompiledStateGraph,
    knowledge_graph: CompiledStateGraph,
) -> CompiledStateGraph:
    """Build the top-level supervisor graph.

    Args:
        llm: Chat model used for intent routing.
        permit_graph: Compiled PermitAgent sub-graph.
        inspection_graph: Compiled InspectionAgent sub-graph.
        monitoring_graph: Compiled MonitoringAgent sub-graph.
        knowledge_graph: Compiled KnowledgeAgent sub-graph.

    Returns:
        A compiled StateGraph ready for invocation.
    """
    builder = StateGraph(SmithAgentState)

    builder.add_node("router", _make_router_node(llm))
    builder.add_node("permit", _make_subagent_node(permit_graph, DutyContext.PERMIT))
    builder.add_node("inspection", _make_subagent_node(inspection_graph, DutyContext.INSPECTION))
    builder.add_node("monitoring", _make_subagent_node(monitoring_graph, DutyContext.MONITORING))
    builder.add_node("knowledge", _make_subagent_node(knowledge_graph, DutyContext.KNOWLEDGE))
    builder.add_node("general", _make_general_node(llm))

    builder.set_entry_point("router")
    builder.add_conditional_edges("router", _route_after_router, {
        "permit": "permit",
        "inspection": "inspection",
        "monitoring": "monitoring",
        "knowledge": "knowledge",
        "general": "general",
        "finish": END,
    })
    builder.add_edge("permit", END)
    builder.add_edge("inspection", END)
    builder.add_edge("monitoring", END)
    builder.add_edge("knowledge", END)
    builder.add_edge("general", END)

    return builder.compile()


def _make_general_node(llm: BaseChatModel):
    """Fallback node for general conversation."""

    def general(state: SmithAgentState) -> dict:
        response = llm.invoke(
            [SystemMessage(content=(
                "你是SMITH安全值守助手。你可以协助作业许可管理、现场巡检、"
                "风险监测和HSE知识查询。请根据用户需求引导到合适的场景。"
            ))]
            + state["messages"]
        )
        return {
            "messages": [response],
            "next_agent": "finish",
        }

    return general
