"""SQLAlchemy ORM models for the SMITH safety agent.

All models use UUIDs as primary keys, include created_at/updated_at timestamps,
and map to the domain entities used by the agent tools.
"""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


def _uuid() -> str:
    return uuid.uuid4().hex[:12]


def _now() -> datetime:
    return datetime.now()


# ── Permit ───────────────────────────────────────────────────────────────────


class Permit(Base):
    __tablename__ = "permits"

    id: Mapped[str] = mapped_column(String(12), primary_key=True, default=_uuid)
    permit_type: Mapped[str] = mapped_column(String(32), index=True)  # hot_work, confined_space, ...
    status: Mapped[str] = mapped_column(String(20), default="draft", index=True)
    work_description: Mapped[str] = mapped_column(Text)
    location: Mapped[str] = mapped_column(String(128))
    applicant_id: Mapped[str] = mapped_column(String(32))
    applicant_name: Mapped[str] = mapped_column(String(64), default="")
    planned_start: Mapped[datetime] = mapped_column(DateTime)
    planned_end: Mapped[datetime] = mapped_column(DateTime)
    risk_level: Mapped[str] = mapped_column(String(16), default="medium")
    approver_id: Mapped[str | None] = mapped_column(String(32))
    approved_at: Mapped[datetime | None] = mapped_column(DateTime)
    closed_at: Mapped[datetime | None] = mapped_column(DateTime)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=_now, onupdate=_now)

    jsa_items: Mapped[list["JSAItem"]] = relationship(back_populates="permit", cascade="all, delete-orphan")
    controls: Mapped[list["ControlMeasure"]] = relationship(back_populates="permit", cascade="all, delete-orphan")


class JSAItem(Base):
    __tablename__ = "jsa_items"

    id: Mapped[str] = mapped_column(String(12), primary_key=True, default=_uuid)
    permit_id: Mapped[str] = mapped_column(String(12), ForeignKey("permits.id"))
    step_number: Mapped[int] = mapped_column(Integer)
    step_description: Mapped[str] = mapped_column(Text)
    hazard: Mapped[str] = mapped_column(Text)
    risk_level: Mapped[str] = mapped_column(String(16))
    control: Mapped[str] = mapped_column(Text)

    permit: Mapped["Permit"] = relationship(back_populates="jsa_items")


class ControlMeasure(Base):
    __tablename__ = "control_measures"

    id: Mapped[str] = mapped_column(String(12), primary_key=True, default=_uuid)
    permit_id: Mapped[str] = mapped_column(String(12), ForeignKey("permits.id"))
    category: Mapped[str] = mapped_column(String(32))  # engineering/administrative/ppe
    description: Mapped[str] = mapped_column(Text)
    verified: Mapped[bool] = mapped_column(Boolean, default=False)
    verified_by: Mapped[str | None] = mapped_column(String(32))
    verified_at: Mapped[datetime | None] = mapped_column(DateTime)

    permit: Mapped["Permit"] = relationship(back_populates="controls")


# ── Inspection ───────────────────────────────────────────────────────────────


class InspectionTask(Base):
    __tablename__ = "inspection_tasks"

    id: Mapped[str] = mapped_column(String(12), primary_key=True, default=_uuid)
    area: Mapped[str] = mapped_column(String(128), index=True)
    inspection_type: Mapped[str] = mapped_column(String(32))
    inspector_id: Mapped[str] = mapped_column(String(32))
    inspector_name: Mapped[str] = mapped_column(String(64), default="")
    status: Mapped[str] = mapped_column(String(20), default="pending")  # pending/in_progress/completed
    started_at: Mapped[datetime | None] = mapped_column(DateTime)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_now)

    findings: Mapped[list["Finding"]] = relationship(back_populates="task", cascade="all, delete-orphan")


class Finding(Base):
    __tablename__ = "findings"

    id: Mapped[str] = mapped_column(String(12), primary_key=True, default=_uuid)
    task_id: Mapped[str] = mapped_column(String(12), ForeignKey("inspection_tasks.id"))
    title: Mapped[str] = mapped_column(String(256))
    description: Mapped[str] = mapped_column(Text)
    severity: Mapped[str] = mapped_column(String(20), index=True)  # observation/minor/major/critical
    location: Mapped[str] = mapped_column(String(128))
    status: Mapped[str] = mapped_column(String(20), default="open")  # open/in_progress/closed
    responsible_id: Mapped[str] = mapped_column(String(32))
    responsible_name: Mapped[str] = mapped_column(String(64), default="")
    deadline: Mapped[datetime] = mapped_column(DateTime)
    closed_at: Mapped[datetime | None] = mapped_column(DateTime)
    image_refs: Mapped[str | None] = mapped_column(Text)  # JSON array of image IDs
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_now)

    task: Mapped["InspectionTask"] = relationship(back_populates="findings")


# ── Monitoring ───────────────────────────────────────────────────────────────


class Sensor(Base):
    __tablename__ = "sensors"

    id: Mapped[str] = mapped_column(String(12), primary_key=True)
    sensor_id: Mapped[str] = mapped_column(String(32), unique=True, index=True)
    sensor_type: Mapped[str] = mapped_column(String(32))
    location: Mapped[str] = mapped_column(String(128))
    unit: Mapped[str] = mapped_column(String(16))
    threshold_hi: Mapped[float] = mapped_column(Float)
    threshold_hihi: Mapped[float] = mapped_column(Float)
    last_value: Mapped[float | None] = mapped_column(Float)
    last_updated: Mapped[datetime | None] = mapped_column(DateTime)
    status: Mapped[str] = mapped_column(String(16), default="normal")


class AlertRecord(Base):
    __tablename__ = "alerts"

    id: Mapped[str] = mapped_column(String(12), primary_key=True, default=_uuid)
    source: Mapped[str] = mapped_column(String(64), index=True)
    level: Mapped[str] = mapped_column(String(16), index=True)  # info/warning/critical
    message: Mapped[str] = mapped_column(Text)
    location: Mapped[str] = mapped_column(String(128), default="")
    suggested_action: Mapped[str] = mapped_column(Text, default="")
    acknowledged: Mapped[bool] = mapped_column(Boolean, default=False)
    acknowledged_by: Mapped[str | None] = mapped_column(String(32))
    acknowledged_at: Mapped[datetime | None] = mapped_column(DateTime)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_now)


class PersonnelLocation(Base):
    __tablename__ = "personnel_locations"

    id: Mapped[str] = mapped_column(String(12), primary_key=True, default=_uuid)
    worker_id: Mapped[str] = mapped_column(String(32), index=True)
    name: Mapped[str] = mapped_column(String(64))
    role: Mapped[str] = mapped_column(String(32))
    area: Mapped[str] = mapped_column(String(128))
    lat: Mapped[float] = mapped_column(Float)
    lng: Mapped[float] = mapped_column(Float)
    status: Mapped[str] = mapped_column(String(32), default="in_zone")
    last_seen: Mapped[datetime] = mapped_column(DateTime, default=_now)


class GeofenceZone(Base):
    __tablename__ = "geofence_zones"

    id: Mapped[str] = mapped_column(String(12), primary_key=True, default=_uuid)
    zone_id: Mapped[str] = mapped_column(String(32), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(128))
    level: Mapped[str] = mapped_column(String(16))  # info/warning/critical
    authorized_count: Mapped[int] = mapped_column(Integer, default=5)
    boundary: Mapped[str] = mapped_column(Text, default="[]")  # GeoJSON polygon
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_now)
