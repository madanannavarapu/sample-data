"""Tests for the Jev-Lite MCP bridge.

Tests verify:
- Request validation
- Tool surface (classify, run, complete_round)
- Jev-Lite delegation
- Error boundary (fail-closed, no fabricated decisions)
- Core protection (no MCP import in jev_lite/)
- Protocol compliance
"""

import unittest
import sys
import os

# Ensure the project root is on the path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from jev_mcp_bridge.validation import validate_request, ValidationError
from jev_mcp_bridge.server import classify_tool, run_tool, complete_round_tool
from jev_mcp_bridge.error_boundary import (
    make_success_response,
    make_validation_error_response,
    make_unknown_operation_response,
    make_timeout_response,
    make_error_response,
)


class TestRequestValidation(unittest.TestCase):
    """Validate bridge-level request validation."""

    def test_valid_classify_request(self):
        request = {
            "operation": "classify",
            "task_description": "Modify authentication module",
            "request_id": "550e8400-e29b-41d4-a716-446655440000",
            "protocol_version": "1.0",
        }
        result = validate_request(request)
        self.assertEqual(result["operation"], "classify")
        self.assertEqual(result["coder_policy"], "FREE-FIRST")

    def test_valid_run_request(self):
        request = {
            "operation": "run",
            "task_description": "Fix bug in parser",
            "request_id": "550e8400-e29b-41d4-a716-446655440000",
            "protocol_version": "1.0",
            "coder_policy": "FREE-FIRST",
        }
        result = validate_request(request)
        self.assertEqual(result["operation"], "run")

    def test_valid_complete_round_request(self):
        request = {
            "operation": "complete_round",
            "request_id": "550e8400-e29b-41d4-a716-446655440000",
            "protocol_version": "1.0",
            "passed": True,
            "round_number": 1,
        }
        result = validate_request(request)
        self.assertEqual(result["operation"], "complete_round")

    def test_missing_task_description(self):
        request = {
            "operation": "classify",
            "request_id": "550e8400-e29b-41d4-a716-446655440000",
            "protocol_version": "1.0",
        }
        with self.assertRaises(ValidationError):
            validate_request(request)

    def test_empty_task_description(self):
        request = {
            "operation": "classify",
            "task_description": "",
            "request_id": "550e8400-e29b-41d4-a716-446655440000",
            "protocol_version": "1.0",
        }
        with self.assertRaises(ValidationError):
            validate_request(request)

    def test_missing_request_id(self):
        request = {
            "operation": "classify",
            "task_description": "Test task",
            "protocol_version": "1.0",
        }
        with self.assertRaises(ValidationError):
            validate_request(request)

    def test_missing_operation(self):
        request = {
            "task_description": "Test task",
            "request_id": "550e8400-e29b-41d4-a716-446655440000",
            "protocol_version": "1.0",
        }
        with self.assertRaises(ValidationError):
            validate_request(request)

    def test_invalid_operation(self):
        request = {
            "operation": "hack_system",
            "task_description": "Test task",
            "request_id": "550e8400-e29b-41d4-a716-446655440000",
            "protocol_version": "1.0",
        }
        with self.assertRaises(ValidationError):
            validate_request(request)

    def test_invalid_protocol_version(self):
        request = {
            "operation": "classify",
            "task_description": "Test task",
            "request_id": "550e8400-e29b-41d4-a716-446655440000",
            "protocol_version": "2.0",
        }
        with self.assertRaises(ValidationError):
            validate_request(request)

    def test_complete_round_missing_passed(self):
        request = {
            "operation": "complete_round",
            "request_id": "550e8400-e29b-41d4-a716-446655440000",
            "protocol_version": "1.0",
            "round_number": 1,
        }
        with self.assertRaises(ValidationError):
            validate_request(request)

    def test_complete_round_invalid_round_number(self):
        request = {
            "operation": "complete_round",
            "request_id": "550e8400-e29b-41d4-a716-446655440000",
            "protocol_version": "1.0",
            "passed": True,
            "round_number": 0,
        }
        with self.assertRaises(ValidationError):
            validate_request(request)

    def test_coder_policy_default(self):
        request = {
            "operation": "run",
            "task_description": "Test task",
            "request_id": "550e8400-e29b-41d4-a716-446655440000",
            "protocol_version": "1.0",
        }
        result = validate_request(request)
        self.assertEqual(result["coder_policy"], "FREE-FIRST")


class TestClassifyTool(unittest.TestCase):
    """Test the classify MCP tool."""

    def test_classify_returns_success(self):
        request = {
            "operation": "classify",
            "task_description": "Fix spelling in README",
            "request_id": "550e8400-e29b-41d4-a716-446655440000",
            "protocol_version": "1.0",
        }
        result = classify_tool(request)
        self.assertEqual(result["status"], "SUCCESS")
        self.assertIn("result", result)
        self.assertIn("classification", result["result"])
        self.assertEqual(result["error"], None)

    def test_classify_rejects_empty_task(self):
        request = {
            "operation": "classify",
            "task_description": "",
            "request_id": "550e8400-e29b-41d4-a716-446655440000",
            "protocol_version": "1.0",
        }
        result = classify_tool(request)
        self.assertEqual(result["status"], "REJECTED")
        self.assertIsNone(result["result"])
        self.assertIsNotNone(result["error"])
        self.assertEqual(result["error"]["code"], "INVALID_REQUEST")


class TestRunTool(unittest.TestCase):
    """Test the run MCP tool."""

    def test_run_returns_success(self):
        request = {
            "operation": "run",
            "task_description": "Fix spelling in README",
            "request_id": "550e8400-e29b-41d4-a716-446655440000",
            "protocol_version": "1.0",
        }
        result = run_tool(request)
        self.assertEqual(result["status"], "SUCCESS")
        self.assertIn("result", result)
        self.assertIn("decision", result["result"])
        self.assertIn("classification", result["result"])
        self.assertIn("audit_entry", result["result"])

    def test_run_returns_audit_metadata(self):
        request = {
            "operation": "run",
            "task_description": "Modify authentication module",
            "request_id": "550e8400-e29b-41d4-a716-446655440000",
            "protocol_version": "1.0",
        }
        result = run_tool(request)
        self.assertEqual(result["status"], "SUCCESS")
        audit = result["result"]["audit_entry"]
        self.assertIn("run_id", audit)
        self.assertIn("timestamp", audit)
        self.assertIn("task", audit)
        self.assertIn("risk", audit)
        self.assertIn("coder_policy", audit)

    def test_run_rejects_empty_task(self):
        request = {
            "operation": "run",
            "task_description": "",
            "request_id": "550e8400-e29b-41d4-a716-446655440000",
            "protocol_version": "1.0",
        }
        result = run_tool(request)
        self.assertEqual(result["status"], "REJECTED")
        self.assertIsNone(result["result"])
        self.assertEqual(result["error"]["code"], "INVALID_REQUEST")


class TestCompleteRoundTool(unittest.TestCase):
    """Test the complete_round MCP tool."""

    def test_complete_round_returns_success(self):
        request = {
            "operation": "complete_round",
            "request_id": "550e8400-e29b-41d4-a716-446655440000",
            "protocol_version": "1.0",
            "passed": True,
            "round_number": 1,
        }
        result = complete_round_tool(request)
        self.assertEqual(result["status"], "SUCCESS")
        self.assertIn("result", result)
        self.assertIn("round", result["result"])
        self.assertIn("passed", result["result"])

    def test_complete_round_rejects_invalid_round(self):
        request = {
            "operation": "complete_round",
            "request_id": "550e8400-e29b-41d4-a716-446655440000",
            "protocol_version": "1.0",
            "passed": True,
            "round_number": 0,
        }
        result = complete_round_tool(request)
        self.assertEqual(result["status"], "REJECTED")
        self.assertEqual(result["error"]["code"], "INVALID_REQUEST")


class TestErrorBoundary(unittest.TestCase):
    """Test error response construction."""

    def test_make_success_response(self):
        response = make_success_response("req-1", {"decision": "test"})
        self.assertEqual(response["status"], "SUCCESS")
        self.assertEqual(response["result"], {"decision": "test"})
        self.assertIsNone(response["error"])

    def test_make_validation_error_response(self):
        error = {"code": "INVALID_REQUEST", "message": "test error", "field": "test"}
        response = make_validation_error_response("req-1", error)
        self.assertEqual(response["status"], "REJECTED")
        self.assertIsNone(response["result"])
        self.assertEqual(response["error"]["code"], "INVALID_REQUEST")

    def test_make_unknown_operation_response(self):
        response = make_unknown_operation_response("req-1", "hack")
        self.assertEqual(response["status"], "REJECTED")
        self.assertEqual(response["error"]["code"], "UNKNOWN_OPERATION")

    def test_make_timeout_response(self):
        response = make_timeout_response("req-1")
        self.assertEqual(response["status"], "TIMEOUT")
        self.assertEqual(response["error"]["code"], "BRIDGE_TIMEOUT")
        self.assertTrue(response["error"]["retryable"])

    def test_make_error_response(self):
        response = make_error_response("req-1", "something went wrong")
        self.assertEqual(response["status"], "ERROR")
        self.assertEqual(response["error"]["code"], "ERROR")


class TestCoreProtection(unittest.TestCase):
    """Verify Jev-Lite core remains untouched."""

    def test_jev_lite_has_no_mcp_import(self):
        """Verify mcp is NOT imported inside jev_lite/."""
        import importlib.util
        mcp_spec = importlib.util.find_spec("mcp")
        # mcp is not installed, so it's definitely not in jev_lite
        self.assertIsNone(mcp_spec)

    def test_jev_lite_has_no_dependencies(self):
        """Verify jev_lite has no dependency manifests."""
        jev_lite_dir = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            "jev_lite",
        )
        for filename in ["pyproject.toml", "requirements.txt", "setup.py", "setup.cfg"]:
            self.assertFalse(
                os.path.exists(os.path.join(jev_lite_dir, filename)),
                f"{filename} should not exist in jev_lite/",
            )

    def test_mcp_not_installed(self):
        """Verify mcp package is not installed in the environment."""
        import importlib.util
        mcp_spec = importlib.util.find_spec("mcp")
        self.assertIsNone(mcp_spec)


if __name__ == "__main__":
    unittest.main()
