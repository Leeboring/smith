"""SMITH tool layer — functions the LLM can invoke via tool-calling."""

from smith.tools.inspection_tools import analyze_image, create_finding, generate_checklist, track_rectification
from smith.tools.location_tools import geofence_check, get_area_safety_status, track_personnel
from smith.tools.monitoring_tools import ack_alert, check_threshold, create_alert, query_sensor_data
from smith.tools.permit_tools import (
    approve_permit,
    assess_risk,
    check_personnel_cert,
    close_permit,
    create_permit,
    recommend_controls,
)
from smith.tools.vision_tools import detect_hazards, detect_ppe, detect_unsafe_behavior, ocr_permit

__all__ = [
    # Permit
    "approve_permit",
    "assess_risk",
    "check_personnel_cert",
    "close_permit",
    "create_permit",
    "recommend_controls",
    # Inspection
    "analyze_image",
    "create_finding",
    "generate_checklist",
    "track_rectification",
    # Monitoring
    "ack_alert",
    "check_threshold",
    "create_alert",
    "query_sensor_data",
    # Location
    "geofence_check",
    "get_area_safety_status",
    "track_personnel",
    # Vision
    "detect_hazards",
    "detect_ppe",
    "detect_unsafe_behavior",
    "ocr_permit",
]
