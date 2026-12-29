"""Basket.API gRPC behaviour. Client stubs are generated from the repository's basket.proto."""

import pytest

import ft_common as ft

grpc = pytest.importorskip("grpc")


@pytest.fixture(scope="module")
def stubs():
    return ft.basket_stubs()


def test_basket_update_get_delete_round_trip(stubs, bob, capture):
    pb, stub = stubs
    request = pb.UpdateBasketRequest(items=[pb.BasketItem(product_id=1, quantity=2), pb.BasketItem(product_id=7, quantity=1)])
    updated = stub.UpdateBasket(request, metadata=ft.grpc_auth(bob), timeout=ft.TIMEOUT)
    loaded = stub.GetBasket(pb.GetBasketRequest(), metadata=ft.grpc_auth(bob), timeout=ft.TIMEOUT)
    stub.DeleteBasket(pb.DeleteBasketRequest(), metadata=ft.grpc_auth(bob), timeout=ft.TIMEOUT)
    empty = stub.GetBasket(pb.GetBasketRequest(), metadata=ft.grpc_auth(bob), timeout=ft.TIMEOUT)
    expected = [{"productId": 1, "quantity": 2}, {"productId": 7, "quantity": 1}]
    capture(0, {"updated": ft.basket_lines(updated), "loaded": ft.basket_lines(loaded), "after_delete": ft.basket_lines(empty)},
            {"items": expected})
    assert ft.basket_lines(updated) == expected
    assert ft.basket_lines(loaded) == expected
    assert ft.basket_lines(empty) == []


@pytest.mark.parametrize("method", ["UpdateBasket", "DeleteBasket"])
def test_basket_writes_require_authentication(stubs, capture, method):
    pb, stub = stubs
    request = (pb.UpdateBasketRequest(items=[pb.BasketItem(product_id=1, quantity=1)])
               if method == "UpdateBasket" else pb.DeleteBasketRequest())
    with pytest.raises(grpc.RpcError) as error:
        getattr(stub, method)(request, timeout=ft.TIMEOUT)
    capture(error.value.code().value[0], f"{error.value.code().name}: {error.value.details()}")
    assert error.value.code() == grpc.StatusCode.UNAUTHENTICATED
    assert error.value.details() == "The caller is not authenticated."


def test_basket_anonymous_get_is_empty(stubs, capture):
    pb, stub = stubs
    response = stub.GetBasket(pb.GetBasketRequest(), timeout=ft.TIMEOUT)
    capture(0, {"items": ft.basket_lines(response)})
    assert ft.basket_lines(response) == []
