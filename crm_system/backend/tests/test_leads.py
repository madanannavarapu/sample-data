"""Lead CRUD + convert + activities + comments tests."""


def _lead_data(overrides=None):
    data = {"name": "Test Lead", "email": "lead@test.com", "phone": "1234567890",
            "company": "Test Corp", "source": "website", "notes": "Interested"}
    if overrides:
        data.update(overrides)
    return data


def test_create_lead(client, auth_headers):
    resp = client.post("/api/leads", json=_lead_data(), headers=auth_headers)
    assert resp.status_code == 201
    assert resp.json()["name"] == "Test Lead"
    assert resp.json()["id"] is not None


def test_list_leads(client, auth_headers):
    client.post("/api/leads", json=_lead_data(), headers=auth_headers)
    resp = client.get("/api/leads", headers=auth_headers)
    assert resp.status_code == 200
    assert len(resp.json()) >= 1


def test_list_leads_unauthenticated(client):
    resp = client.get("/api/leads")
    assert resp.status_code == 401


def test_get_lead(client, auth_headers):
    created = client.post("/api/leads", json=_lead_data(), headers=auth_headers).json()
    resp = client.get(f"/api/leads/{created['id']}", headers=auth_headers)
    assert resp.status_code == 200
    assert resp.json()["name"] == "Test Lead"


def test_get_lead_not_found(client, auth_headers):
    resp = client.get("/api/leads/9999", headers=auth_headers)
    assert resp.status_code == 404


def test_update_lead(client, auth_headers):
    created = client.post("/api/leads", json=_lead_data(), headers=auth_headers).json()
    resp = client.put(f"/api/leads/{created['id']}", json={"name": "Updated Name", "score": 50}, headers=auth_headers)
    assert resp.status_code == 200
    assert resp.json()["name"] == "Updated Name"
    assert resp.json()["score"] == 50


def test_delete_lead(client, auth_headers):
    created = client.post("/api/leads", json=_lead_data(), headers=auth_headers).json()
    resp = client.delete(f"/api/leads/{created['id']}", headers=auth_headers)
    assert resp.status_code == 204
    # Verify gone
    resp = client.get(f"/api/leads/{created['id']}", headers=auth_headers)
    assert resp.status_code == 404


def test_filter_leads_by_status(client, auth_headers):
    client.post("/api/leads", json=_lead_data({"status": "new"}), headers=auth_headers)
    client.post("/api/leads", json=_lead_data({"name": "Contacted Lead", "status": "contacted"}), headers=auth_headers)
    resp = client.get("/api/leads?status=new", headers=auth_headers)
    assert all(l["status"] == "new" for l in resp.json())


def test_convert_lead(client, auth_headers):
    created = client.post("/api/leads", json=_lead_data(), headers=auth_headers).json()
    resp = client.post(f"/api/leads/{created['id']}/convert", headers=auth_headers)
    assert resp.status_code == 200
    data = resp.json()
    assert "customer_id" in data
    # Lead status should be won
    lead = client.get(f"/api/leads/{created['id']}", headers=auth_headers).json()
    assert lead["status"] == "won"


def test_convert_already_won(client, auth_headers):
    created = client.post("/api/leads", json=_lead_data(), headers=auth_headers).json()
    client.post(f"/api/leads/{created['id']}/convert", headers=auth_headers)
    resp = client.post(f"/api/leads/{created['id']}/convert", headers=auth_headers)
    assert resp.status_code == 400


def test_add_lead_activity(client, auth_headers):
    created = client.post("/api/leads", json=_lead_data(), headers=auth_headers).json()
    resp = client.post(
        f"/api/leads/{created['id']}/activities",
        json={"activity_type": "call", "title": "Initial call", "description": "Discussed needs"},
        headers=auth_headers,
    )
    assert resp.status_code == 201
    assert resp.json()["title"] == "Initial call"


def test_get_lead_activities(client, auth_headers):
    created = client.post("/api/leads", json=_lead_data(), headers=auth_headers).json()
    client.post(f"/api/leads/{created['id']}/activities",
                json={"activity_type": "email", "title": "Follow-up"}, headers=auth_headers)
    resp = client.get(f"/api/leads/{created['id']}/activities", headers=auth_headers)
    assert resp.status_code == 200
    assert len(resp.json()) >= 1


def test_add_lead_comment(client, auth_headers):
    created = client.post("/api/leads", json=_lead_data(), headers=auth_headers).json()
    resp = client.post(
        f"/api/leads/{created['id']}/comments",
        json={"body": "Called and left voicemail"},
        headers=auth_headers,
    )
    assert resp.status_code == 201
    assert resp.json()["body"] == "Called and left voicemail"


def test_get_lead_comments(client, auth_headers):
    created = client.post("/api/leads", json=_lead_data(), headers=auth_headers).json()
    client.post(f"/api/leads/{created['id']}/comments",
                json={"body": "Test comment"}, headers=auth_headers)
    resp = client.get(f"/api/leads/{created['id']}/comments", headers=auth_headers)
    assert resp.status_code == 200
    assert len(resp.json()) >= 1
