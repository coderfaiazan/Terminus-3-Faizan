import tomllib


WASH_MIN = {"RJ": 8, "NB": 12, "WB": 18}
COAT_MIN = {"RJ": 6, "NB": 9, "WB": 14}
LITERS_I = {"RJ": 35, "NB": 60, "WB": 110}
LITERS_IV = {"RJ": 25, "NB": 45, "WB": 80}


def parse_pads(text: str) -> dict:
    data = tomllib.loads(text)
    lots = {}
    for name, val in data.get("lot", {}).items():
        lots[name] = {
            "name": name,
            "fluid": val["fluid"],
            "mix_pct": int(val["mix_pct"]),
            "liters": int(val["liters"]),
        }
    deliveries = []
    for row in data.get("delivery", []):
        deliveries.append(
            {
                "lot": row["lot"],
                "at_min": int(row["at_min"]),
                "liters": int(row["liters"]),
            }
        )
    deliveries.sort(key=lambda d: (d["at_min"], d["lot"]))
    for row in deliveries:
        lots[row["lot"]]["liters"] += row["liters"]
    closures = []
    for row in data.get("closure", []):
        closures.append(
            {
                "bay": int(row["bay"]),
                "from_min": int(row["from_min"]),
                "to_min": int(row["to_min"]),
            }
        )
    return {
        "bays": int(data["bays"]),
        "flush_min": int(data["flush_min"]),
        "flush_liters": int(data["flush_liters"]),
        "lots": lots,
        "deliveries": deliveries,
        "closures": closures,
    }


def pick_lot(lots: dict, fluid: str, need: int):
    candidates = [lot for lot in lots.values() if lot["fluid"] == fluid]
    if not candidates:
        return None
    return sorted(candidates, key=lambda lot: lot["name"])[0]
