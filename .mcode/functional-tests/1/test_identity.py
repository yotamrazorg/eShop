"""Identity.API: started with the `identitydb` connection string, serves logins and tokens."""

import requests

import ft_common as ft


def test_identity_code_flow_issues_access_token(capture):
    # Login reads the user from the Identity database, so this fails if Identity.API
    # cannot resolve its connection string.
    response = ft.exchange_code(ft.authorization_code("alice"))
    body = response.json()
    claims = ft.claims(body["access_token"]) if response.status_code == 200 else {}
    capture(
        response.status_code,
        {"token_type": body.get("token_type"), "scope": body.get("scope"), "expires_in": body.get("expires_in"),
         "iss": claims.get("iss"), "client_id": claims.get("client_id"), "preferred_username": claims.get("preferred_username"),
         "sub": claims.get("sub")},
    )
    assert response.status_code == 200, response.text
    assert body["token_type"] == "Bearer"
    assert claims["iss"] == ft.IDENTITY
    assert claims["preferred_username"] == "alice"
    assert claims["sub"]
    assert {"orders", "basket", "webhooks"} <= set(claims["scope"])


def test_identity_login_rejects_wrong_password(capture):
    _, response = ft.login_page("not-the-password")
    marker = "Invalid username or password"
    capture(response.status_code, {"location": response.headers.get("location"), "contains_error": marker in response.text},
            {"Username": "alice", "Password": "not-the-password"})
    assert response.status_code == 200
    assert marker in response.text
    assert "location" not in response.headers


def test_identity_token_rejects_bad_client_secret(capture):
    response = ft.exchange_code(ft.authorization_code("alice"), secret="wrong-secret")
    capture(response.status_code, response.text, {"grant_type": "authorization_code", "client_secret": "wrong-secret"})
    assert response.status_code == 400, response.text
    assert response.json()["error"] == "invalid_client"
