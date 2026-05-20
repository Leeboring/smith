"""Integration tests for the agent graphs (mock LLM)."""

from __future__ import annotations

from typing import Any
from unittest.mock import MagicMock, patch

import pytest
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage, HumanMessage, ToolMessage
from langgraph.graph.state import CompiledStateGraph

from smith.agents import (
    DutyContext,
    SmithAgentState,
    UserProfile,
    UserRole,
    build_inspection_agent,
    build_knowledge_agent,
    build_monitoring_agent,
    build_permit_agent,
)
from smith.agents.supervisor import build_supervisor
from smith.tools import (
    create_alert,
    create_finding,
    create_permit,
    generate_checklist,
    query_sensor_data,
)


def _mock_llm(return_content: str, tool_calls: list[dict] | None = None) -> BaseChatModel:
    """Create a mock LLM that returns a fixed response."""
    mock = MagicMock(spec=BaseChatModel)
    msg = AIMessage(content=return_content)
    if tool_calls:
        msg = AIMessage(content=return_content, tool_calls=tool_calls)
    mock.invoke.return_value = msg
    mock.bind_tools.return_value = mock
    return mock


def _dummy_state(context: DutyContext = DutyContext.GENERAL) -> SmithAgentState:
    return {
        "messages": [HumanMessage(content="hello")],
        "session_id": "test-session",
        "user": UserProfile(user_id="U1", name="测试", role=UserRole.SAFETY_OFFICER),
        "context": context,
        "multi_modal": [],
        "alerts": [],
        "agent_outputs": {},
        "next_agent": "",
        "error": "",
    }


# ── Sub-agent tests ──────────────────────────────────────────────────────────


class TestPermitAgent:
    def test_simple_response(self):
        llm = _mock_llm("已为您创建动火作业许可证")
        agent = build_permit_agent(llm, [create_permit])
        state = _dummy_state(DutyContext.PERMIT)
        result = agent.invoke(state)
        msgs = result["messages"]
        assert len(msgs) > 1

    def test_with_tool_call(self):
        llm = _mock_llm("正在创建...", tool_calls=[{
            "name": "create_permit",
            "id": "call_001",
            "args": {
                "permit_type": "hot_work",
                "work_description": "焊接动火",
                "location": "储罐区",
                "applicant_id": "W001",
                "planned_start": "2026-05-20T08:00:00",
                "planned_end": "2026-05-20T17:00:00",
            },
        }])
        agent = build_permit_agent(llm, [create_permit])
        state = _dummy_state(DutyContext.PERMIT)
        result = agent.invoke(state)
        # Should have AIMessage + ToolMessage
        assert len(result["messages"]) >= 2


class TestInspectionAgent:
    def test_simple_response(self):
        llm = _mock_llm("这是巡检检查表，请逐项检查。")
        agent = build_inspection_agent(llm, [generate_checklist, create_finding])
        state = _dummy_state(DutyContext.INSPECTION)
        result = agent.invoke(state)
        assert len(result["messages"]) > 1


class TestMonitoringAgent:
    def test_query_sensors(self):
        llm = _mock_llm("正在查询传感器...", tool_calls=[{
            "name": "query_sensor_data",
            "id": "call_002",
            "args": {"area": "储罐区"},
        }])
        agent = build_monitoring_agent(llm, [query_sensor_data, create_alert])
        state = _dummy_state(DutyContext.MONITORING)
        result = agent.invoke(state)
        assert len(result["messages"]) >= 2


class TestKnowledgeAgent:
    def test_simple_response(self):
        llm = _mock_llm("根据GB 30871, 动火作业前必须进行可燃气体检测。")
        agent = build_knowledge_agent(llm, [])
        state = _dummy_state(DutyContext.KNOWLEDGE)
        result = agent.invoke(state)
        assert len(result["messages"]) > 1


# ── Supervisor test ──────────────────────────────────────────────────────────


class TestSupervisor:
    def test_keyword_route_permit(self):
        """Router should pick up '办票' keyword without LLM call."""
        llm = _mock_llm("unused")  # LLM should not be called for keyword routes
        # Build stub sub-agents that echo back
        permit_g = build_permit_agent(_mock_llm("许可已创建"), [create_permit])
        inspect_g = build_inspection_agent(_mock_llm("巡检开始"), [generate_checklist])
        monitor_g = build_monitoring_agent(_mock_llm("监测中"), [query_sensor_data])
        know_g = build_knowledge_agent(_mock_llm("法规查询结果"), [])

        sup = build_supervisor(llm, permit_g, inspect_g, monitor_g, know_g)

        state: SmithAgentState = {
            "messages": [HumanMessage(content="帮我办一张动火作业票")],
            "session_id": "s1",
            "user": UserProfile(user_id="u1", name="李明", role=UserRole.OPERATOR),
            "context": DutyContext.GENERAL,
            "multi_modal": [],
            "alerts": [],
            "agent_outputs": {},
            "next_agent": "",
            "error": "",
        }
        result = sup.invoke(state)
        assert result["context"] == DutyContext.PERMIT

    def test_keyword_route_inspection(self):
        llm = _mock_llm("unused")
        permit_g = build_permit_agent(_mock_llm("ok"), [create_permit])
        inspect_g = build_inspection_agent(_mock_llm("ok"), [generate_checklist])
        monitor_g = build_monitoring_agent(_mock_llm("ok"), [query_sensor_data])
        know_g = build_knowledge_agent(_mock_llm("ok"), [])

        sup = build_supervisor(llm, permit_g, inspect_g, monitor_g, know_g)

        state: SmithAgentState = {
            "messages": [HumanMessage(content="帮我看一下储罐区有没有隐患")],
            "session_id": "s1",
            "user": UserProfile(user_id="u1", name="张强", role=UserRole.SAFETY_OFFICER),
            "context": DutyContext.GENERAL,
            "multi_modal": [],
            "alerts": [],
            "agent_outputs": {},
            "next_agent": "",
            "error": "",
        }
        result = sup.invoke(state)
        assert result["context"] == DutyContext.INSPECTION

    def test_general_fallback(self):
        llm = _mock_llm("general")
        permit_g = build_permit_agent(_mock_llm("ok"), [create_permit])
        inspect_g = build_inspection_agent(_mock_llm("ok"), [generate_checklist])
        monitor_g = build_monitoring_agent(_mock_llm("ok"), [query_sensor_data])
        know_g = build_knowledge_agent(_mock_llm("ok"), [])

        sup = build_supervisor(llm, permit_g, inspect_g, monitor_g, know_g)

        state: SmithAgentState = {
            "messages": [HumanMessage(content="你好")],
            "session_id": "s1",
            "user": UserProfile(user_id="u1", name="赵华", role=UserRole.OPERATOR),
            "context": DutyContext.GENERAL,
            "multi_modal": [],
            "alerts": [],
            "agent_outputs": {},
            "next_agent": "",
            "error": "",
        }
        result = sup.invoke(state)
        assert result["context"] in [DutyContext.GENERAL, DutyContext.KNOWLEDGE]
