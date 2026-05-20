"""Core state definitions for the SMITH agent system.

All agents share a unified state graph. LangGraph's `add_messages` reducer
automatically appends new messages rather than overwriting.
"""

from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from typing import Annotated, Any, TypedDict

from langchain_core.messages import BaseMessage
from langgraph.graph.message import add_messages
from pydantic import BaseModel, Field


# ── Enums ────────────────────────────────────────────────────────────────────


class DutyContext(StrEnum):
    PERMIT = "permit"
    INSPECTION = "inspection"
    MONITORING = "monitoring"
    KNOWLEDGE = "knowledge"
    GENERAL = "general"


class UserRole(StrEnum):
    OPERATOR = "operator"          # 操作工
    SAFETY_OFFICER = "safety_officer"  # 安全员
    APPROVER = "approver"          # 审批人
    SUPERVISOR = "supervisor"      # 现场监督
    ADMIN = "admin"                # 管理员


class PermitType(StrEnum):
    HOT_WORK = "hot_work"                # 动火作业
    CONFINED_SPACE = "confined_space"    # 受限空间
    HEIGHT_WORK = "height_work"          # 高处作业
    ELECTRICAL = "electrical"            # 临时用电
    EXCAVATION = "excavation"            # 动土作业
    BLIND_PLATE = "blind_plate"          # 盲板抽堵
    LIFTING = "lifting"                  # 起重作业


class RiskLevel(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class PermitStatus(StrEnum):
    DRAFT = "draft"
    SUBMITTED = "submitted"
    UNDER_REVIEW = "under_review"
    APPROVED = "approved"
    REJECTED = "rejected"
    IN_PROGRESS = "in_progress"
    SUSPENDED = "suspended"
    CLOSED = "closed"


class FindingSeverity(StrEnum):
    OBSERVATION = "observation"    # 观察项
    MINOR = "minor"                # 一般隐患
    MAJOR = "major"                # 重大隐患
    CRITICAL = "critical"          # 紧急/停工


class AlertLevel(StrEnum):
    INFO = "info"
    WARNING = "warning"
    CRITICAL = "critical"


# ── Embedded models (serialisable sub-structures) ────────────────────────────


class UserProfile(BaseModel):
    user_id: str
    name: str
    role: UserRole
    department: str = ""
    location: str = ""


class MediaInput(BaseModel):
    """A multi-modal input: image, video frame, or audio."""

    type: str = "image"  # image | video | audio
    data_url: str = ""   # base64 data URL or file path
    description: str = ""


class GeoPoint(BaseModel):
    lat: float
    lng: float
    altitude: float = 0.0


class Alert(BaseModel):
    alert_id: str
    level: AlertLevel
    source: str            # e.g. "gas_sensor_A1", "geofence_zone_3"
    message: str
    location: GeoPoint | None = None
    created_at: datetime = Field(default_factory=datetime.now)
    acknowledged: bool = False


# ── Main agent state ─────────────────────────────────────────────────────────


class SmithAgentState(TypedDict):
    """Unified state shared across all sub-agents.

    `messages` uses the `add_messages` reducer so each node contributes
    without overwriting prior messages.
    """

    messages: Annotated[list[BaseMessage], add_messages]
    session_id: str
    user: UserProfile
    context: DutyContext
    multi_modal: list[MediaInput]
    alerts: list[Alert]
    agent_outputs: dict[str, Any]
    next_agent: str
    error: str
