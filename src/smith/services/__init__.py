"""Business-logic services that tools delegate to."""

from __future__ import annotations

from typing import Any

from smith.storage.database import (
    AlertRecord,
    Finding,
    Permit,
)


# ── Permit service ───────────────────────────────────────────────────────────


class PermitService:
    """(Stub) Permit business logic. In production, backed by a real DB session."""

    @staticmethod
    def create(data: dict[str, Any]) -> dict:
        return data

    @staticmethod
    def get(permit_id: str) -> dict:
        return {"permit_id": permit_id, "status": "draft"}

    @staticmethod
    def update_status(permit_id: str, status: str, **kwargs: Any) -> dict:
        return {"permit_id": permit_id, "status": status, **kwargs}


# ── Inspection service ──────────────────────────────────────────────────────


class InspectionService:
    @staticmethod
    def create_task(data: dict[str, Any]) -> dict:
        return data

    @staticmethod
    def add_finding(task_id: str, finding: dict[str, Any]) -> dict:
        return {"task_id": task_id, "finding": finding}


# ── RAG service ──────────────────────────────────────────────────────────────


class RAGService:
    """Wraps the vector store for knowledge retrieval."""

    def __init__(self, vs: Any) -> None:
        self._vs = vs

    def search_regulations(self, query: str, k: int = 5) -> list[dict]:
        docs = self._vs.similarity_search(query, k=k)
        return [
            {"content": d.page_content, "metadata": d.metadata, "score": getattr(d, "score", None)}
            for d in docs
        ]

    def query_sop(self, topic: str) -> list[dict]:
        return self.search_regulations(f"操作规程 {topic}")

    def match_case(self, scenario: str, k: int = 3) -> list[dict]:
        results = self._vs.similarity_search(
            f"事故案例 {scenario}", k=k,
            filter={"category": "case"},
        )
        if not results:
            results = self._vs.similarity_search(f"事故 {scenario}", k=k)
        return [
            {"content": d.page_content, "metadata": d.metadata, "score": getattr(d, "score", None)}
            for d in results
        ]
