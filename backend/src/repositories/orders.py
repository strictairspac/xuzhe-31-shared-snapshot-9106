from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert as pg_insert

from src.constants import Action, OrderStatus
from src.database import engine
from src.encoding import new_id, now_ms
from src.models import confirmations, orders
from src.repositories.audit import record


def create_order(run_id: str, actor: str, opened: dict):
    row = {
        "id": new_id(), "run_id": run_id, "actor": actor, "status": OrderStatus.OPEN,
        "first_book": opened["first_book"], "second_book": opened["second_book"],
        "current_read": opened["current_read"], "created_at_ms": now_ms(),
    }
    with engine.begin() as connection:
        statement = pg_insert(orders).values(**row).on_conflict_do_nothing(
            index_elements=["run_id"],
        ).returning(orders.c.id)
        if connection.execute(statement).first() is not None:
            record(connection, actor, Action.ORDER_OPEN, row["id"])
        saved = connection.execute(select(orders).where(orders.c.run_id == run_id)).mappings().one()
        return dict(saved)


def get_order(order_id: str):
    with engine.connect() as connection:
        row = connection.execute(select(orders).where(orders.c.id == order_id)).mappings().first()
        if row is None:
            return None
        order = dict(row)
        signed = connection.execute(
            select(confirmations).where(confirmations.c.order_id == order_id)
            .order_by(confirmations.c.confirmed_at_ms, confirmations.c.book)
        ).mappings().all()
        order["confirmations"] = [dict(item) for item in signed]
        return order


def list_orders(limit: int, offset: int):
    columns = [
        column for column in orders.c
        if column.name not in {"first_book", "second_book", "current_read", "result"}
    ]
    query = select(*columns).order_by(orders.c.created_at_ms.desc(), orders.c.id.desc())
    with engine.connect() as connection:
        return [dict(row) for row in connection.execute(query.limit(limit).offset(offset)).mappings()]


def confirm_book(order_id: str, book: str, actor: str, result: dict):
    with engine.begin() as connection:
        locked = connection.execute(
            select(orders.c.id).where(orders.c.id == order_id).with_for_update()
        ).first()
        if locked is None:
            return None
        statement = pg_insert(confirmations).values(
            order_id=order_id, book=book, actor=actor, confirmed_at_ms=now_ms(),
        ).on_conflict_do_nothing().returning(confirmations.c.book)
        if connection.execute(statement).first() is not None:
            record(connection, actor, Action.ORDER_CONFIRM, order_id)
        total = connection.execute(
            select(func.count()).select_from(confirmations).where(confirmations.c.order_id == order_id)
        ).scalar_one()
        if total == 2:
            published = connection.execute(orders.update().where(
                orders.c.id == order_id, orders.c.status == OrderStatus.OPEN,
            ).values(
                status=OrderStatus.PUBLISHED, result=result, published_at_ms=now_ms(),
            ))
            if published.rowcount == 1:
                record(connection, actor, Action.ORDER_PUBLISH, order_id)
    return get_order(order_id)
