"""Customer CRUD + payments, features, issues, feedback tests."""


def _lead_and_customer(client, auth_headers):
    """Helper: create a lead, convert it, return customer_id."""
    lead = client.post("/api/leads", json={
        "name": "Cust Lead", "email": "cust@test.com", "company": "Cust Inc",
    }, headers=auth_headers).json()
    result = client.post(f"/api/leads/{lead['id']}/convert", headers=auth_headers).json()
    return result["customer_id"]


def test_list_customers(client, auth_headers):
    cid = _lead_and_customer(client, auth_headers)
    resp = client.get("/api/customers", headers=auth_headers)
    assert resp.status_code == 200
    assert any(c["id"] == cid for c in resp.json())


def test_list_customers_unauthenticated(client):
    resp = client.get("/api/customers")
    assert resp.status_code == 401


def test_get_customer(client, auth_headers):
    cid = _lead_and_customer(client, auth_headers)
    resp = client.get(f"/api/customers/{cid}", headers=auth_headers)
    assert resp.status_code == 200
    assert resp.json()["name"] == "Cust Lead"


def test_get_customer_not_found(client, auth_headers):
    resp = client.get("/api/customers/9999", headers=auth_headers)
    assert resp.status_code == 404


def test_update_customer(client, auth_headers):
    cid = _lead_and_customer(client, auth_headers)
    resp = client.put(f"/api/customers/{cid}", json={"name": "Updated Co", "company_name": "Updated Inc"}, headers=auth_headers)
    assert resp.status_code == 200
    assert resp.json()["name"] == "Updated Co"


def test_add_payment(client, auth_headers):
    cid = _lead_and_customer(client, auth_headers)
    resp = client.post(f"/api/customers/{cid}/payments", json={
        "amount": 99.99, "payment_type": "subscription", "status": "completed",
    }, headers=auth_headers)
    assert resp.status_code == 201
    assert resp.json()["amount"] == 99.99


def test_get_payments(client, auth_headers):
    cid = _lead_and_customer(client, auth_headers)
    client.post(f"/api/customers/{cid}/payments", json={"amount": 50}, headers=auth_headers)
    resp = client.get(f"/api/customers/{cid}/payments", headers=auth_headers)
    assert resp.status_code == 200
    assert len(resp.json()) >= 1


def test_add_feature(client, auth_headers):
    cid = _lead_and_customer(client, auth_headers)
    resp = client.post(f"/api/customers/{cid}/features", json={
        "feature_name": "Premium Support", "status": "active", "price": 199,
    }, headers=auth_headers)
    assert resp.status_code == 201
    assert resp.json()["feature_name"] == "Premium Support"


def test_get_features(client, auth_headers):
    cid = _lead_and_customer(client, auth_headers)
    client.post(f"/api/customers/{cid}/features", json={"feature_name": "Analytics"}, headers=auth_headers)
    resp = client.get(f"/api/customers/{cid}/features", headers=auth_headers)
    assert resp.status_code == 200
    assert len(resp.json()) >= 1


def test_add_issue(client, auth_headers):
    cid = _lead_and_customer(client, auth_headers)
    resp = client.post(f"/api/customers/{cid}/issues", json={
        "title": "Login bug", "description": "Cannot log in", "priority": "high",
    }, headers=auth_headers)
    assert resp.status_code == 201
    assert resp.json()["title"] == "Login bug"


def test_get_issues(client, auth_headers):
    cid = _lead_and_customer(client, auth_headers)
    client.post(f"/api/customers/{cid}/issues", json={"title": "Bug"}, headers=auth_headers)
    resp = client.get(f"/api/customers/{cid}/issues", headers=auth_headers)
    assert resp.status_code == 200
    assert len(resp.json()) >= 1


def test_update_issue(client, auth_headers):
    cid = _lead_and_customer(client, auth_headers)
    issue = client.post(f"/api/customers/{cid}/issues", json={
        "title": "Issue to resolve", "priority": "medium",
    }, headers=auth_headers).json()
    resp = client.put(f"/api/customers/issues/{issue['id']}", json={"status": "resolved"}, headers=auth_headers)
    assert resp.status_code == 200
    assert resp.json()["status"] == "resolved"


def test_add_feedback(client, auth_headers):
    cid = _lead_and_customer(client, auth_headers)
    resp = client.post(f"/api/customers/{cid}/feedback", json={
        "rating": 5, "comments": "Great service",
    }, headers=auth_headers)
    assert resp.status_code == 201
    assert resp.json()["rating"] == 5


def test_get_feedback(client, auth_headers):
    cid = _lead_and_customer(client, auth_headers)
    client.post(f"/api/customers/{cid}/feedback", json={"rating": 4}, headers=auth_headers)
    resp = client.get(f"/api/customers/{cid}/feedback", headers=auth_headers)
    assert resp.status_code == 200
    assert len(resp.json()) >= 1
