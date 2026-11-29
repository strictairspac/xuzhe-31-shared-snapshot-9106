from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query

from src.constants import Book
from src.repositories.orders import get_order, list_orders
from src.security.access import Actor, actor, can_write
from src.services.orders import confirm_book


router = APIRouter(prefix="/api/orders", tags=["orders"])


@router.get("", dependencies=[Depends(actor)])
def index(limit: int = Query(20, ge=1, le=100), offset: int = Query(0, ge=0)):
    return {"items": list_orders(limit, offset), "limit": limit, "offset": offset}


def require_order(order_id: UUID):
    order = get_order(str(order_id))
    if order is None:
        raise HTTPException(404, "Joint order not found")
    return order


@router.get("/{order_id}", dependencies=[Depends(actor)])
def detail(order_id: UUID):
    return require_order(order_id)


@router.get("/{order_id}/books/{book}", dependencies=[Depends(actor)])
def fetch_book(order_id: UUID, book: Book):
    order = require_order(order_id)
    return {
        "order_id": order["id"], "book": book.value, "status": order["status"],
        "points": order[f"{book.value}_book"],
    }


@router.post("/{order_id}/books/{book}/confirm")
def confirm(order_id: UUID, book: Book, current: Actor = Depends(can_write)):
    order = confirm_book(str(order_id), book.value, current.email)
    if order is None:
        raise HTTPException(404, "Joint order not found")
    return order
