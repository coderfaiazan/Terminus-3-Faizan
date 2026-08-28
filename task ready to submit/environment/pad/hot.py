TABLE_I = {
    "none": {"warm": 11, "mid": 8, "cold": 6},
    "frost": {"warm": 11, "mid": 8, "cold": 6},
    "snow_light": {"warm": 6, "mid": 4, "cold": 2},
    "snow_mod": {"warm": 3, "mid": 2, "cold": 0},
    "freezing_drizzle": {"warm": 4, "mid": 2, "cold": 0},
}
TABLE_IV = {
    "none": {"warm": 80, "mid": 45, "cold": 20},
    "frost": {"warm": 80, "mid": 45, "cold": 20},
    "snow_light": {"warm": 35, "mid": 20, "cold": 8},
    "snow_mod": {"warm": 15, "mid": 8, "cold": 0},
    "freezing_drizzle": {"warm": 20, "mid": 10, "cold": 0},
}


def oat_band(oat: float) -> str:
    if oat >= -3.0:
        return "warm"
    if oat >= -10.0:
        return "mid"
    return "cold"


def hot_minutes(fluid: str, mix_pct: int, oat: float, precip: str) -> int:
    band = oat_band(oat)
    table = TABLE_I if fluid == "I" else TABLE_IV
    if precip not in table:
        raise ValueError(f"unknown precip {precip}")
    value = table[precip][band]
    return int(value)
