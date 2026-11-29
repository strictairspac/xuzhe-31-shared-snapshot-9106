def to_catalog(rows):
    return {row["point"]: row for row in rows}


def verify_consistency(baseline, changes, removed, first, second, live):
    before = to_catalog([row.model_dump() for row in baseline])
    left, right = to_catalog(first), to_catalog(second)
    assert not left.keys() & right.keys()
    assert (left | right) == before
    expected = before | to_catalog([row.model_dump() for row in changes])
    for code in removed:
        del expected[code]
    assert to_catalog(live) == expected


def reconcile(snapshot_rows, live_rows):
    before = to_catalog(snapshot_rows)
    current = to_catalog(live_rows)
    return {
        "load_outliers": sorted(code for code, row in before.items() if row["load_kg"] > row["limit_kg"]),
        "new_points": sorted(current.keys() - before.keys()),
        "withdrawn_points": sorted(before.keys() - current.keys()),
        "updated_points": sorted(code for code in before.keys() & current.keys() if before[code] != current[code]),
    }
