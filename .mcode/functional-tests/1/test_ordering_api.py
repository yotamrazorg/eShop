"""Ordering.API HTTP behaviour, including FluentValidation and request idempotency."""

import uuid
from datetime import datetime, timedelta, timezone

import requests

import ft_common as ft

ORDERS = f"{ft.ORDERING}/api/orders"
EMPTY_GUID = "00000000-0000-0000-0000-000000000000"


def test_orders_require_authentication(capture):
    response = requests.get(ORDERS, params=ft.V1, timeout=ft.TIMEOUT)
    capture(response.status_code, response.text)
    assert response.status_code == 401


def test_orders_card_types(alice, capture):
    response = requests.get(f"{ORDERS}/cardtypes", params=ft.V1, headers=alice.headers, timeout=ft.TIMEOUT)
    capture(response.status_code, response.text)
    assert response.status_code == 200, response.text
    assert {c["name"] for c in response.json()} == {"Amex", "Visa", "MasterCard"}


def test_orders_draft_computes_total(alice, capture):
    body = {"buyerId": alice.sub, "items": [ft.basket_line(1, 2, 19.5), ft.basket_line(2, 3, 10.0)]}
    response = requests.post(f"{ORDERS}/draft", params=ft.V1, json=body, headers=alice.headers, timeout=ft.TIMEOUT)
    capture(response.status_code, response.text, body)
    assert response.status_code == 200, response.text
    assert response.json()["total"] == 69.0
    assert [(i["productId"], i["units"]) for i in response.json()["orderItems"]] == [(1, 2), (2, 3)]


def test_orders_create_persists_order(alice, capture):
    street = f"ftrun_{ft.run_id()}"
    body = ft.order_body(alice, street)
    response = ft.post_order(alice, body)
    assert response.status_code == 200, response.text
    found = ft.orders_with_street(alice, street)
    capture(response.status_code, {"create_body": response.text, "persisted": found}, body)
    assert len(found) == 1
    order = found[0]
    assert order["total"] == 39.0
    assert order["city"] == "Redmond" and order["zipcode"] == "98052"
    assert order["orderItems"][0]["units"] == 2
    assert order["status"] in {"Submitted", "AwaitingValidation", "StockConfirmed", "Paid"}


def test_orders_create_with_empty_request_id_is_400(alice, capture):
    street = f"ftrun_{ft.run_id()}"
    body = ft.order_body(alice, street)
    response = ft.post_order(alice, body, request_id=EMPTY_GUID)
    capture(response.status_code, response.text, body)
    assert response.status_code == 400, response.text
    assert "RequestId is missing." in response.text
    assert ft.orders_with_street(alice, street) == []


def test_orders_validation_rejects_invalid_orders(alice, capture):
    # The API answers 200 (pre-existing contract: the command handler swallows the
    # validation exception); the observable rule is that nothing is persisted.
    yesterday = (datetime.now(timezone.utc) - timedelta(days=2)).strftime("%Y-%m-%dT%H:%M:%SZ")
    cases = {
        "empty_city": {"city": ""},
        "expired_card": {"cardExpiration": yesterday},
        "short_security_number": {"cardSecurityNumber": "12"},
        "short_card_number": {"cardNumber": "12345678"},
    }
    observed = {}
    last_status = None
    for label, override in cases.items():
        street = f"ftrun_{ft.run_id()}"
        response = ft.post_order(alice, ft.order_body(alice, street, **override))
        last_status = response.status_code
        observed[label] = {"status": response.status_code, "persisted": len(ft.orders_with_street(alice, street))}
    capture(last_status, observed, cases)
    assert all(v == {"status": 200, "persisted": 0} for v in observed.values()), observed


def test_orders_duplicate_request_id_creates_one_order(alice, capture):
    street = f"ftrun_{ft.run_id()}"
    body = ft.order_body(alice, street)
    request_id = str(uuid.uuid4())
    first = ft.post_order(alice, body, request_id)
    second = ft.post_order(alice, body, request_id)
    found = ft.orders_with_street(alice, street)
    capture(second.status_code, {"first_status": first.status_code, "second_status": second.status_code,
                                 "orders_persisted": len(found)}, body)
    assert first.status_code == second.status_code == 200
    assert len(found) == 1


def test_orders_cancel_submitted_order(alice, capture):
    street = f"ftrun_{ft.run_id()}"
    assert ft.post_order(alice, ft.order_body(alice, street)).status_code == 200
    order_number = ft.orders_with_street(alice, street)[0]["orderNumber"]
    headers = dict(alice.headers, **{"x-requestid": str(uuid.uuid4())})
    response = requests.put(f"{ORDERS}/cancel", params=ft.V1, json={"orderNumber": order_number}, headers=headers,
                            timeout=ft.TIMEOUT)
    after = ft.get_order(alice, order_number)
    capture(response.status_code, {"cancel_body": response.text, "order_after": after.json()}, {"orderNumber": order_number})
    assert response.status_code == 200, response.text
    assert after.json()["status"] == "Cancelled"


def test_orders_unknown_order_is_404(alice, capture):
    response = ft.get_order(alice, 999999999)
    capture(response.status_code, response.text)
    assert response.status_code == 404


def test_orders_cancel_and_ship_reject_empty_request_id(alice, capture):
    headers = dict(alice.headers, **{"x-requestid": EMPTY_GUID})
    results = {}
    for action in ("cancel", "ship"):
        response = requests.put(f"{ORDERS}/{action}", params=ft.V1, json={"orderNumber": 1}, headers=headers,
                                timeout=ft.TIMEOUT)
        results[action] = (response.status_code, response.text)
    capture(results["ship"][0], results, {"orderNumber": 1})
    for status, text in results.values():
        assert status == 400, results
        assert "Empty GUID is not valid for request ID" in text


def test_orders_ship_unknown_order_fails(alice, capture):
    headers = dict(alice.headers, **{"x-requestid": str(uuid.uuid4())})
    response = requests.put(f"{ORDERS}/ship", params=ft.V1, json={"orderNumber": 999999999}, headers=headers,
                            timeout=ft.TIMEOUT)
    capture(response.status_code, response.text, {"orderNumber": 999999999})
    assert response.status_code == 500
    assert "Ship order failed to process." in response.text
