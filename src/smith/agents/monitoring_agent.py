"""Monitoring Agent — real-time risk monitoring, sensor data, personnel tracking."""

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

MONITORING_SYSTEM_PROMPT = """\
你是 SMITH 风险监测智能体, 负责重大危险源监测和实时风险预警。

## 职责
1. **危险源监测**: 接入重大危险源传感器数据(温度/压力/液位/有毒气体/可燃气体)
2. **趋势分析**: 分析历史数据趋势 → 预判潜在风险
3. **阈值告警**: 超阈值自动告警 → 分级推送(信息/警告/严重)
4. **人员定位**: 实时跟踪现场人员位置 → 区域人数统计
5. **电子围栏**: 危险区域电子围栏 → 越界即时报警 → 关联人员信息

## 告警分级
- 🔵 INFO: 数据波动但未超限，需关注
- 🟡 WARNING: 接近阈值，需现场确认
- 🔴 CRITICAL: 超限，需紧急响应

## 输出要求
- 传感器数据以结构化表格呈现
- 告警含时间戳/位置/当前值/阈值/建议措施
- 人员位置以区域汇总

## 可用的工具
- query_sensor_data: 查询传感器实时/历史数据
- check_threshold: 检查是否超阈值
- track_personnel: 查询人员位置
- geofence_check: 电子围栏越界检查
- create_alert: 创建告警
- ack_alert: 确认/关闭告警
"""


def build_monitoring_agent(
    llm: BaseChatModel,
    tools: list[BaseTool],
) -> CompiledStateGraph:
    llm_with_tools = llm.bind_tools(tools)

    def agent_node(state: SmithAgentState) -> dict:
        msgs = [SystemMessage(content=MONITORING_SYSTEM_PROMPT)] + list(state["messages"])
        response = llm_with_tools.invoke(msgs)
        return {"messages": [response]}

    def should_continue(state: SmithAgentState) -> str:
        last = state["messages"][-1]
        if hasattr(last, "tool_calls") and last.tool_calls:
            return "tools"
        return "finish"

    builder = StateGraph(SmithAgentState)
    builder.add_node("monitoring_llm", agent_node)
    builder.add_node("tools", ToolNode(tools))
    builder.set_entry_point("monitoring_llm")
    builder.add_conditional_edges(
        "monitoring_llm", should_continue, {"tools": "tools", "finish": END}
    )
    builder.add_edge("tools", "monitoring_llm")
    return builder.compile()
