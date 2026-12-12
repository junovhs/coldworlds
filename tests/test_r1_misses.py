from src.r1_misses import classify


def pk(period, sde=20.0, ok=True):
    return {"period_days": period, "sde": sde, "ok": ok}


def passes(p):
    return p["ok"]


def test_causes_in_order():
    planet = {"period": 34.2, "mes": 25.0, "transits": 30}
    assert classify(planet, [pk(34.25)], [], passes) == "recovered"
    assert classify({**planet, "transits": 2}, [pk(500.0)], [], passes) == "few_transits"
    assert classify({**planet, "mes": 6.0}, [pk(500.0)], [], passes) == "below_design_mes"
    assert classify(planet, [pk(34.2, ok=False)], [], passes) == "found_failed_rule"
    assert classify(planet, [pk(33.32)], [4.76], passes) == "inner_harmonics"      # 7 x 4.76 d
    assert classify(planet, [pk(68.4, ok=False)], [], passes) == "alias_found"
    assert classify(planet, [pk(558.0)], [], passes) == "search_lost"
