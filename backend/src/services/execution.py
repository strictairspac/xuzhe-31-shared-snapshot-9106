import logging

from src.database import engine
from src.domain.engine import open_order
from src.domain.inputs import Payload
from src.encoding import canonical
from src.repositories.orders import create_order
from src.repositories.runs import claim_next, finish


logger = logging.getLogger(__name__)


def execute_next() -> bool:
    claimed = claim_next()
    if claimed is None:
        return False
    run_id, claim, actor, payload = claimed
    try:
        opened = open_order(Payload.model_validate(payload), engine)
        order = create_order(run_id, actor, opened)
        evidence = {
            "order_id": order["id"],
            "first_book": order["first_book"],
            "second_book": order["second_book"],
            "current_read": order["current_read"],
        }
        canonical(evidence)
    except Exception:
        logger.exception("Domain calculation failed for run %s", run_id)
        finish(run_id, claim, actor, error="Business calculation failed. See worker logs.")
    else:
        if not finish(run_id, claim, actor, evidence=evidence):
            logger.warning("Ignoring result for expired claim on %s", run_id)
    return True
