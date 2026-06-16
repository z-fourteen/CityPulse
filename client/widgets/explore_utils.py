def normalize_heat_percent(score, max_score):
    try:
        score_value = float(score or 0)
    except (TypeError, ValueError):
        score_value = 0.0
    try:
        max_score_value = float(max_score or 0)
    except (TypeError, ValueError):
        max_score_value = 0.0
    if max_score_value <= 0:
        return 0
    return round(score_value / max_score_value * 100)
