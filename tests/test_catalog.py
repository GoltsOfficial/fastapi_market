from app.models import Category, Product


def test_list_categories_empty(client):
    res = client.get("/categories")
    assert res.status_code == 200
    assert res.json() == []


def test_catalog_with_product(client, db_session):
    cat = Category(name="Ноутбуки", slug="notebooks")
    db_session.add(cat)
    db_session.commit()
    db_session.refresh(cat)

    product = Product(
        category_id=cat.id,
        name="ThinkPad",
        description="Work laptop",
        price=100000_00,  # копейки
        quantity=5,
        discount_percent=10,
        image_url="",
    )
    db_session.add(product)
    db_session.commit()

    res = client.get("/categories")
    assert res.status_code == 200
    assert len(res.json()) == 1
    assert res.json()[0]["slug"] == "notebooks"

    res = client.get("/categories/notebooks/products")
    assert res.status_code == 200
    items = res.json()
    assert len(items) == 1
    assert items[0]["name"] == "ThinkPad"
    assert items[0]["discount_percent"] == 10
    assert items[0]["final_price"] == 90000_00

    res = client.get(f"/products/{items[0]['id']}")
    assert res.status_code == 200
    assert res.json()["name"] == "ThinkPad"


def test_search_products(client, db_session):
    cat = Category(name="Телефоны", slug="phones")
    db_session.add(cat)
    db_session.commit()
    db_session.refresh(cat)
    db_session.add(
        Product(
            category_id=cat.id,
            name="iPhone 15",
            price=80000_00,
            quantity=2,
        )
    )
    db_session.commit()

    res = client.get("/products", params={"q": "iphone"})
    assert res.status_code == 200
    assert any("iPhone" in p["name"] for p in res.json())
