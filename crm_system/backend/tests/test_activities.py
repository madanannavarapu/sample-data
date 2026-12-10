"""Activity CRUD + filter tests."""


def test_list_activities(client, auth_headers):
    # Create a lead with an activity first
    lead = client.post("/api/leads", json={"name": "Activity Lead"}, headers=auth_headers).json()
    client.post(f"/api/leads/{lead['id']}/activities",
                json={"activity_type": "note", "title": "Test note"}, headers=auth_headers)
    resp = client.get("/api/activities", headers=auth_headers)
    assert resp.status_code == 200
    assert len(resp.json()) >= 1


def test_filter_activities_by_type(client, auth_headers):
    lead = client.post("/api/leads", json={"name": "Filter Lead"}, headers=auth_headers).json()
    client.post(f"/api/leads/{lead['id']}/activities",
                json={"activity_type": "call", "title": "Call"}, headers=auth_headers)
    client.post(f"/api/leads/{lead['id']}/activities",
                json={"activity_type": "email", "title": "Email"}, headers=auth_headers)
    resp = client.get("/api/activities?activity_type=call", headers=auth_headers)
    assert all(a["activity_type"] == "call" for a in resp.json())


def test_list_activities_unauthenticated(client):
    resp = client.get("/api/activities")
    assert resp.status_code == 401


def test_get_activity(client, auth_headers):
    lead = client.post("/api/leads", json={"name": "Get Activity Lead"}, headers=auth_headers).json()
    act = client.post(f"/api/leads/{lead['id']}/activities",
                      json={"activity_type": "meeting", "title": "Demo"}, headers=auth_headers).json()
    resp = client.get(f"/api/activities/{act['id']}", headers=auth_headers)
    assert resp.status_code == 200
    assert resp.json()["title"] == "Demo"


def test_get_activity_not_found(client, auth_headers):
    resp = client.get("/api/activities/9999", headers=auth_headers)
    assert resp.status_code == 404


def test_update_activity(client, auth_headers):
    lead = client.post("/api/leads", json={"name": "Update Act Lead"}, headers=auth_headers).json()
    act = client.post(f"/api/leads/{lead['id']}/activities",
                      json={"activity_type": "note", "title": "Original"}, headers=auth_headers).json()
    resp = client.put(f"/api/activities/{act['id']}", json={"title": "Updated", "description": "New desc"}, headers=auth_headers)
    assert resp.status_code == 200
    assert resp.json()["title"] == "Updated"
    assert resp.json()["description"] == "New desc"


def test_delete_activity(client, auth_headers):
    lead = client.post("/api/leads", json={"name": "Delete Act Lead"}, headers=auth_headers).json()
    act = client.post(f"/api/leads/{lead['id']}/activities",
                      json={"activity_type": "note", "title": "Delete me"}, headers=auth_headers).json()
    resp = client.delete(f"/api/activities/{act['id']}", headers=auth_headers)
    assert resp.status_code == 204
    # Verify gone
    resp = client.get(f"/api/activities/{act['id']}", headers=auth_headers)
    assert resp.status_code == 404
