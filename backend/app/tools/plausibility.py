from typing import Any


# cheap keyword check: dx themes vs workup strings
def check_workup_plausibility(
    diagnosis_keywords: list[str],
    workup: list[str],
) -> dict[str, Any]:
    dx = " ".join(diagnosis_keywords).lower()
    work = " ".join(workup).lower()
    expected: dict[str, list[str]] = {
        "cardiac": ["ekg", "troponin", "ecg"],
        "chest": ["ekg", "troponin", "cxr"],
        "stemi": ["ekg", "troponin"],
        "pe": ["d-dimer", "ctpa", "wells"],
        "sepsis": ["lactate", "blood culture", "cbc"],
        "stroke": ["ct head", "nihss", "glucose"],
        "gi bleed": ["hemoglobin", "cbc", "iv access"],
    }
    missing: list[str] = []
    matched_domains: list[str] = []
    for domain, keys in expected.items():
        if domain in dx:
            matched_domains.append(domain)
            for k in keys:
                if k not in work and k.replace(" ", "") not in work.replace(" ", ""):
                    missing.append(f"{domain}:{k}")
    ok = len(missing) == 0 or len(matched_domains) == 0
    return {
        "plausible": ok,
        "matched_domains": matched_domains,
        "possible_gaps": missing[:12],
    }
