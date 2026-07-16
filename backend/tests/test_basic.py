def test_root_endpoint(client):
    response = client.get("/")
    assert response.status_code == 200
    assert response.json()["name"] == "PromZakaz"
    assert response.json()["version"] == "1.0.0"


def test_login_rejects_wrong_password(client):
    response = client.post("/api/auth/login", json={"login": "manager", "password": "wrong"})
    assert response.status_code == 401


def test_protected_endpoint_requires_token(client):
    response = client.get("/api/reports/summary")
    assert response.status_code == 401


def test_summary_is_built_from_database(client, manager_headers):
    response = client.get("/api/reports/summary", headers=manager_headers)
    assert response.status_code == 200
    body = response.json()
    assert body["total_orders"] == 240
    assert body["on_time_percent"] == 91
    assert body["overdue_orders"] == 6
    assert body["status_percentages"] == {
        "in_production": 40,
        "ready": 30,
        "new": 20,
        "waiting_purchase": 10,
    }


def test_create_client_and_order(client, manager_headers):
    client_response = client.post(
        "/api/clients/",
        headers=manager_headers,
        json={"name": "Тестовый клиент", "phone": "+7 900 000-00-00"},
    )
    assert client_response.status_code == 201
    client_id = client_response.json()["id"]

    order_response = client.post(
        "/api/orders/",
        headers=manager_headers,
        json={
            "client_id": client_id,
            "product_name": "Тестовый шкаф",
            "quantity": 1,
            "price": 10000,
            "responsible": "Сидорова Н.П.",
        },
    )
    assert order_response.status_code == 201
    order = order_response.json()
    assert order["order_number"].startswith("PM-")

    stages = client.get(f"/api/orders/{order['id']}/stages/", headers=manager_headers)
    assert stages.status_code == 200
    assert len(stages.json()) == 4


def test_material_shortage_changes_order_status(client, manager_headers):
    orders = client.get("/api/orders/", headers=manager_headers).json()
    order_id = next(item["id"] for item in orders if item["order_number"] == "PM-2026-00045")
    materials = client.get("/api/materials/", headers=manager_headers).json()
    material_id = next(item["id"] for item in materials if item["code"] == "HETTICH-SET")

    response = client.post(
        f"/api/orders/{order_id}/materials",
        headers=manager_headers,
        json={"material_id": material_id, "quantity_required": 100},
    )
    assert response.status_code == 200
    assert response.json()["reserved"] is False
    assert response.json()["order_status"] == "waiting_purchase"


def test_master_can_update_stage(client, manager_headers, master_headers):
    orders = client.get("/api/orders/", headers=manager_headers).json()
    order_id = next(item["id"] for item in orders if item["order_number"] == "PM-2026-00045")
    stages = client.get(f"/api/orders/{order_id}/stages/", headers=manager_headers).json()
    stage_id = stages[2]["id"]

    response = client.patch(
        f"/api/orders/{order_id}/stages/{stage_id}",
        headers=master_headers,
        json={"status": "completed", "comment": "Этап выполнен"},
    )
    assert response.status_code == 200
    assert response.json()["status"] == "completed"
    assert response.json()["completed_at"] is not None


def test_admin_can_create_user(client, admin_headers):
    response = client.post(
        "/api/users/",
        headers=admin_headers,
        json={
            "login": "tester",
            "full_name": "Тестов Тест Тестович",
            "email": "tester@prommebel.local",
            "password": "demo",
            "role_name": "manager",
        },
    )
    assert response.status_code == 201
    assert response.json()["login"] == "tester"
