from sqlalchemy import Engine

from .catalog import apply_corrections, bridge_table, read_book
from .checks import verify_consistency
from .inputs import Payload
from .snapshots import export_snapshot, imported_books


def open_order(payload: Payload, db: Engine):
    second_book = sorted({row.point for row in payload.baseline} - set(payload.first_book))
    with bridge_table(db, payload.baseline) as table:
        with db.connect().execution_options(isolation_level="REPEATABLE READ") as publisher, publisher.begin():
            snapshot = export_snapshot(publisher)
            apply_corrections(db, table, payload.corrections, payload.remove)
            first, second = imported_books(db, table, snapshot, payload.first_book, second_book)
        with db.connect() as live_reader:
            live = read_book(live_reader, table)
    verify_consistency(payload.baseline, payload.corrections, payload.remove, first, second, live)
    return {"first_book": first, "second_book": second, "current_read": live}
