from collections.abc import Callable

import pytest
from httpx import AsyncClient

from app.models import Role

pytestmark = pytest.mark.anyio
Authorization = Callable[[Role], dict[str, str]]


async def test_only_admin_can_manage_users(client: AsyncClient, authorize: Authorization) -> None:
    admin = authorize(Role.ADMIN)
    operator = authorize(Role.OPERATOR)
    customer = authorize(Role.CLIENT)
    data = {"email": "new-operator@example.com", "password": "test-password-12345", "role": "operador"}

    for headers in (operator, customer):
        assert (await client.get("/users", headers=headers)).status_code == 403
        assert (await client.post("/users", headers=headers, json=data)).status_code == 403
    created = await client.post("/users", headers=admin, json=data)
    assert created.status_code == 201
    assert created.json()["role"] == "operador"
    assert "password" not in created.json()
    listed = await client.get("/users?search=NEW-OPERATOR", headers=admin)
    assert listed.json()["items"] == [created.json()]
    assert (await client.post("/users", headers=admin, json=data)).status_code == 409


async def test_dashboard_and_status_filter_preserve_customer_visibility(
    client: AsyncClient, authorize: Authorization, product: dict
) -> None:
    admin, buyer, other = (authorize(role) for role in (Role.ADMIN, Role.CLIENT, Role.CLIENT))
    payload = {"product_id": product["id"], "quantity": 1, "delivery_address": "Bogota"}
    first = await client.post("/orders", headers=buyer, json=payload)
    second = await client.post("/orders", headers=other, json=payload)
    assert first.status_code == second.status_code == 201
    assert (await client.patch(
        f"/orders/{second.json()['id']}/status", headers=admin, json={"status": "en_transito"}
    )).status_code == 200

    summary = (await client.get("/dashboard", headers=admin)).json()
    assert (summary["products"], summary["stock"], summary["low_stock"]) == (1, 3, 1)
    assert (summary["orders"], summary["pending"], summary["in_transit"]) == (2, 1, 1)
    own = (await client.get("/dashboard", headers=buyer)).json()
    assert (own["orders"], own["pending"], own["in_transit"]) == (1, 1, 0)
    assert own["recent_orders"] == [first.json()]
    assert (await client.get("/orders?status=en_transito", headers=buyer)).json()["total"] == 0
    assert (await client.get("/orders?status=en_transito", headers=admin)).json()["total"] == 1


async def test_product_search_is_case_insensitive_and_literal(
    client: AsyncClient, authorize: Authorization, product: dict
) -> None:
    headers = authorize(Role.CLIENT)
    assert (await client.get("/products?search=box", headers=headers)).json()["items"] == [product]
    assert (await client.get("/products?search=%25", headers=headers)).json()["total"] == 0
