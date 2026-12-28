"""End-to-end order flow across Basket, Ordering, OrderProcessor, Catalog,
PaymentProcessor, RabbitMQ and Webhooks. The order processor's grace period is
one minute (checked every 30 s), so the module takes about two minutes.
"""

import uuid

import pytest
import requests

import ft_common as ft

PAID_TIMEOUT = 180


@pytest.fixture(scope="module")
def flow(bob, receiver):
    """Seed an item, fill bob's basket, register webhooks and check out two orders:
    one that can be fulfilled and one that asks for more units than are in stock."""
    item = ft.new_catalog_item("flow", price=12.5, stock=50)
    scarce = ft.new_catalog_item("scarce", price=5.0, stock=2)
    token = f"ftrun_{ft.run_id()}"
    subscriptions = []
    try:
        for seeded in (item, scarce):
            created = ft.create_item(seeded)
            assert created.status_code == 201, created.text
        for event in ("OrderPaid", "OrderShipped"):
            created = ft.subscribe(bob, receiver, event, token, url_path=f"/{token}")
            assert created.status_code == 201, created.text
            subscriptions.append(created.headers["location"])

        ft.put_basket(bob, [(item["id"], 3)])
        basket_before = ft.get_basket(bob)

        street, scarce_street = f"ftrun_{ft.run_id()}", f"ftrun_{ft.run_id()}"
        body = ft.order_body(bob, street, items=[ft.basket_line(item["id"], 3, 12.5, item["name"])])
        response = ft.post_order(bob, body)
        assert response.status_code == 200, response.text
        order_number = ft.orders_with_street(bob, street)[0]["orderNumber"]

        scarce_body = ft.order_body(bob, scarce_street, items=[ft.basket_line(scarce["id"], 10, 5.0, scarce["name"])])
        response = ft.post_order(bob, scarce_body)
        assert response.status_code == 200, response.text
        scarce_number = ft.orders_with_street(bob, scarce_street)[0]["orderNumber"]

        yield {
            "item": item, "scarce": scarce, "order": order_number, "scarce_order": scarce_number,
            "basket_before": basket_before, "token": token, "body": body, "scarce_body": scarce_body,
        }
    finally:
        for location in subscriptions:
            ft.unsubscribe(bob, location)
        ft.delete_item(item["id"])
        ft.delete_item(scarce["id"])


def status_of(user, order_number):
    return ft.get_order(user, order_number).json()["status"]


def wait_for_status(user, order_number, wanted):
    ft.wait_until(lambda: status_of(user, order_number) == wanted, PAID_TIMEOUT,
                  what=f"order {order_number} to reach {wanted} (last: {status_of(user, order_number)})")
    return ft.get_order(user, order_number)


def test_flow_checkout_empties_basket(flow, bob, capture):
    ft.wait_until(lambda: not ft.get_basket(bob), 30, 1.0, "basket to be deleted after checkout")
    after = ft.get_basket(bob)
    capture(0, {"basket_before": flow["basket_before"], "basket_after": after}, flow["body"])
    assert flow["basket_before"] == [{"productId": flow["item"]["id"], "quantity": 3}]
    assert after == []


def test_flow_order_reaches_paid(flow, bob, capture):
    try:
        ft.wait_until(lambda: status_of(bob, flow["order"]) == "Paid", PAID_TIMEOUT, what="order to reach Paid")
    finally:
        response = ft.get_order(bob, flow["order"])
        capture(response.status_code, response.text, flow["body"])
    assert response.json()["status"] == "Paid"
    assert response.json()["total"] == 37.5


def test_flow_paid_order_reduces_catalog_stock(flow, bob, capture):
    wait_for_status(bob, flow["order"], "Paid")
    try:
        ft.wait_until(lambda: ft.get_item(flow["item"]["id"]).json()["availableStock"] == 47, 30, 1.0,
                      "stock to drop from 50 to 47")
    finally:
        response = ft.get_item(flow["item"]["id"])
        capture(response.status_code, response.text)
    assert response.json()["availableStock"] == 47


def test_flow_paid_webhook_is_delivered(flow, bob, receiver, capture):
    wait_for_status(bob, flow["order"], "Paid")
    delivery = ft.wait_until(lambda: receiver.find("OrderPaid", flow["order"]), 30, 1.0, "OrderPaid webhook")
    capture(200, delivery)
    assert delivery["token"] == flow["token"]
    assert delivery["path"] == f"/{flow['token']}"


def test_flow_ship_paid_order_and_deliver_shipped_webhook(flow, bob, receiver, capture):
    wait_for_status(bob, flow["order"], "Paid")
    headers = dict(bob.headers, **{"x-requestid": str(uuid.uuid4())})
    response = requests.put(f"{ft.ORDERING}/api/orders/ship", params=ft.V1, json={"orderNumber": flow["order"]},
                            headers=headers, timeout=ft.TIMEOUT)
    assert response.status_code == 200, response.text
    after = ft.get_order(bob, flow["order"]).json()
    delivery = ft.wait_until(lambda: receiver.find("OrderShipped", flow["order"]), 30, 1.0, "OrderShipped webhook")
    capture(response.status_code, {"order_status": after["status"], "webhook": delivery}, {"orderNumber": flow["order"]})
    assert after["status"] == "Shipped"
    assert delivery["token"] == flow["token"]


def test_flow_order_exceeding_stock_is_cancelled(flow, bob, capture):
    try:
        ft.wait_until(lambda: status_of(bob, flow["scarce_order"]) == "Cancelled", PAID_TIMEOUT,
                      what="over-stock order to be cancelled")
    finally:
        response = ft.get_order(bob, flow["scarce_order"])
        capture(response.status_code, response.text, flow["scarce_body"])
    assert response.json()["status"] == "Cancelled"
    assert ft.get_item(flow["scarce"]["id"]).json()["availableStock"] == 2
