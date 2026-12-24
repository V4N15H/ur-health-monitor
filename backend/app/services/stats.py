"""Статистические расчёты: краткосрочный прогноз (план §2.4).

Линейный тренд методом наименьших квадратов по ряду v_current_fact;
качество оценивается RMSE на ретроспективе. Без внешних зависимостей.
"""
from __future__ import annotations


def linear_forecast(points: list[tuple[int, float]], ahead: int) -> dict | None:
    """points: [(год, значение)] по возрастанию года; ahead: 1..3."""
    n = len(points)
    if n < 3:
        return None
    x0 = points[0][0]
    xs = [p[0] - x0 for p in points]
    ys = [p[1] for p in points]
    sx, sxx, sy, sxy = sum(xs), sum(x * x for x in xs), sum(ys), sum(x * y for x, y in zip(xs, ys))
    denom = n * sxx - sx * sx
    if denom == 0:
        return None
    b = (n * sxy - sx * sy) / denom
    a = (sy - b * sx) / n
    rmse = (sum((y - (a + b * x)) ** 2 for x, y in zip(xs, ys)) / n) ** 0.5
    last = points[-1][0]
    return {
        "method": "linear_trend",
        "slope_per_year": round(b, 4),
        "rmse": round(rmse, 3),
        "forecast": [
            {"year": last + k, "value": round(a + b * (last + k - x0), 2)}
            for k in range(1, ahead + 1)
        ],
    }
