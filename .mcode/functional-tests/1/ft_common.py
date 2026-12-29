"""Shared helpers for the milestone 1 functional tests (eShop, native lifecycle ports)."""

import atexit
import base64
import importlib
import json
import os
import pathlib
import re
import shutil
import sys
import tempfile
import threading
import time
import urllib.parse
import uuid
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import requests

IDENTITY = os.environ.get("IDENTITY_URL", "http://localhost:5223")
CATALOG = os.environ.get("CATALOG_URL", "http://localhost:5222")
ORDERING = os.environ.get("ORDERING_URL", "http://localhost:5224")
WEBHOOKS = os.environ.get("WEBHOOKS_URL", "http://localhost:5227")
BASKET_GRPC = os.environ.get("BASKET_GRPC", "localhost:5221")

# Demo values seeded by Identity.API (Config.cs / UsersSeed.cs), development only.
CLIENT_ID = "webapp"
CLIENT_SECRET = "secret"
REDIRECT_URI = "http://localhost:5045/signin-oidc"
PASSWORD = "Pass123$"
TIMEOUT = 20


def run_id():
    return uuid.uuid4().hex[:10]


def login_page(user_password, username="alice"):
    """Start the authorization-code flow and post the login form. Returns (session, response)."""
    session = requests.Session()
    query = {
        "client_id": CLIENT_ID,
        "response_type": "code",
        "scope": "openid profile orders basket webhooks offline_access",
        "redirect_uri": REDIRECT_URI,
        "nonce": run_id(),
        "state": run_id(),
    }
    first = session.get(f"{IDENTITY}/connect/authorize", params=query, allow_redirects=False, timeout=TIMEOUT)
    assert first.status_code == 302, f"authorize returned {first.status_code}: {first.text[:500]}"
    page = session.get(urllib.parse.urljoin(IDENTITY, first.headers["location"]), timeout=TIMEOUT)
    token = re.search(r'name="__RequestVerificationToken" type="hidden" value="([^"]+)"', page.text).group(1)
    return_url = re.search(r'name="ReturnUrl" value="([^"]+)"', page.text).group(1).replace("&amp;", "&")
    posted = session.post(
        page.url,
        data={
            "Username": username,
            "Password": user_password,
            "ReturnUrl": return_url,
            "__RequestVerificationToken": token,
            "button": "login",
        },
        allow_redirects=False,
        timeout=TIMEOUT,
    )
    return session, posted


def authorization_code(username="alice"):
    session, posted = login_page(PASSWORD, username)
    assert posted.status_code == 302, f"login failed with {posted.status_code}: {posted.text[-800:]}"
    callback = session.get(urllib.parse.urljoin(IDENTITY, posted.headers["location"]), allow_redirects=False, timeout=TIMEOUT)
    assert callback.status_code == 302, f"callback returned {callback.status_code}"
    return urllib.parse.parse_qs(urllib.parse.urlparse(callback.headers["location"]).query)["code"][0]


def exchange_code(code, secret=CLIENT_SECRET):
    return requests.post(
        f"{IDENTITY}/connect/token",
        data={
            "grant_type": "authorization_code",
            "code": code,
            "redirect_uri": REDIRECT_URI,
            "client_id": CLIENT_ID,
            "client_secret": secret,
        },
        timeout=TIMEOUT,
    )


def claims(jwt):
    payload = jwt.split(".")[1]
    return json.loads(base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4)))


class User:
    def __init__(self, name):
        response = exchange_code(authorization_code(name))
        assert response.status_code == 200, response.text
        self.name = name
        self.token = response.json()["access_token"]
        self.sub = claims(self.token)["sub"]
        self.headers = {"Authorization": f"Bearer {self.token}"}


# ---------------------------------------------------------------- catalog

def new_catalog_item(prefix, price=12.5, stock=50):
    return {
        "id": 900000 + uuid.uuid4().int % 90000,
        "name": f"ftrun_{prefix}_{run_id()}"[:50],
        "description": "functional test item",
        "price": price,
        "pictureFileName": "1.webp",
        "catalogTypeId": 1,
        "catalogBrandId": 1,
        "availableStock": stock,
        "restockThreshold": 1,
        "maxStockThreshold": 500,
    }


def create_item(item):
    return requests.post(f"{CATALOG}/api/catalog/items", params={"api-version": "1.0"}, json=item, timeout=TIMEOUT)


def get_item(item_id):
    return requests.get(f"{CATALOG}/api/catalog/items/{item_id}", params={"api-version": "1.0"}, timeout=TIMEOUT)


def delete_item(item_id):
    return requests.delete(f"{CATALOG}/api/catalog/items/{item_id}", params={"api-version": "1.0"}, timeout=TIMEOUT)


# ---------------------------------------------------------------- ordering

V1 = {"api-version": "1.0"}


def order_body(user, street, items=None, **overrides):
    body = {
        "userId": user.sub,
        "userName": user.name,
        "city": "Redmond",
        "street": street,
        "state": "WA",
        "country": "USA",
        "zipCode": "98052",
        "cardNumber": "4012888888881881",
        "cardHolderName": "Functional Test",
        "cardExpiration": (datetime.now(timezone.utc) + timedelta(days=400)).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "cardSecurityNumber": "123",
        "cardTypeId": 1,
        "buyer": user.sub,
        "items": items or [basket_line(1, 2, 19.5)],
    }
    body.update(overrides)
    return body


def basket_line(product_id, quantity, unit_price, name="ftrun product"):
    return {
        "id": run_id(),
        "productId": product_id,
        "productName": name,
        "unitPrice": unit_price,
        "oldUnitPrice": unit_price,
        "quantity": quantity,
        "pictureUrl": "http://localhost/pic.webp",
    }


def post_order(user, body, request_id=None):
    headers = dict(user.headers)
    headers["x-requestid"] = request_id or str(uuid.uuid4())
    return requests.post(f"{ORDERING}/api/orders", params=V1, json=body, headers=headers, timeout=TIMEOUT)


def put_order_action(user, action, order_number, request_id=None):
    """PUT /api/orders/{cancel|ship}; request_id defaults to a fresh GUID."""
    headers = dict(user.headers)
    headers["x-requestid"] = request_id or str(uuid.uuid4())
    return requests.put(f"{ORDERING}/api/orders/{action}", params=V1, json={"orderNumber": order_number},
                        headers=headers, timeout=TIMEOUT)


def list_orders(user):
    response = requests.get(f"{ORDERING}/api/orders", params=V1, headers=user.headers, timeout=TIMEOUT)
    assert response.status_code == 200, f"{response.status_code} {response.text[:500]}"
    return response.json()


def get_order(user, order_number):
    return requests.get(f"{ORDERING}/api/orders/{order_number}", params=V1, headers=user.headers, timeout=TIMEOUT)


def orders_with_street(user, street):
    """Orders of this user whose detail carries the given (unique) street."""
    found = []
    for summary in sorted(list_orders(user), key=lambda o: o["orderNumber"], reverse=True)[:25]:
        detail = get_order(user, summary["orderNumber"])
        if detail.status_code == 200 and detail.json()["street"] == street:
            found.append(detail.json())
    return found


def wait_until(predicate, timeout, interval=2.0, what="condition"):
    deadline = time.time() + timeout
    last = None
    while time.time() < deadline:
        last = predicate()
        if last:
            return last
        time.sleep(interval)
    raise AssertionError(f"timed out after {timeout}s waiting for {what}")


# ---------------------------------------------------------------- webhook receiver

class WebhookReceiver:
    """Local HTTP endpoint: answers the grant OPTIONS probe and records delivered hooks."""

    def __init__(self):
        self.deliveries = []
        self.probes = []
        receiver = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def do_OPTIONS(self):
                token = self.headers.get("X-eshop-whtoken")
                receiver.probes.append((self.path, token))
                self.send_response(200)
                if token and "noecho" not in self.path:
                    self.send_header("X-eshop-whtoken", token)
                self.send_header("Content-Length", "0")
                self.end_headers()

            def do_POST(self):
                body = self.rfile.read(int(self.headers.get("Content-Length", 0))).decode()
                receiver.deliveries.append(
                    {"path": self.path, "token": self.headers.get("X-eshop-whtoken"), "body": body}
                )
                self.send_response(200)
                self.send_header("Content-Length", "0")
                self.end_headers()

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.base = f"http://127.0.0.1:{self.server.server_address[1]}"
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def close(self):
        self.server.shutdown()
        self.server.server_close()

    def find(self, hook_type, order_id):
        for delivery in list(self.deliveries):
            data = json.loads(delivery["body"])
            if data["Type"] == hook_type and json.loads(data["Payload"]).get("OrderId") == order_id:
                return delivery
        return None


def subscribe(user, receiver, event, token, grant_path="/grant", url_path="/hook"):
    return requests.post(
        f"{WEBHOOKS}/api/webhooks",
        params=V1,
        headers=user.headers,
        json={"url": receiver.base + url_path, "token": token, "event": event, "grantUrl": receiver.base + grant_path},
        timeout=TIMEOUT,
    )


def unsubscribe(user, location_or_id):
    identifier = str(location_or_id).rstrip("/").split("/")[-1]
    return requests.delete(f"{WEBHOOKS}/api/webhooks/{identifier}", params=V1, headers=user.headers, timeout=TIMEOUT)


# ---------------------------------------------------------------- basket gRPC

PROTO_DIR = pathlib.Path(__file__).resolve().parents[3] / "src" / "Basket.API" / "Proto"
_stubs = None


def basket_stubs():
    """(messages module, stub) generated from the repository's basket.proto."""
    global _stubs
    if _stubs is None:
        import grpc
        from grpc_tools import protoc

        out = tempfile.mkdtemp(prefix="basket_stubs_")
        try:
            result = protoc.main(["protoc", f"-I{PROTO_DIR}", f"--python_out={out}", f"--grpc_python_out={out}",
                                  str(PROTO_DIR / "basket.proto")])
            assert result == 0, "protoc failed"
            sys.path.insert(0, out)
            try:
                messages = importlib.import_module("basket_pb2")
                services = importlib.import_module("basket_pb2_grpc")
            finally:
                sys.path.remove(out)
        finally:
            # Both modules are fully loaded by now, so the generated files are no longer needed.
            shutil.rmtree(out, ignore_errors=True)
        channel = grpc.insecure_channel(BASKET_GRPC)
        atexit.register(channel.close)
        _stubs = (messages, services.BasketStub(channel))
    return _stubs


def grpc_auth(user):
    return [("authorization", f"Bearer {user.token}")]


def basket_lines(response):
    return [{"productId": i.product_id, "quantity": i.quantity} for i in response.items]


def put_basket(user, lines):
    messages, stub = basket_stubs()
    request = messages.UpdateBasketRequest(
        items=[messages.BasketItem(product_id=p, quantity=q) for p, q in lines])
    return basket_lines(stub.UpdateBasket(request, metadata=grpc_auth(user), timeout=TIMEOUT))


def get_basket(user):
    messages, stub = basket_stubs()
    return basket_lines(stub.GetBasket(messages.GetBasketRequest(), metadata=grpc_auth(user), timeout=TIMEOUT))
