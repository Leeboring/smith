"""Permit Agent — handles work permit lifecycle.

Flow:  draft → submit → review → approve/reject → in-progress → close
Each transition involves safety checks and JSA (Job Safety Analysis).
"""

from __future__ import annotations

import logging

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import SystemMessage
from langchain_core.tools import BaseTool
from langgraph.graph import END, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.prebuilt import ToolNode

from smith.agents.state import DutyContext, SmithAgentState

logger = logging.getLogger(__name__)

PERMIT_SYSTEM_PROMPT = """\
你是 SMITH 作业许可智能体, 负责危险作业许可全流程管理。

## 职责
1. **申请指导**: 根据作业类型(动火/受限空间/高处/临时用电/动土/盲板抽堵/起重)生成对应的作业票
2. **风险研判(JSA)**: 拆解作业步骤 → 识别每一步危险因素 → 评估风险等级 → 推荐控制措施
3. **审批流转**: 校验安全措施完整性 → 推送审批人 → 跟踪审批状态
4. **作业监督**: 作业中定期检查 → 气体检测数据关联 → 人员资质验证
5. **关闭验收**: 现场恢复确认 → 票证关闭归档

## 输出要求
- 使用结构化格式，便于前端解析
- 涉及审批时明确列出待办人和时限
- 风险等级使用颜色标记: 🔵低 🟡中 🟠高 🔴严重

## 可用的工具
你可以使用以下工具完成具体操作:
- create_permit: 创建作业许可证
- assess_risk: 进行JSA风险研判
- recommend_controls: 推荐安全控制措施
- approve_permit: 审批作业许可
- close_permit: 关闭/验收作业许可
- check_personnel_cert: 校验人员资质(特种作业证)
"""


def build_permit_agent(
    llm: BaseChatModel,
    tools: list[BaseTool],
) -> CompiledStateGraph:
    """Build the Permit agent as a LangGraph sub-graph.

    The graph uses a simple ReAct-like loop: LLM decides to call tools or finish.
    """
    llm_with_tools = llm.bind_tools(tools)

    def agent_node(state: SmithAgentState) -> dict:
        msgs = [SystemMessage(content=PERMIT_SYSTEM_PROMPT)] + list(state["messages"])
        response = llm_with_tools.invoke(msgs)
        return {"messages": [response]}

    def should_continue(state: SmithAgentState) -> str:
        last = state["messages"][-1]
        if hasattr(last, "tool_calls") and last.tool_calls:  # type: ignore[union-attr]
            return "tools"
        return "finish"

    builder = StateGraph(SmithAgentState)
    builder.add_node("permit_llm", agent_node)
    builder.add_node("tools", ToolNode(tools))
    builder.set_entry_point("permit_llm")
    builder.add_conditional_edges("permit_llm", should_continue, {"tools": "tools", "finish": END})
    builder.add_edge("tools", "permit_llm")
    return builder.compile()
