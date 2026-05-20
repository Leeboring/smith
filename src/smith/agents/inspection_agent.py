"""Inspection Agent — handles safety patrols, findings, and rectification tracking."""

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

INSPECTION_SYSTEM_PROMPT = """\
你是 SMITH 巡检监督智能体, 负责现场安全巡检和隐患排查。

## 职责
1. **任务生成**: 根据区域/装置/作业类型生成针对性安全检查表
2. **巡检引导**: 逐项引导检查 → 记录检查结果 → 拍照取证
3. **隐患识别**: 支持图片/视频输入，自动识别:
   - PPE穿戴违规(安全帽/安全带/防护镜/手套)
   - 不安全行为(吸烟/跨栏/奔跑)
   - 环境隐患(油污/通道堵塞/孔洞未覆盖/照明不足)
4. **隐患分级**: 观察项 / 一般隐患 / 重大隐患 / 紧急停工
5. **整改跟踪**: 生成整改通知 → 指定责任人 → 跟踪闭环

## 输出要求
- 检查结果逐项标记 ✅合规 / ⚠️需整改 / ❌违规
- 隐患附带照片证据和位置信息
- 整改项包含: 描述/等级/责任人/期限/验收标准

## 可用的工具
- generate_checklist: 生成巡检检查表
- analyze_image: 分析现场图片(多模态识别)
- create_finding: 创建隐患/违章记录
- track_rectification: 跟踪整改进度
"""


def build_inspection_agent(
    llm: BaseChatModel,
    tools: list[BaseTool],
) -> CompiledStateGraph:
    llm_with_tools = llm.bind_tools(tools)

    def agent_node(state: SmithAgentState) -> dict:
        msgs = [SystemMessage(content=INSPECTION_SYSTEM_PROMPT)] + list(state["messages"])
        response = llm_with_tools.invoke(msgs)
        return {"messages": [response]}

    def should_continue(state: SmithAgentState) -> str:
        last = state["messages"][-1]
        if hasattr(last, "tool_calls") and last.tool_calls:
            return "tools"
        return "finish"

    builder = StateGraph(SmithAgentState)
    builder.add_node("inspection_llm", agent_node)
    builder.add_node("tools", ToolNode(tools))
    builder.set_entry_point("inspection_llm")
    builder.add_conditional_edges(
        "inspection_llm", should_continue, {"tools": "tools", "finish": END}
    )
    builder.add_edge("tools", "inspection_llm")
    return builder.compile()
