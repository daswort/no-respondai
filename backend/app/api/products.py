"""Products CRUD endpoints."""

from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel

from app.core.deps import get_current_business
from app.db import get_db

router = APIRouter()


class ProductCreate(BaseModel):
    name: str
    description: str = ""
    price: float | None = None
    category: str = ""


class ProductUpdate(BaseModel):
    name: str | None = None
    description: str | None = None
    price: float | None = None
    category: str | None = None
    is_active: bool | None = None


@router.get("")
async def list_products(business: dict = Depends(get_current_business)):
    """List all products for the business."""
    db = get_db()
    products_ref = (
        db.collection("businesses")
        .document(business["id"])
        .collection("products")
    )

    products = []
    async for doc in products_ref.stream():
        product = doc.to_dict()
        product["id"] = doc.id
        products.append(product)

    return {"products": products}


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_product(
    req: ProductCreate,
    business: dict = Depends(get_current_business),
):
    """Create a new product."""
    db = get_db()
    product_data = {
        **req.model_dump(),
        "is_active": True,
        "created_at": datetime.now(UTC),
    }

    doc_ref = (
        db.collection("businesses")
        .document(business["id"])
        .collection("products")
        .document()
    )
    await doc_ref.set(product_data)

    return {"id": doc_ref.id, **product_data}


@router.put("/{product_id}")
async def update_product(
    product_id: str,
    req: ProductUpdate,
    business: dict = Depends(get_current_business),
):
    """Update a product."""
    db = get_db()
    doc_ref = (
        db.collection("businesses")
        .document(business["id"])
        .collection("products")
        .document(product_id)
    )

    doc = await doc_ref.get()
    if not doc.exists:
        raise HTTPException(status_code=404, detail="Producto no encontrado")

    update_data = {k: v for k, v in req.model_dump().items() if v is not None}
    if update_data:
        await doc_ref.update(update_data)

    updated = await doc_ref.get()
    return {"id": product_id, **updated.to_dict()}


@router.delete("/{product_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_product(
    product_id: str,
    business: dict = Depends(get_current_business),
):
    """Delete a product."""
    db = get_db()
    doc_ref = (
        db.collection("businesses")
        .document(business["id"])
        .collection("products")
        .document(product_id)
    )
    await doc_ref.delete()
