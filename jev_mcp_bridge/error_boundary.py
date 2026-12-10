"""Error boundary for the Jev-Lite MCP bridge.

Translates failures into the approved error envelope format.
Preserves the distinction between transport errors, validation
errors, and governance results.
"""

from jev_mcp_bridge.validation import ValidationError


def make_rejected_response(request_id: str, error: dict) -> dict:
    """Create a REJECTED response envelope."""
    return {
        "protocol_version": "1.0",
        "request_id": request_id,
        "status": "REJECTED",
        "result": None,
        "error": {**error},
    }


def make_unknown_operation_response(request_id: str, operation: str) -> dict:
    """Create an UNKNOWN_OPERATION response envelope."""
    error = {
        "code": "UNKNOWN_OPERATION",
        "message": f"operation '{operation}' is not supported",
        "retryable": False,
        "caller_visible": True,
        "audit_loggable": True,
    }
    return {
        "protocol_version": "1.0",
        "request_id": request_id,
        "status": "REJECTED",
        "result": None,
        "error": error,
    }


def make_timeout_response(request_id: str) -> dict:
    """Create a TIMEOUT response envelope."""
    error = {
        "code": "BRIDGE_TIMEOUT",
        "message": "Jev-Lite invocation exceeded timeout",
        "retryable": True,
        "caller_visible": True,
        "audit_loggable": True,
    }
    return {
        "protocol_version": "1.0",
        "request_id": request_id,
        "status": "TIMEOUT",
        "result": None,
        "error": error,
    }


def make_protocol_mismatch_response(
    request_id: str, supported_versions: list[str]
) -> dict:
    """Create a PROTOCOL_MISMATCH response envelope."""
    error = {
        "code": "PROTOCOL_MISMATCH",
        "message": f"Protocol version not supported",
        "supported_versions": supported_versions,
        "retryable": False,
        "caller_visible": True,
        "audit_loggable": True,
    }
    return {
        "protocol_version": "1.0",
        "request_id": request_id,
        "status": "PROTOCOL_MISMATCH",
        "result": None,
        "error": error,
    }


def make_success_response(
    request_id: str,
    result: dict,
) -> dict:
    """Create a SUCCESS response envelope."""
    return {
        "protocol_version": "1.0",
        "request_id": request_id,
        "status": "SUCCESS",
        "result": result,
        "error": None,
    }


def make_error_response(request_id: str, error_message: str) -> dict:
    """Create an ERROR response envelope for unexpected exceptions."""
    error = {
        "code": "ERROR",
        "message": error_message,
        "retryable": False,
        "caller_visible": True,
        "audit_loggable": True,
    }
    return {
        "protocol_version": "1.0",
        "request_id": request_id,
        "status": "ERROR",
        "result": None,
        "error": error,
    }


def make_validation_error_response(request_id: str, error: dict) -> dict:
    """Create a response for a ValidationError."""
    return make_rejected_response(request_id, error)
