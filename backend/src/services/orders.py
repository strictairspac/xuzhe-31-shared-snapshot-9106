from src.domain.checks import reconcile
from src.repositories import orders as store


def confirm_book(order_id: str, book: str, actor: str):
    order = store.get_order(order_id)
    if order is None:
        return None
    result = reconcile(order["first_book"] + order["second_book"], order["current_read"])
    return store.confirm_book(order_id, book, actor, result)
