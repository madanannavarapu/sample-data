"""Bridge-level request validation and response construction for the Jev-Lite MCP bridge.

This module implements the three approved MCP tools: classify, run, complete_round.
Each tool is a thin adapter that validates, translates, delegates to Jev-Lite,
and preserves the result. No governance logic is modified.
"""

import uuid

from jev_lite import JevLiteController, __version__ as jev_lite_version
from jev_lite.classifier import classify_task
from jev_mcp_bridge.validation import (
    validate_request,
    ValidationError,
    PROTOCOL_VERSION,
    SUPPORTED_VERSIONS,
    ALLOWED_OPERATIONS,
)
from jev_mcp_bridge.error_boundary import (
    make_success_response,
    make_validation_error_response,
    make_unknown_operation_response,
    make_timeout_response,
    make_error_response,
    make_protocol_mismatch_response,
)

BRIDGE_TIMEOUT_SECONDS = 30


def classify_tool(request: dict) -> dict:
    """Handle the 'classify' MCP tool operation.

    Validates the request, delegates to Jev-Lite classify_task(),
    and returns the governance result through the success envelope.
    """
    request_id = request.get("request_id", str(uuid.uuid4()))

    try:
        validated = validate_request(request)
    except ValidationError as e:
        return make_validation_error_response(request_id, e.args[0] if e.args else {})

    # Check protocol version
    if validated.get("protocol_version") not in SUPPORTED_VERSIONS:
        return make_protocol_mismatch_response(request_id, SUPPORTED_VERSIONS)

    task_description = validated["task_description"]

    try:
        classification = classify_task(task_description)
        result = {
            "classification": {
                "risk": classification.risk.value,
                "reasons": classification.reasons,
                "matched_rules": classification.matched_rules,
            },
            "jev_lite_version": jev_lite_version,
        }
        return make_success_response(request_id, result)
    except Exception as exc:
        return make_error_response(request_id, str(exc))


def run_tool(request: dict) -> dict:
    """Handle the 'run' MCP tool operation.

    Validates the request, delegates to JevLiteController.run(),
    and returns the full governance result (decision + classification + audit).
    """
    request_id = request.get("request_id", str(uuid.uuid4()))

    try:
        validated = validate_request(request)
    except ValidationError as e:
        return make_validation_error_response(request_id, e.args[0] if e.args else {})

    # Check protocol version
    if validated.get("protocol_version") not in SUPPORTED_VERSIONS:
        return make_protocol_mismatch_response(request_id, SUPPORTED_VERSIONS)

    task_description = validated["task_description"]
    coder_policy = validated.get("coder_policy", "FREE-FIRST")

    try:
        controller = JevLiteController()
        result = controller.run(task_description=task_description, coder_policy=coder_policy)
        result["jev_lite_version"] = jev_lite_version
        return make_success_response(request_id, result)
    except TimeoutError:
        return make_timeout_response(request_id)
    except Exception as exc:
        return make_error_response(request_id, str(exc))


def complete_round_tool(request: dict) -> dict:
    """Handle the 'complete_round' MCP tool operation.

    Validates the request, delegates to JevLiteController.complete_round(),
    and returns the round result (retry status + escalation).
    """
    request_id = request.get("request_id", str(uuid.uuid4()))

    try:
        validated = validate_request(request)
    except ValidationError as e:
        return make_validation_error_response(request_id, e.args[0] if e.args else {})

    # Check protocol version
    if validated.get("protocol_version") not in SUPPORTED_VERSIONS:
        return make_protocol_mismatch_response(request_id, SUPPORTED_VERSIONS)

    passed = validated["passed"]
    note = validated.get("note", "")
    round_number = validated.get("round_number", 1)

    try:
        controller = JevLiteController()
        result = controller.complete_round(passed=passed, note=note)
        result["jev_lite_version"] = jev_lite_version
        return make_success_response(request_id, result)
    except TimeoutError:
        return make_timeout_response(request_id)
    except Exception as exc:
        return make_error_response(request_id, str(exc))