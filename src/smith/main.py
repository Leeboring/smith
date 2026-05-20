"""SMITH Safety Duty Agent — FastAPI entry point.

Start with:
    uvicorn smith.main:app --reload
"""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from langchain_openai import ChatOpenAI

from smith.agents import (
    build_inspection_agent,
    build_knowledge_agent,
    build_monitoring_agent,
    build_permit_agent,
    build_supervisor,
)
from smith.api import routes as api_routes
from smith.api import websocket as ws_routes
from smith.api.routes import set_agent_graph
from smith.config import get_settings
from smith.services import RAGService
from smith.storage.vector_store import build_vector_store
from smith.tools import (
    ack_alert,
    analyze_image,
    approve_permit,
    assess_risk,
    check_personnel_cert,
    check_threshold,
    close_permit,
    create_alert,
    create_finding,
    create_permit,
    detect_hazards,
    detect_ppe,
    detect_unsafe_behavior,
    generate_checklist,
    geofence_check,
    get_area_safety_status,
    ocr_permit,
    query_sensor_data,
    recommend_controls,
    track_personnel,
    track_rectification,
)

logging.basicConfig(level=logging.INFO, format="%(levelname)s [%(name)s] %(message)s")
logger = logging.getLogger(__name__)

settings = get_settings()

# ── Tool sets per agent ──────────────────────────────────────────────────────

PERMIT_TOOLS = [
    create_permit,
    assess_risk,
    recommend_controls,
    approve_permit,
    close_permit,
    check_personnel_cert,
]

INSPECTION_TOOLS = [
    generate_checklist,
    analyze_image,
    create_finding,
    track_rectification,
    detect_ppe,
    detect_unsafe_behavior,
    detect_hazards,
    ocr_permit,
]

MONITORING_TOOLS = [
    query_sensor_data,
    check_threshold,
    create_alert,
    ack_alert,
    track_personnel,
    geofence_check,
    get_area_safety_status,
]

KNOWLEDGE_TOOLS = [
    # Populated at startup once RAG service is ready
]


def _create_llm() -> ChatOpenAI:
    return ChatOpenAI(
        model=settings.llm_model,
        base_url=settings.llm_base_url,
        temperature=settings.llm_temperature,
        max_tokens=settings.llm_max_tokens,
        api_key=settings.openai_api_key or "sk-placeholder",
    )


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Build all agent graphs at startup."""
    logger.info("Initializing SMITH agent graphs...")

    llm = _create_llm()

    # ── RAG / Knowledge base (best-effort, requires embedding provider) ───
    rag_service: RAGService | None = None
    embedding_api_key = settings.openai_api_key
    embedding_configured = bool(
        embedding_api_key and embedding_api_key != "sk-placeholder"
        and settings.embedding_base_url
    )
    if embedding_configured:
        try:
            from langchain_openai import OpenAIEmbeddings
            embeddings = OpenAIEmbeddings(
                model=settings.embedding_model,
                base_url=settings.embedding_base_url,
                api_key=embedding_api_key,
            )
            vector_store = build_vector_store(embeddings)
            rag_service = RAGService(vector_store)
            logger.info("RAG knowledge base initialized")
        except Exception:
            logger.warning("RAG knowledge base unavailable (API unreachable)")
    else:
        logger.info("Embedding provider not configured — RAG knowledge base disabled")

    # Patch knowledge tools (with or without RAG)
    from langchain_core.tools import tool as make_tool

    @make_tool
    def search_regulations(query: str) -> list[dict]:
        """搜索HSE法规标准知识库。

        Args:
            query: 搜索关键词或问题(如: 动火作业安全距离, 受限空间气体标准)

        Returns:
            相关法规标准文档列表
        """
        if rag_service is None:
            return [{"content": "知识库未配置(需要 OpenAI API Key)", "metadata": {}, "score": 0}]
        return rag_service.search_regulations(query)

    @make_tool
    def query_sop(topic: str) -> list[dict]:
        """查询安全操作规程(SOP)。

        Args:
            topic: 操作规程主题(如: 动火作业, 受限空间, 高处作业)

        Returns:
            操作规程文档列表
        """
        if rag_service is None:
            return [{"content": "知识库未配置(需要 OpenAI API Key)", "metadata": {}, "score": 0}]
        return rag_service.query_sop(topic)

    @make_tool
    def match_case(scenario: str) -> list[dict]:
        """匹配历史事故案例。

        Args:
            scenario: 当前场景描述

        Returns:
            相似事故案例列表
        """
        if rag_service is None:
            return [{"content": "知识库未配置(需要 OpenAI API Key)", "metadata": {}, "score": 0}]
        return rag_service.match_case(scenario)

    @make_tool
    def generate_training(topic: str, audience: str = "操作工") -> dict:
        """生成安全培训材料要点。

        Args:
            topic: 培训主题
            audience: 培训对象(操作工/安全员/审批人/全员)

        Returns:
            培训材料大纲
        """
        if rag_service is None:
            return {"topic": topic, "audience": audience, "key_points": ["知识库未配置"], "estimated_duration_min": 0}
        docs = rag_service.search_regulations(f"{topic} 培训 {audience}")
        return {
            "topic": topic,
            "audience": audience,
            "key_points": [d["content"][:200] for d in docs[:3]],
            "estimated_duration_min": 30,
        }

    knowledge_tools = [search_regulations, query_sop, match_case, generate_training]

    # Build sub-agents
    permit_graph = build_permit_agent(llm, PERMIT_TOOLS)
    inspection_graph = build_inspection_agent(llm, INSPECTION_TOOLS)
    monitoring_graph = build_monitoring_agent(llm, MONITORING_TOOLS)
    knowledge_graph = build_knowledge_agent(llm, knowledge_tools)

    supervisor_graph = build_supervisor(
        llm, permit_graph, inspection_graph, monitoring_graph, knowledge_graph,
    )

    set_agent_graph(supervisor_graph)
    logger.info("SMITH agent graphs initialized (4 sub-agents + supervisor)")

    yield

    logger.info("SMITH agent shutting down")


app = FastAPI(
    title="SMITH Safety Duty Agent",
    description="Multi-modal HSE safety agent for work permits, inspections, monitoring, and compliance",
    version="0.1.0",
    lifespan=lifespan,
)

app.include_router(api_routes.router)
app.include_router(ws_routes.router)
app.mount("/static", StaticFiles(directory="src/smith/static", html=True), name="static")


@app.get("/")
async def root():
    from fastapi.responses import RedirectResponse
    return RedirectResponse(url="/static/index.html")


@app.get("/health")
async def health():
    return {"status": "ok", "service": "smith"}
