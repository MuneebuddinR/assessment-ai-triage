from typing import Any

# tiny fake interaction list for the demo
SEVERE_PAIRS: set[tuple[str, str]] = {
    tuple(sorted(("warfarin", "aspirin"))),
    tuple(sorted(("warfarin", "ibuprofen"))),
    tuple(sorted(("methotrexate", "trimethoprim"))),
    tuple(sorted(("linezolid", "ssri"))),
    tuple(sorted(("maoi", "ssri"))),
}


def _norm(m: str) -> str:
    return m.strip().lower()


def check_drug_interactions(medications: list[str]) -> dict[str, Any]:
    meds = [_norm(m) for m in medications if m and m.strip()]
    issues: list[dict[str, str]] = []
    for i, a in enumerate(meds):
        for b in meds[i + 1 :]:
            pair = tuple(sorted((a, b)))
            if pair in SEVERE_PAIRS:
                issues.append({"drug_a": a, "drug_b": b, "severity": "major_demo_flag"})
    return {
        "medications_checked": meds,
        "interaction_flags": issues,
        "source": "local_demo_pair_list",
    }
