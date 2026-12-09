from server.app import create_app


def test_http_contract():
    c = create_app().test_client()
    sid = c.post("/api/sessions", json={"cliente": "Ana"}).json["id"]
    h = {"X-Session-ID": sid}
    assert c.get("/api/cart").status_code == 400
    assert c.post("/api/cart/items", headers=h, json={"produto":"x","quantidade":True}).status_code == 400
    assert c.post("/api/cart/items", headers=h, json={"produto":"x","quantidade":2}).json["carrinho"] == {"x":2}
    assert c.delete("/api/cart/items", headers=h, json={"produto":"x","quantidade":1}).json["carrinho"] == {"x":1}
    assert c.get("/api/cart", headers={"X-Session-ID":"00000000-0000-0000-0000-000000000000"}).status_code == 404
