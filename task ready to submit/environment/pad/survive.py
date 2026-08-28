from pad.hot import hot_minutes
from pad.weather import weather_at


def coat_survives(coat_end: int, taxi: int, fluid: str, mix_pct: int, regimes):
    w = weather_at(regimes, coat_end)
    hot0 = hot_minutes(fluid, mix_pct, w["oat_c"], w["precip"])
    ok = hot0 > 0 and hot0 >= taxi
    return ok, hot0
