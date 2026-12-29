"""Catalog.API HTTP behaviour across API versions."""

import requests

import ft_common as ft

ITEMS = f"{ft.CATALOG}/api/catalog/items"


def get(path, **params):
    return requests.get(f"{ft.CATALOG}/api/catalog{path}", params=params, timeout=ft.TIMEOUT)


def test_catalog_list_items_v1_paginates(capture):
    response = get("/items", **{"api-version": "1.0", "pageSize": 3, "pageIndex": 1})
    capture(response.status_code, response.text)
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["pageIndex"] == 1
    assert body["pageSize"] == 3
    assert body["count"] >= 101
    assert len(body["data"]) == 3
    assert response.headers["api-supported-versions"] == "1.0, 2.0"


def test_catalog_list_items_v2_filters_by_type_and_brand(capture):
    response = get("/items", **{"api-version": "2.0", "type": 1, "brand": 1, "pageSize": 50})
    capture(response.status_code, response.text)
    assert response.status_code == 200, response.text
    data = response.json()["data"]
    assert data
    assert all(item["catalogTypeId"] == 1 and item["catalogBrandId"] == 1 for item in data)
    assert response.json()["count"] == len(data)


def test_catalog_rejects_missing_and_unknown_api_version(capture):
    missing = get("/items")
    unknown = get("/items", **{"api-version": "3.0"})
    capture(missing.status_code, {"missing": missing.text, "unknown_status": unknown.status_code, "unknown": unknown.text})
    assert missing.status_code == 400, missing.text
    assert unknown.status_code == 400, unknown.text


def test_catalog_lookup_by_id_name_and_batch(capture):
    one = get("/items/1", **{"api-version": "2.0"})
    batch = requests.get(f"{ITEMS}/by", params=[("api-version", "1.0"), ("ids", 1), ("ids", 2)], timeout=ft.TIMEOUT)
    name = one.json()["name"]
    by_name = get(f"/items/by/{name}", **{"api-version": "1.0"})
    capture(one.status_code, {"item": one.text, "batch_status": batch.status_code, "batch_ids": [i["id"] for i in batch.json()],
                              "by_name_status": by_name.status_code, "by_name_count": by_name.json()["count"]})
    assert one.status_code == batch.status_code == by_name.status_code == 200
    assert one.json()["id"] == 1
    assert sorted(i["id"] for i in batch.json()) == [1, 2]
    assert name in [i["name"] for i in by_name.json()["data"]]


def test_catalog_item_picture_is_served(capture):
    response = get("/items/1/pic", **{"api-version": "1.0"})
    capture(response.status_code, f"content-type={response.headers.get('content-type')} bytes={len(response.content)}")
    assert response.status_code == 200
    assert response.headers["content-type"] == "image/webp"
    assert response.content[:4] == b"RIFF" and response.content[8:12] == b"WEBP"


def test_catalog_types_brands_and_facets(capture):
    types = get("/catalogtypes", **{"api-version": "1.0"})
    brands = get("/catalogbrands", **{"api-version": "2.0"})
    facets = get("/items/facets", **{"api-version": "1.0", "type": 1})
    capture(facets.status_code, {"facets": facets.text, "types_status": types.status_code, "types": len(types.json()),
                                 "brands_status": brands.status_code, "brands": len(brands.json())})
    assert types.status_code == brands.status_code == facets.status_code == 200
    assert len(types.json()) == 8
    assert len(brands.json()) == 13
    assert facets.json()


def test_catalog_semantic_relevance_falls_back_without_ai(capture):
    name = get("/items/1", **{"api-version": "1.0"}).json()["name"]
    first_word = name.split()[0]
    v2 = get("/items/withsemanticrelevance", **{"api-version": "2.0", "text": first_word})
    v1 = get(f"/items/withsemanticrelevance/{first_word}", **{"api-version": "1.0"})
    capture(v2.status_code, {"v2": v2.text, "v1_status": v1.status_code, "v1_count": v1.json()["count"]})
    assert v1.status_code == v2.status_code == 200
    assert name in [i["name"] for i in v2.json()["data"]]
    assert v1.json()["count"] == v2.json()["count"]


def test_catalog_item_id_zero_is_400_and_unknown_is_404(capture):
    zero = get("/items/0", **{"api-version": "1.0"})
    unknown = get("/items/999999999", **{"api-version": "1.0"})
    capture(unknown.status_code, {"zero_status": zero.status_code, "zero": zero.text, "unknown": unknown.text})
    assert zero.status_code == 400, zero.text
    assert unknown.status_code == 404


def test_catalog_create_item_rejects_malformed_json(capture):
    response = requests.post(ITEMS, params={"api-version": "1.0"}, data="{not json",
                             headers={"Content-Type": "application/json"}, timeout=ft.TIMEOUT)
    capture(response.status_code, response.text, "{not json")
    assert response.status_code == 400, response.text


def test_catalog_create_update_price_and_delete_item(capture):
    item = ft.new_catalog_item("crud")
    try:
        created = ft.create_item(item)
        assert created.status_code == 201, created.text
        assert created.headers["location"] == f"/api/catalog/items/{item['id']}"

        fetched = ft.get_item(item["id"])
        assert fetched.status_code == 200 and fetched.json()["name"] == item["name"]

        # A price change goes through the integration event log and RabbitMQ.
        updated = dict(item, price=99.25, description="updated by functional test")
        put = requests.put(f"{ITEMS}/{item['id']}", params={"api-version": "2.0"}, json=updated, timeout=ft.TIMEOUT)
        assert put.status_code == 201, put.text
        after = ft.get_item(item["id"])
        assert after.json()["price"] == 99.25
        assert after.json()["description"] == "updated by functional test"

        deleted = ft.delete_item(item["id"])
        gone = ft.get_item(item["id"])
        capture(created.status_code, {"location": created.headers["location"], "put_status": put.status_code,
                                      "after_update": after.text, "delete_status": deleted.status_code,
                                      "get_after_delete_status": gone.status_code}, item)
        assert deleted.status_code == 204
        assert gone.status_code == 404
    finally:
        ft.delete_item(item["id"])
