def _customer_payload(name="Jordan Green"):
    return {
        "customer_name": name,
        "customer_details": {
            "address": "123 Meadow Lane",
            "email": "jordan@example.com",
            "phone": "555-012-3456",
        },
    }


def test_customer_crud(authenticated_client):
    created = authenticated_client.post("/api/customers", json=_customer_payload())
    assert created.status_code == 201
    customer_id = created.json()["customer_id"]
    assert authenticated_client.get(f"/api/customers/{customer_id}").json()["customer_name"] == "Jordan Green"
    assert len(authenticated_client.get("/api/customers").json()) == 1

    updated = authenticated_client.put(
        f"/api/customers/{customer_id}",
        json=_customer_payload("Jordan M. Green"),
    )
    assert updated.status_code == 200
    assert updated.json()["customer_name"] == "Jordan M. Green"
    assert authenticated_client.delete(f"/api/customers/{customer_id}").status_code == 204
    assert authenticated_client.get(f"/api/customers/{customer_id}").status_code == 404


def test_request_crud_and_missing_customer(authenticated_client):
    assert authenticated_client.post(
        "/api/requests",
        json={"customer_id": 404, "request_details": {"status": "requested"}},
    ).status_code == 404
    customer_id = authenticated_client.post("/api/customers", json=_customer_payload()).json()["customer_id"]
    payload = {"customer_id": customer_id, "request_details": {"status": "requested"}}
    created = authenticated_client.post("/api/requests", json=payload)
    assert created.status_code == 201
    request_id = created.json()["request_id"]
    assert authenticated_client.get(f"/api/requests/{request_id}").status_code == 200
    assert len(authenticated_client.get("/api/requests").json()) == 1
    assert authenticated_client.put(
        f"/api/requests/{request_id}",
        json={**payload, "request_details": {"status": "scheduled"}},
    ).json()["request_details"]["status"] == "scheduled"
    legacy_history = authenticated_client.get(f"/api/requests/{request_id}").json()["request_details"]["status_history"]
    assert legacy_history[-1]["status"] == "scheduled"
    assert legacy_history[-1]["user"] == "owner@example.com"
    preserved = authenticated_client.put(
        f"/api/requests/{request_id}",
        json={**payload, "request_details": {"status": "scheduled", "request_text": "Updated details"}},
    ).json()["request_details"]
    assert len(preserved["status_history"]) == 1
    assert authenticated_client.delete(f"/api/requests/{request_id}").status_code == 204
    assert authenticated_client.get(f"/api/requests/{request_id}").status_code == 404


def test_contact_creates_customer_request_and_schedules_email(authenticated_client, monkeypatch):
    sent = []
    monkeypatch.setattr(
        "app.main.send_confirmation_email",
        lambda email, name: sent.append((email, name)),
    )
    response = authenticated_client.post(
        "/api/contact",
        json={
            "name": "Taylor Lawn",
            "address": "42 Green Street",
            "email": "taylor@example.com",
            "phone": "(555) 555-0199",
            "service_request": "Please mow the front and back lawn.",
        },
    )
    assert response.status_code == 201
    result = response.json()
    customer = authenticated_client.get(f"/api/customers/{result['customer_id']}").json()
    request = authenticated_client.get(f"/api/requests/{result['request_id']}").json()
    assert customer["customer_details"]["address"] == "42 Green Street"
    assert request["customer_id"] == result["customer_id"]
    assert request["request_details"]["status"] == "requested"
    assert request["request_details"]["request_text"] == "Please mow the front and back lawn."
    assert sent == [("taylor@example.com", "Taylor Lawn")]


def test_contact_validates_email_and_phone(client):
    payload = {
        "name": "Taylor Lawn",
        "address": "42 Green Street",
        "email": "not-an-email",
        "phone": "555-555-5555",
        "service_request": "Mowing",
    }
    assert client.post("/api/contact", json=payload).status_code == 422
    payload["email"] = "taylor@example.com"
    payload["phone"] = "555"
    assert client.post("/api/contact", json=payload).status_code == 422


def test_customer_crud_requires_admin_session(client):
    assert client.get("/api/customers").status_code == 401
    assert client.post("/api/customers", json=_customer_payload()).status_code == 401


def test_google_login_verifies_token_and_sets_session(client, monkeypatch):
    from app.auth import SESSION_COOKIE_NAME
    from app.config import get_settings
    from app.models import AdminUser

    settings = get_settings()
    monkeypatch.setattr(settings, "google_client_id", "test-google-client-id")
    monkeypatch.setattr(settings, "session_jwt_secret", "test-session-signing-secret-with-32-bytes")
    with client.app.state.testing_session_local() as db:
        db.add(AdminUser(email="owner@example.com", is_active=True))
        db.commit()

    verified = []

    def mock_google_verification(credential, audience):
        verified.append((credential, audience))
        return {
            "iss": "https://accounts.google.com",
            "email": "Owner@Example.com",
            "email_verified": True,
        }

    monkeypatch.setattr("app.auth.verify_google_id_token", mock_google_verification)
    response = client.post(
        "/api/auth/google",
        json={"credential": "google-id-token"},
        headers={"Origin": "http://localhost:5174"},
    )
    assert response.status_code == 200
    assert response.json() == {"email": "owner@example.com"}
    assert verified == [("google-id-token", "test-google-client-id")]
    assert response.cookies.get(SESSION_COOKIE_NAME)
    assert "httponly" in response.headers["set-cookie"].lower()


def test_google_login_rejects_non_allowlisted_email(client, monkeypatch, caplog):
    from app.config import get_settings

    monkeypatch.setattr(get_settings(), "google_client_id", "test-google-client-id")
    monkeypatch.setattr(
        "app.auth.verify_google_id_token",
        lambda _credential, _audience: {
            "iss": "accounts.google.com",
            "email": "not-allowed@example.com",
            "email_verified": True,
        },
    )
    response = client.post(
        "/api/auth/google",
        json={"credential": "do-not-log-this-token"},
        headers={"Origin": "http://localhost:5174"},
    )
    assert response.status_code == 403
    assert "not-allowed@example.com" in caplog.text
    assert "do-not-log-this-token" not in caplog.text


def test_google_login_rejects_invalid_token(client, monkeypatch):
    from app.config import get_settings

    monkeypatch.setattr(get_settings(), "google_client_id", "test-google-client-id")
    monkeypatch.setattr(
        "app.auth.verify_google_id_token",
        lambda _credential, _audience: (_ for _ in ()).throw(ValueError("invalid")),
    )
    response = client.post(
        "/api/auth/google",
        json={"credential": "invalid-token"},
        headers={"Origin": "http://localhost:5174"},
    )
    assert response.status_code == 401


def test_admin_endpoints_require_valid_session(client):
    from app.auth import SESSION_COOKIE_NAME

    assert client.get("/api/admin/requests?tab=ongoing").status_code == 401
    client.cookies.set(SESSION_COOKIE_NAME, "invalid-session-token")
    assert client.get("/api/admin/requests?tab=ongoing").status_code == 401


def _submit_request(client, name, request_text):
    response = client.post(
        "/api/contact",
        json={
            "name": name,
            "address": "123 Meadow Lane",
            "email": f"{name.split()[0].lower()}@example.com",
            "phone": "555-012-3456",
            "service_request": request_text,
        },
    )
    assert response.status_code == 201
    return response.json()["request_id"]


def test_admin_request_tabs_and_status_history(authenticated_client):
    request_id = _submit_request(authenticated_client, "Jordan Green", "Install sprinklers")
    other_id = _submit_request(authenticated_client, "Taylor Green", "Mow the lawn")

    ongoing = authenticated_client.get("/api/admin/requests?tab=ongoing")
    assert ongoing.status_code == 200
    assert [item["request_id"] for item in ongoing.json()] == [other_id, request_id]
    assert ongoing.json()[0]["customer_name"] == "Taylor Green"
    assert ongoing.json()[0]["customer_details"]["address"] == "123 Meadow Lane"
    assert ongoing.json()[0]["request_text"] == "Mow the lawn"

    updated = authenticated_client.patch(
        f"/api/admin/requests/{request_id}/status",
        json={"status": "quoted"},
    )
    assert updated.status_code == 200
    history = updated.json()["request_details"]["status_history"]
    assert history[-1]["status"] == "quoted"
    assert history[-1]["user"] == "owner@example.com"
    assert history[-1]["timestamp"]

    paid = authenticated_client.patch(
        f"/api/admin/requests/{request_id}/status",
        json={"status": "paid"},
    )
    assert paid.status_code == 200
    assert [item["request_id"] for item in authenticated_client.get(
        "/api/admin/requests?tab=paid"
    ).json()] == [request_id]
    assert [item["request_id"] for item in authenticated_client.get(
        "/api/admin/requests?tab=ongoing"
    ).json()] == [other_id]
    assert authenticated_client.patch(
        f"/api/admin/requests/{request_id}/status",
        json={"status": "contacted"},
    ).json()["request_details"]["status"] == "contacted"
    assert authenticated_client.patch(
        f"/api/admin/requests/{request_id}/status",
        json={"status": "unknown"},
    ).status_code == 422


def test_admin_notes_create_list_edit_and_delete(authenticated_client):
    request_id = _submit_request(authenticated_client, "Jordan Green", "Install sprinklers")
    created = authenticated_client.post(
        f"/api/admin/requests/{request_id}/notes",
        json={"text": "Call about the estimate"},
    )
    assert created.status_code == 201
    note = created.json()
    assert note["text"] == "Call about the estimate"
    assert note["user"] == "owner@example.com"
    assert note["timestamp"]
    assert authenticated_client.get(
        f"/api/admin/requests/{request_id}/notes"
    ).json() == [note]

    edited = authenticated_client.patch(
        f"/api/admin/requests/{request_id}/notes/{note['id']}",
        json={"text": "Customer called back"},
    )
    assert edited.status_code == 200
    assert edited.json()["text"] == "Customer called back"
    assert authenticated_client.delete(
        f"/api/admin/requests/{request_id}/notes/{note['id']}"
    ).status_code == 204
    assert authenticated_client.get(
        f"/api/admin/requests/{request_id}/notes"
    ).json() == []
