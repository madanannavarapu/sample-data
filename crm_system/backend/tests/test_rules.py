"""Rule CRUD + evaluation tests."""


def _rule_data(overrides=None):
    data = {
        "name": "High Score Lead",
        "description": "Alert on high-value leads",
        "conditions": [{"field": "lead.score", "operator": "gte", "value": "80"}],
        "actions": [{"action_type": "notify", "target": "slack",
                     "payload": {"message": "High-value lead!"}}],
        "is_active": True,
    }
    if overrides:
        data.update(overrides)
    return data


def test_create_rule(client, auth_headers):
    resp = client.post("/api/rules", json=_rule_data(), headers=auth_headers)
    assert resp.status_code == 201
    data = resp.json()
    assert data["name"] == "High Score Lead"
    assert len(data["conditions"]) == 1
    assert len(data["actions"]) == 1


def test_create_rule_unauthenticated(client):
    resp = client.post("/api/rules", json=_rule_data())
    assert resp.status_code == 401


def test_list_rules(client, auth_headers):
    client.post("/api/rules", json=_rule_data(), headers=auth_headers)
    resp = client.get("/api/rules", headers=auth_headers)
    assert resp.status_code == 200
    assert len(resp.json()) >= 1


def test_get_rule(client, auth_headers):
    created = client.post("/api/rules", json=_rule_data(), headers=auth_headers).json()
    resp = client.get(f"/api/rules/{created['id']}", headers=auth_headers)
    assert resp.status_code == 200
    assert resp.json()["name"] == "High Score Lead"


def test_get_rule_not_found(client, auth_headers):
    resp = client.get("/api/rules/9999", headers=auth_headers)
    assert resp.status_code == 404


def test_update_rule(client, auth_headers):
    created = client.post("/api/rules", json=_rule_data(), headers=auth_headers).json()
    resp = client.put(f"/api/rules/{created['id']}", json={"name": "Updated Rule", "is_active": False}, headers=auth_headers)
    assert resp.status_code == 200
    assert resp.json()["name"] == "Updated Rule"
    assert resp.json()["is_active"] is False


def test_update_rule_conditions(client, auth_headers):
    created = client.post("/api/rules", json=_rule_data(), headers=auth_headers).json()
    resp = client.put(f"/api/rules/{created['id']}", json={
        "conditions": [{"field": "lead.score", "operator": "gt", "value": "90"}],
    }, headers=auth_headers)
    assert resp.status_code == 200
    assert resp.json()["conditions"][0]["value"] == "90"


def test_delete_rule(client, auth_headers):
    created = client.post("/api/rules", json=_rule_data(), headers=auth_headers).json()
    resp = client.delete(f"/api/rules/{created['id']}", headers=auth_headers)
    assert resp.status_code == 204
    resp = client.get(f"/api/rules/{created['id']}", headers=auth_headers)
    assert resp.status_code == 404


def test_evaluate_rule_matches(client, auth_headers):
    rule = client.post("/api/rules", json=_rule_data(), headers=auth_headers).json()
    resp = client.post(
        f"/api/rules/{rule['id']}/evaluate",
        params={"entity_type": "lead", "entity_id": 1},
        json={"score": 85, "name": "Big Deal", "status": "new"},
        headers=auth_headers,
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["matched"] is True


def test_evaluate_rule_no_match(client, auth_headers):
    rule = client.post("/api/rules", json=_rule_data(), headers=auth_headers).json()
    resp = client.post(
        f"/api/rules/{rule['id']}/evaluate",
        params={"entity_type": "lead", "entity_id": 1},
        json={"score": 30, "name": "Small Lead"},
        headers=auth_headers,
    )
    assert resp.status_code == 200
    assert resp.json()["matched"] is False


def test_evaluate_all_rules(client, auth_headers):
    client.post("/api/rules", json=_rule_data(), headers=auth_headers)
    resp = client.post(
        "/api/rules/evaluate",
        params={"entity_type": "lead", "entity_id": 1},
        json={"score": 95, "name": "Hot Lead"},
        headers=auth_headers,
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["entity_type"] == "lead"


def test_inactive_rule_not_evaluated(client, auth_headers):
    rule = client.post("/api/rules", json=_rule_data({"is_active": False}), headers=auth_headers).json()
    resp = client.post(
        f"/api/rules/{rule['id']}/evaluate",
        params={"entity_type": "lead", "entity_id": 1},
        json={"score": 95, "name": "Hot Lead"},
        headers=auth_headers,
    )
    # Inactive rule — no conditions checked, rule returns False
    assert resp.status_code == 200
    # If it's inactive, evaluate_rule returns False immediately
    assert resp.json()["matched"] is False
