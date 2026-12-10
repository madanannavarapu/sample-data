"""Request validation for the Jev-Lite MCP bridge.

Validates the bridge-level request envelope before delegating
to Jev-Lite governance. Does NOT reinterpret governance results.
"""

import uuid
import re
from typing import Optional

PROTOCOL_VERSION = "1.0"
SUPPORTED_VERSIONS = ["1.0"]
ALLOWED_OPERATIONS = {"classify", "run", "complete_round"}


class ValidationError(Exception):
    """Raised when a request fails bridge-level validation."""
    pass


def validate_request(request: dict) -> dict:
    """Validate the bridge-level request envelope.

    Args:
        request: The incoming request dict with protocol fields.

    Returns:
        The validated request dict with defaults filled in.

    Raises:
        ValidationError: If required fields are missing or invalid.
    """
    errors = []

    # protocol_version
    protocol_version = request.get("protocol_version")
    if protocol_version is None:
        errors.append(("protocol_version", "protocol_version is required"))
    elif protocol_version not in SUPPORTED_VERSIONS:
        errors.append(
            ("protocol_version", f"Protocol version {protocol_version} not supported")
        )

    # request_id
    request_id = request.get("request_id")
    if request_id is None:
        errors.append(("request_id", "request_id is required"))
    elif not _is_valid_uuid(request_id):
        errors.append(("request_id", f"request_id '{request_id}' is not a valid UUID"))

    # operation
    operation = request.get("operation")
    if operation is None:
        errors.append(("operation", "operation is required"))
    elif operation not in ALLOWED_OPERATIONS:
        errors.append(
            ("operation", f"operation '{operation}' is not one of {ALLOWED_OPERATIONS}")
        )

    if errors:
        # Return first error for simplicity
        field, message = errors[0]
        raise ValidationError(
            _make_error("INVALID_REQUEST", message, field, retryable=False)
        )

    # Fill defaults
    validated = dict(request)
    validated.setdefault("protocol_version", PROTOCOL_VERSION)
    validated.setdefault("coder_policy", "FREE-FIRST")

    # Operation-specific validation
    if operation == "complete_round":
        passed = request.get("passed")
        if not isinstance(passed, bool):
            raise ValidationError(
                _make_error(
                    "INVALID_REQUEST",
                    "passed must be a boolean for complete_round",
                    "passed",
                    retryable=False,
                )
            )
        round_number = request.get("round_number")
        if not isinstance(round_number, int) or round_number < 1:
            raise ValidationError(
                _make_error(
                    "INVALID_REQUEST",
                    "round_number must be a positive integer for complete_round",
                    "round_number",
                    retryable=False,
                )
            )

    if operation in ("classify", "run"):
        task_description = request.get("task_description")
        if not isinstance(task_description, str) or not task_description.strip():
            raise ValidationError(
                _make_error(
                    "INVALID_REQUEST",
                    "task_description must be a non-empty string",
                    "task_description",
                    retryable=False,
                )
            )

    return validated


def _is_valid_uuid(value: str) -> bool:
    """Check if a string is a valid UUID."""
    try:
        uuid.UUID(value)
        return True
    except (ValueError, AttributeError):
        return False


def _make_error(code: str, message: str, field: str, retryable: bool) -> dict:
    """Create an error envelope dict."""
    return {
        "code": code,
        "message": message,
        "field": field,
        "retryable": retryable,
        "caller_visible": True,
        "audit_loggable": True,
    }
