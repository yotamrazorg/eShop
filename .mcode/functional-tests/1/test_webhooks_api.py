"""Webhooks.API subscription management, with a local receiver for the grant probe."""

import requests

import ft_common as ft

HOOKS = f"{ft.WEBHOOKS}/api/webhooks"


def test_webhooks_require_authentication(capture):
    response = requests.get(HOOKS, params=ft.V1, timeout=ft.TIMEOUT)
    capture(response.status_code, response.text)
    assert response.status_code == 401


def test_webhooks_subscribe_list_get_delete(alice, receiver, capture):
    token = f"ftrun_{ft.run_id()}"
    created = ft.subscribe(alice, receiver, "OrderPaid", token, url_path=f"/{token}")
    assert created.status_code == 201, created.text
    location = created.headers["location"]
    identifier = int(location.rstrip("/").split("/")[-1])
    try:
        assert ("/grant", token) in receiver.probes, "grant URL was never probed"
        listed = requests.get(HOOKS, params=ft.V1, headers=alice.headers, timeout=ft.TIMEOUT)
        one = requests.get(f"{HOOKS}/{identifier}", params=ft.V1, headers=alice.headers, timeout=ft.TIMEOUT)
        deleted = ft.unsubscribe(alice, identifier)
        gone = requests.get(f"{HOOKS}/{identifier}", params=ft.V1, headers=alice.headers, timeout=ft.TIMEOUT)
        capture(created.status_code, {"location": location, "get": one.text, "list_status": listed.status_code,
                                      "delete_status": deleted.status_code, "get_after_delete": gone.status_code},
                {"url": f"{receiver.base}/{token}", "event": "OrderPaid", "grantUrl": f"{receiver.base}/grant"})
        assert listed.status_code == 200 and identifier in [s["id"] for s in listed.json()]
        assert one.status_code == 200 and one.json()["destUrl"] == f"{receiver.base}/{token}"
        assert deleted.status_code == 202
        assert gone.status_code == 404
    finally:
        ft.unsubscribe(alice, identifier)


def test_webhooks_grant_url_without_token_echo_is_rejected(alice, receiver, capture):
    response = ft.subscribe(alice, receiver, "OrderPaid", f"ftrun_{ft.run_id()}", grant_path="/noecho")
    capture(response.status_code, response.text)
    assert response.status_code == 400, response.text
    assert "Invalid grant URL" in response.text


def test_webhooks_invalid_request_is_validation_problem(alice, capture):
    body = {"url": "not-a-url", "token": "t", "event": "NoSuchEvent", "grantUrl": "also-not-a-url"}
    response = requests.post(HOOKS, params=ft.V1, json=body, headers=alice.headers, timeout=ft.TIMEOUT)
    capture(response.status_code, response.text, body)
    assert response.status_code == 400, response.text
    assert response.json()["errors"]
