from typing import Any

from app.schemas import VitalsIn


def interpret_vitals(vitals: VitalsIn) -> dict[str, Any]:
    # rule-based flags + shock index for agent1
    hr = vitals.heart_rate
    sbp = vitals.sbp
    dbp = vitals.dbp
    spo2 = vitals.spo2
    temp_c = vitals.temp_c
    rr = vitals.rr

    shock_index: float | None = None
    if hr and sbp and sbp > 0:  # classic hr/sbp ratio
        shock_index = round(hr / sbp, 3)

    flags: list[str] = []
    if shock_index is not None and shock_index >= 0.9:
        flags.append("elevated_shock_index")
    if sbp is not None and sbp < 90:
        flags.append("hypotension_sbp_lt_90")
    if spo2 is not None and spo2 < 92:
        flags.append("hypoxemia_spo2_lt_92")
    if rr is not None and rr >= 22:
        flags.append("tachypnea_rr_ge_22")
    if temp_c is not None and (temp_c >= 38.3 or temp_c < 36.0):
        flags.append("fever_or_hypothermia")
    if hr is not None and hr >= 120:
        flags.append("tachycardia_hr_ge_120")

    risk_tier = "low"
    if len(flags) >= 3 or (shock_index is not None and shock_index >= 1.0):
        risk_tier = "high"
    elif len(flags) >= 1 or (shock_index is not None and shock_index >= 0.7):
        risk_tier = "moderate"

    return {
        "shock_index": shock_index,
        "flags": flags,
        "risk_tier": risk_tier,
        "raw": vitals.model_dump(),
    }
