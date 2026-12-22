"""Reads the warehouse for the dashboard (US17) and the forecasts (US18)."""
from datetime import date

from django.db import connection


def query(sql, params=()):
    with connection.cursor() as cursor:
        cursor.execute(sql, params)
        names = [c[0] for c in cursor.description]
        return [dict(zip(names, row)) for row in cursor.fetchall()]


def month_start(day, back=0):
    index = day.year * 12 + day.month - 1 - back
    return date(index // 12, index % 12 + 1, 1)


def filters(first=None, before=None, area=None, material=None):
    parts, params = ["TRUE"], []
    for condition, value in (("month >= %s", first), ("month < %s", before), ("area = %s", area), ("material = %s", material)):
        if value:
            parts.append(condition)
            params.append(value)
    return " AND ".join(parts), params


SUMS = "COALESCE(SUM(kg), 0) AS kg, COALESCE(SUM(co2_kg), 0) AS co2_kg, COUNT(*) AS lines"


def impact(today, months=None, area=None, material=None):
    """months: the current month and the ones before it; None is everything."""
    first = month_start(today, months - 1) if months else None
    where, params = filters(first, None, area, material)

    def grouped(columns, order):
        return query(f"SELECT {columns}, {SUMS}, SUM(quantity) AS quantity FROM warehouse.v_collection "
                     f"WHERE {where} GROUP BY {columns} ORDER BY {order}", params)

    total = query(f"SELECT {SUMS} FROM warehouse.v_collection WHERE {where}", params)[0]
    by_month = {row["month"]: row for row in grouped("month", "month")}
    if by_month:  # months without anything are shown as 0, not skipped
        start, filled = first or min(by_month), []
        for back in range((today.year - start.year) * 12 + today.month - start.month, -1, -1):
            month = month_start(today, back)
            row = by_month.get(month, {"kg": 0, "co2_kg": 0, "lines": 0})
            filled.append({"month": month, "kg": row["kg"], "co2_kg": row["co2_kg"], "lines": row["lines"]})
        by_month = filled
    run = query("SELECT finished_at FROM warehouse.etl_run ORDER BY id DESC LIMIT 1")
    return {
        "total": total, "by_month": by_month or [],
        "by_material": grouped("material, unit", "kg DESC, material"),
        "by_area": grouped("area", "kg DESC, area"),
        "areas": [r["area"] for r in query("SELECT DISTINCT area FROM warehouse.v_collection ORDER BY 1")],
        "materials": query("SELECT name, unit, kg_per_unit, co2_per_kg, source FROM warehouse.dim_material ORDER BY material_id"),
        "simulated": query("SELECT EXISTS (SELECT 1 FROM warehouse.fact_collection WHERE simulated) AS yes")[0]["yes"],
        "updated_at": run[0]["finished_at"] if run else None,
    }


def forecasts(today, factory):
    this_month = month_start(today)
    history = query("""SELECT material, month, SUM(quantity) AS quantity FROM warehouse.v_collection
                       WHERE month >= %s AND month < %s GROUP BY 1, 2 ORDER BY 1, 2""",
                    [month_start(today, 12), this_month])
    future = query("SELECT * FROM warehouse.v_forecast WHERE month >= %s ORDER BY material, month", [this_month])
    needs = query("""SELECT m.name AS material, SUM(n.quantity_per_month)::float AS quantity FROM lots_materialneed n
                     JOIN waste_material m ON m.id = n.material_id WHERE n.factory_id = %s AND n.is_active GROUP BY 1""",
                  [factory.pk])
    needs = {n["material"]: n["quantity"] for n in needs}
    result = []
    for m in query("SELECT name, unit FROM warehouse.dim_material ORDER BY material_id"):
        months = [f for f in future if f["material"] == m["name"]]
        result.append({
            "material": m["name"], "unit": m["unit"], "need": needs.get(m["name"]),
            "history": [{"month": h["month"], "quantity": h["quantity"]} for h in history if h["material"] == m["name"]],
            "forecast": [{k: f[k] for k in ("month", "expected", "low", "high")} for f in months],
            "error_pct": months[0]["error_pct"] if months else None,
            "method": months[0]["method"] if months else None,
        })
    return {"materials": result,
            "simulated": query("SELECT EXISTS (SELECT 1 FROM warehouse.fact_collection WHERE simulated) AS yes")[0]["yes"]}
