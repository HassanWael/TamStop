from __future__ import annotations


async def test_list_products_pagination(client, auth_headers, seed_products):
    resp = await client.get("/api/products?page=1&page_size=10", headers=auth_headers)
    assert resp.status_code == 200
    body = resp.json()
    assert body["total"] == 15
    assert body["page"] == 1
    assert body["page_size"] == 10
    assert len(body["items"]) == 10


async def test_list_products_second_page(client, auth_headers, seed_products):
    resp = await client.get("/api/products?page=2&page_size=10", headers=auth_headers)
    assert resp.status_code == 200
    assert len(resp.json()["items"]) == 5


async def test_list_products_filter_by_location(client, auth_headers, seed_products):
    resp = await client.get(
        "/api/products?location=JO&page=1&page_size=50", headers=auth_headers
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["total"] == 8  # odd ids 1..15 are JO
    assert all(item["location"] == "JO" for item in body["items"])


async def test_product_details(client, auth_headers, seed_products):
    resp = await client.get("/api/products/1", headers=auth_headers)
    assert resp.status_code == 200
    body = resp.json()
    assert body["id"] == 1
    assert body["title"] == "Product 1"


async def test_product_not_found(client, auth_headers):
    resp = await client.get("/api/products/9999", headers=auth_headers)
    assert resp.status_code == 404
