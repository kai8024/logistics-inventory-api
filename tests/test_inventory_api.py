from collections.abc import Callable

import pytest
from fastapi import FastAPI
from httpx import AsyncClient
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from app.models import Role

pytestmark = pytest.mark.anyio
Authorization = Callable[[Role], dict[str, str]]


def order_payload(product: dict, quantity: int = 2) -> dict:
    return {"product_id": product["id"], "quantity": quantity, "delivery_address": "Calle 10 #20-30, Bogotá"}


async def test_health_checks_database(client: AsyncClient) -> None:
    response = await client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


async def test_create_order_reduces_stock(client: AsyncClient, authorize: Authorization, product: dict) -> None:
    headers = authorize(Role.CLIENT)
    response = await client.post("/orders", json=order_payload(product, 5), headers=headers)

    assert response.status_code == 201
    order = response.json()
    assert order["status"] == "pendiente"
    assert order["quantity"] == 5
    assert order["product_id"] == product["id"]
    details = await client.get(f"/products/{product['id']}", headers=headers)
    assert details.json()["stock"] == 0


async def test_insufficient_stock_leaves_inventory_and_orders_unchanged(
    client: AsyncClient, authorize: Authorization, product: dict
) -> None:
    headers = authorize(Role.CLIENT)
    response = await client.post("/orders", json=order_payload(product, 6), headers=headers)

    assert response.status_code == 409
    assert response.json()["code"] == "insufficient_stock"
    details = await client.get(f"/products/{product['id']}", headers=headers)
    assert details.json()["stock"] == 5
    assert (await client.get("/orders", headers=headers)).json()["total"] == 0


async def test_failed_order_insert_rolls_back_stock_deduction(
    client: AsyncClient, app: FastAPI, authorize: Authorization, product: dict
) -> None:
    with app.state.session_factory.begin() as session:
        session.execute(text("""
            CREATE TRIGGER reject_order BEFORE INSERT ON shipping_orders
            BEGIN
                SELECT RAISE(ABORT, 'forced insert failure');
            END
        """))
    headers = authorize(Role.CLIENT)

    with pytest.raises(IntegrityError, match="forced insert failure"):
        await client.post("/orders", json=order_payload(product), headers=headers)

    details = await client.get(f"/products/{product['id']}", headers=headers)
    assert details.json()["stock"] == 5
    assert (await client.get("/orders", headers=headers)).json()["total"] == 0


async def test_orders_are_private_to_customers_and_paginated_for_staff(
    client: AsyncClient, authorize: Authorization, product: dict
) -> None:
    buyer, other, operator = (authorize(role) for role in (Role.CLIENT, Role.CLIENT, Role.OPERATOR))
    first = await client.post("/orders", json=order_payload(product), headers=buyer)
    second = await client.post("/orders", json=order_payload(product), headers=other)
    assert first.status_code == second.status_code == 201

    assert (await client.get(f"/orders/{first.json()['id']}", headers=other)).status_code == 404
    assert (await client.get("/orders", headers=buyer)).json()["items"] == [first.json()]
    page = await client.get("/orders?page=2&page_size=1", headers=operator)
    assert page.status_code == 200
    assert page.json() == {"items": [second.json()], "page": 2, "page_size": 1, "total": 2}


async def test_staff_can_advance_shipping_status_in_order(
    client: AsyncClient, authorize: Authorization, product: dict
) -> None:
    buyer, operator = authorize(Role.CLIENT), authorize(Role.OPERATOR)
    order = await client.post("/orders", json=order_payload(product), headers=buyer)
    assert order.status_code == 201
    url = f"/orders/{order.json()['id']}/status"

    assert (await client.patch(url, json={"status": "en_transito"}, headers=buyer)).status_code == 403
    skipped = await client.patch(url, json={"status": "entregado"}, headers=operator)
    assert skipped.status_code == 409
    assert skipped.json()["code"] == "invalid_order_transition"
    for state in ("en_transito", "entregado", "entregado"):
        response = await client.patch(url, json={"status": state}, headers=operator)
        assert response.status_code == 200
        assert response.json()["status"] == state
    assert (await client.patch(url, json={"status": "pendiente"}, headers=operator)).status_code == 409


async def test_inventory_management_enforces_permissions_and_respects_order_history(
    client: AsyncClient, authorize: Authorization, product: dict
) -> None:
    buyer, operator, admin = (authorize(role) for role in (Role.CLIENT, Role.OPERATOR, Role.ADMIN))
    url = f"/products/{product['id']}"

    assert (await client.patch(f"{url}/stock", json={"delta": 1}, headers=buyer)).status_code == 403
    changed = await client.patch(f"{url}/stock", json={"delta": 2}, headers=operator)
    assert changed.status_code == 200
    assert changed.json()["stock"] == 7
    replaced = await client.put(url, json={"sku": "box-02", "name": "Caja reforzada"}, headers=operator)
    assert replaced.status_code == 200
    assert replaced.json()["sku"] == "BOX-02"
    assert replaced.json()["stock"] == 7
    assert (await client.delete(url, headers=operator)).status_code == 403

    spare = await client.post("/products", json={"sku": "SPARE", "name": "Repuesto"}, headers=operator)
    assert spare.status_code == 201
    assert (await client.delete(f"/products/{spare.json()['id']}", headers=admin)).status_code == 204
    assert (await client.post("/orders", json=order_payload(product), headers=buyer)).status_code == 201
    deletion = await client.delete(url, headers=admin)
    assert deletion.status_code == 409
    assert deletion.json()["code"] == "product_has_orders"
