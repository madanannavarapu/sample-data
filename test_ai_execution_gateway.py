"""Tests for the Unified AI Execution Gateway (Phase 1).

Covers: gateway construction, correlation IDs, health semantics,
execute, governed_execute, error boundary, and domain neutrality.

Uses a fake GatewayClient so unit tests do not spawn MCP subprocesses.
Real MCP transport is verified separately by the integration smoke run.

Run: py -m pytest test_ai_execution_gateway.py -q
"""

import asyncio

import pytest

from ai_execution_gateway.client import GatewayClient
from ai_execution_gateway.errors import (
    DownstreamTimeoutError,
    DownstreamUnavailableError,
    GatewayError,
    InvalidRequestError,
    ProtocolMismatchError,
    UnknownOperationError,
)
from ai_execution_gateway.models import (
    CorrelationID,
    ExecuteRequest,
    GovernedExecuteRequest,
)
from ai_execution_gateway.router import GatewayRouter

# ---------------------------------------------------------------------------
# Fake client
# ---------------------------------------------------------------------------


class FakeGatewayClient:
    """In-memory stand-in for GatewayClient with controllable behavior."""

    def __init__(self, laya_healthy=True, jev_healthy=True, laya_status=None,
                 jev_classify=None, jev_run=None):
        self.laya_healthy_flag = laya_healthy
        self.jev_healthy_flag = jev_healthy
        self.laya_status_result = laya_status or {"engine": "ready"}
        self.jev_classify_result = jev_classify or {
            "protocol_version": "1.0",
            "request_id": None,
            "status": "SUCCESS",
            "result": {"classification": {"risk": "low", "reasons": [], "matched_rules": []}},
            "error": None,
        }
        self.jev_run_result = jev_run or {
            "protocol_version": "1.0",
            "request_id": None,
            "status": "SUCCESS",
            "result": {"classification": {"risk": "low", "reasons": [], "matched_rules": []}},
            "error": None,
        }
        self.calls = {"laya_status": 0, "jev_classify": 0, "jev_run": 0}
        self.seen_correlation_ids = []
        self.timeout_laya = False
        self.timeout_jev = False
        self.raise_laya = None
        self.raise_jev = None

    async def health_check(self) -> dict:
        laya = "healthy" if self.laya_healthy_flag else "unavailable"
        jev = "healthy" if self.jev_healthy_flag else "unavailable"
        if laya == "healthy" and jev == "healthy":
            overall = "healthy"
        elif laya == "unavailable" and jev == "unavailable":
            overall = "unhealthy"
        else:
            overall = "degraded"
        return {"laya": laya, "jev": jev, "overall": overall}

    async def laya_status(self) -> dict:
        self.calls["laya_status"] += 1
        if self.timeout_laya:
            raise TimeoutError("laya timeout")
        if self.raise_laya:
            raise self.raise_laya
        return self.laya_status_result

    async def jev_classify(self, task_description: str, correlation_id: str) -> dict:
        self.calls["jev_classify"] += 1
        self.seen_correlation_ids.append(correlation_id)
        if self.timeout_jev:
            raise TimeoutError("jev timeout")
        if self.raise_jev:
            raise self.raise_jev
        result = dict(self.jev_classify_result)
        result["request_id"] = correlation_id
        return result

    async def jev_run(self, task_description: str, correlation_id: str, coder_policy: str = "FREE-FIRST") -> dict:
        self.calls["jev_run"] += 1
        self.seen_correlation_ids.append(correlation_id)
        if self.timeout_jev:
            raise TimeoutError("jev timeout")
        if self.raise_jev:
            raise self.raise_jev
        result = dict(self.jev_run_result)
        result["request_id"] = correlation_id
        return result

    async def close(self):
        pass


def run(coro):
    return asyncio.run(coro)


# ---------------------------------------------------------------------------
# Gateway construction
# ---------------------------------------------------------------------------


def test_gateway_initializes_with_default_client():
    router = GatewayRouter()
    assert isinstance(router._client, GatewayClient)
    assert router._client.laya_params is not None
    assert router._client.jev_params is not None
    run(router.close())


def test_gateway_accepts_injected_client():
    fake = FakeGatewayClient()
    router = GatewayRouter(client=fake)
    assert router._client is fake


# ---------------------------------------------------------------------------
# Correlation IDs
# ---------------------------------------------------------------------------


def test_correlation_id_generated_when_not_supplied():
    cid = CorrelationID.generate()
    assert len(cid) == 32
    assert isinstance(cid, str)


def test_supplied_correlation_id_preserved():
    fake = FakeGatewayClient()
    router = GatewayRouter(client=fake)
    resp = run(router.execute(ExecuteRequest(
        task_description="sample task",
        correlation_id="abc123",
    )))
    assert resp.correlation_id == "abc123"


def test_correlation_id_propagated_to_downstream():
    fake = FakeGatewayClient()
    router = GatewayRouter(client=fake)
    resp = run(router.governed_execute(GovernedExecuteRequest(
        task_description="sample task",
        correlation_id="corr-xyz",
    )))
    assert resp.correlation_id == "corr-xyz"
    # same ID seen by both Jev calls
    assert all(cid == "corr-xyz" for cid in fake.seen_correlation_ids)
    assert len(fake.seen_correlation_ids) == 2


def test_correlation_id_generated_for_governed_execute():
    fake = FakeGatewayClient()
    router = GatewayRouter(client=fake)
    resp = run(router.governed_execute(GovernedExecuteRequest(task_description="sample task")))
    assert len(resp.correlation_id) == 32
    assert all(cid == resp.correlation_id for cid in fake.seen_correlation_ids)


# ---------------------------------------------------------------------------
# Health
# ---------------------------------------------------------------------------


def test_health_both_healthy():
    router = GatewayRouter(client=FakeGatewayClient(laya_healthy=True, jev_healthy=True))
    resp = run(router.health())
    assert resp.status == "healthy"
    assert resp.dependencies["laya"].status == "healthy"
    assert resp.dependencies["jev"].status == "healthy"


def test_health_laya_unavailable():
    router = GatewayRouter(client=FakeGatewayClient(laya_healthy=False, jev_healthy=True))
    resp = run(router.health())
    assert resp.status == "degraded"
    assert resp.dependencies["laya"].status == "unavailable"
    assert resp.dependencies["jev"].status == "healthy"


def test_health_jev_unavailable():
    router = GatewayRouter(client=FakeGatewayClient(laya_healthy=True, jev_healthy=False))
    resp = run(router.health())
    assert resp.status == "degraded"
    assert resp.dependencies["laya"].status == "healthy"
    assert resp.dependencies["jev"].status == "unavailable"


def test_health_both_unavailable():
    router = GatewayRouter(client=FakeGatewayClient(laya_healthy=False, jev_healthy=False))
    resp = run(router.health())
    assert resp.status == "unhealthy"
    assert resp.dependencies["laya"].status == "unavailable"
    assert resp.dependencies["jev"].status == "unavailable"


def test_health_does_not_fabricate_healthy():
    router = GatewayRouter(client=FakeGatewayClient(laya_healthy=False, jev_healthy=True))
    resp = run(router.health())
    assert resp.status != "healthy"


# ---------------------------------------------------------------------------
# Execute
# ---------------------------------------------------------------------------


def test_execute_reaches_laya():
    fake = FakeGatewayClient()
    router = GatewayRouter(client=fake)
    resp = run(router.execute(ExecuteRequest(task_description="sample task")))
    assert fake.calls["laya_status"] == 1
    assert resp.operation == "execute"
    assert resp.status == "success"
    assert resp.laya_result == {"engine": "ready"}


def test_execute_returns_laya_response_unaltered():
    fake = FakeGatewayClient(laya_status={"engine": "ready", "models": ["auto"]})
    router = GatewayRouter(client=fake)
    resp = run(router.execute(ExecuteRequest(task_description="sample task")))
    assert resp.laya_result == {"engine": "ready", "models": ["auto"]}


def test_execute_laya_failure_propagated():
    fake = FakeGatewayClient()
    fake.raise_laya = RuntimeError("laya exploded")
    router = GatewayRouter(client=fake)
    with pytest.raises(DownstreamUnavailableError) as excinfo:
        run(router.execute(ExecuteRequest(task_description="sample task")))
    assert excinfo.value.code == "DOWNSTREAM_UNAVAILABLE"
    assert excinfo.value.service == "laya"


def test_execute_timeout_handled():
    fake = FakeGatewayClient()
    fake.timeout_laya = True
    router = GatewayRouter(client=fake)
    with pytest.raises(DownstreamTimeoutError) as excinfo:
        run(router.execute(ExecuteRequest(task_description="sample task")))
    assert excinfo.value.code == "DOWNSTREAM_TIMEOUT"


# ---------------------------------------------------------------------------
# Governed execute
# ---------------------------------------------------------------------------


def test_governed_execute_invokes_laya_and_jev():
    fake = FakeGatewayClient()
    router = GatewayRouter(client=fake)
    resp = run(router.governed_execute(GovernedExecuteRequest(task_description="sample task")))
    assert fake.calls["jev_classify"] == 1
    assert fake.calls["jev_run"] == 1
    assert fake.calls["laya_status"] == 1
    assert resp.status == "success"
    assert resp.laya_result is not None
    assert resp.jev_result is not None
    assert resp.error is None


def test_governed_execute_aggregates_both_outputs():
    fake = FakeGatewayClient(
        laya_status={"engine": "ready"},
        jev_classify={"protocol_version": "1.0", "request_id": "x", "status": "SUCCESS",
                      "result": {"classification": {"risk": "low", "reasons": [], "matched_rules": []}},
                      "error": None},
        jev_run={"protocol_version": "1.0", "request_id": "x", "status": "SUCCESS",
                 "result": {"classification": {"risk": "medium", "reasons": ["r"], "matched_rules": ["m"]}},
                 "error": None},
    )
    router = GatewayRouter(client=fake)
    resp = run(router.governed_execute(GovernedExecuteRequest(task_description="sample task")))
    assert resp.jev_result["result"]["classification"]["risk"] == "medium"


def test_governed_execute_no_false_enforcement_claim():
    """Jev provides classification/audit. Response must not claim blocking/enforcement."""
    router = GatewayRouter(client=FakeGatewayClient())
    resp = run(router.governed_execute(GovernedExecuteRequest(task_description="sample task")))
    resp_json = str(resp.__dict__).lower()
    for word in ("enforced", "blocked", "rejected", "denied"):
        assert word not in resp_json, f"response must not claim {word}"


def test_governed_execute_jev_failure_is_degraded_not_crash():
    fake = FakeGatewayClient()
    fake.raise_jev = RuntimeError("jev down")
    router = GatewayRouter(client=fake)
    resp = run(router.governed_execute(GovernedExecuteRequest(task_description="sample task")))
    assert resp.status == "degraded"
    assert resp.error is not None
    assert resp.laya_result is not None  # laya still executed


# ---------------------------------------------------------------------------
# Errors
# ---------------------------------------------------------------------------


def test_invalid_request_empty_task():
    router = GatewayRouter(client=FakeGatewayClient())
    with pytest.raises(InvalidRequestError) as excinfo:
        run(router.execute(ExecuteRequest(task_description="  ")))
    assert excinfo.value.code == "INVALID_REQUEST"


def test_invalid_request_missing_task():
    router = GatewayRouter(client=FakeGatewayClient())
    with pytest.raises(InvalidRequestError):
        run(router.governed_execute(GovernedExecuteRequest(task_description=None)))


def test_error_codes_distinct():
    assert InvalidRequestError("x").code == "INVALID_REQUEST"
    assert DownstreamUnavailableError("laya", "x").code == "DOWNSTREAM_UNAVAILABLE"
    assert DownstreamTimeoutError("laya").code == "DOWNSTREAM_TIMEOUT"
    assert UnknownOperationError("foo").code == "UNKNOWN_OPERATION"
    assert ProtocolMismatchError("x").code == "PROTOCOL_MISMATCH"


def test_all_gateway_errors_share_base():
    for exc in (
        InvalidRequestError("x"),
        DownstreamUnavailableError("laya", "x"),
        DownstreamTimeoutError("laya"),
        UnknownOperationError("foo"),
        ProtocolMismatchError("x"),
    ):
        assert isinstance(exc, GatewayError)


def test_unknown_operation_constructible():
    err = UnknownOperationError("bogus_op")
    assert "bogus_op" in err.message


def test_protocol_mismatch_constructible():
    err = ProtocolMismatchError("protocol version 2.0 not supported")
    assert "protocol" in err.message.lower()


# ---------------------------------------------------------------------------
# Domain neutrality
# ---------------------------------------------------------------------------


def test_gateway_source_has_no_domain_specific_logic():
    """Structural assertion: no astrology or GRC terms in gateway source."""
    import os

    pkg_dir = os.path.join(os.path.dirname(__file__), "ai_execution_gateway")
    forbidden = [
        "planet", "dosha", "nakshatra", "graha", "rahu", "ketu", "tithi",
        "compliance_control", "regulation", "jupiter", "mars", "venus", "saturn",
        "moon", "sun", "lagna", "kundli", "birth_chart",
    ]
    for fname in os.listdir(pkg_dir):
        if not fname.endswith(".py"):
            continue
        with open(os.path.join(pkg_dir, fname), encoding="utf-8") as f:
            content = f.read().lower()
        for term in forbidden:
            assert term not in content, f"{fname} contains domain term: {term}"


def test_response_envelope_has_no_domain_fields():
    router = GatewayRouter(client=FakeGatewayClient())
    resp = run(router.governed_execute(GovernedExecuteRequest(task_description="sample task")))
    fields = set(resp.__dict__.keys())
    assert {"correlation_id", "operation", "status", "laya_result", "jev_result", "trace", "error"} >= fields
    assert not (fields & {"planet", "dosha", "nakshatra", "compliance_control"})