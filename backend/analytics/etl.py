"""
ETL: copies the verified collections of the application into the data warehouse.

Extract    verified quantities of citizens and businesses (never a name or a user id)
Transform  area, weight in kg, CO2 avoided
Load       star schema "warehouse", replaced in one transaction: readers never see half of it
"""
import pandas as pd
from django.db import connection
from sqlalchemy import URL, create_engine, text
from sqlalchemy.pool import NullPool

from .areas import AREAS, OTHER, UNKNOWN, area_of
from .factors import ensure_factors

SIMULATED = "sim_"  # user names created by "manage.py simulate_data"

EXTRACT = """
SELECT (c.created_at AT TIME ZONE 'Africa/Tunis')::date AS day, d.material_id, 'citizen' AS source,
       i.verified_quantity AS quantity,
       ST_X(COALESCE(p.location, o.location)) AS lng, ST_Y(COALESCE(p.location, o.location)) AS lat,
       COALESCE(NULLIF(p.address, ''), u.address) AS address,
       u.username LIKE 'sim\\_%%' AS simulated, u.id AS person, c.collector_id AS collector
FROM pickups_collectionitem i
JOIN pickups_collection c ON c.id = i.collection_id
JOIN waste_declaration d ON d.id = i.declaration_id
JOIN users_user u ON u.id = c.citizen_id
LEFT JOIN pickups_pickuprequest p ON p.id = c.pickup_id
LEFT JOIN locations_dropoffpoint o ON o.id = c.dropoff_point_id
UNION ALL
SELECT (p.completed_at AT TIME ZONE 'Africa/Tunis')::date, i.material_id, 'business', i.quantity,
       ST_X(COALESCE(p.location, b.location)), ST_Y(COALESCE(p.location, b.location)), p.address,
       u.username LIKE 'sim\\_%%', u.id, p.collector_id
FROM business_businesspickupitem i
JOIN business_businesspickup p ON p.id = i.pickup_id AND p.status = 'completed' AND p.completed_at IS NOT NULL
JOIN users_user u ON u.id = p.business_id
LEFT JOIN business_businessprofile b ON b.user_id = u.id
"""
COLUMNS = ["day", "material_id", "source", "quantity", "lng", "lat", "address", "simulated", "person", "collector"]


def warehouse_engine():
    c = connection.settings_dict
    return create_engine(URL.create(
        "postgresql+psycopg2", username=c["USER"] or None, password=c["PASSWORD"] or None,
        host=c["HOST"] or None, port=int(c["PORT"]) if c["PORT"] else None, database=c["NAME"],
    ), poolclass=NullPool)


def extract(people=False):
    """people: also who gave and who collected, for the rankings. The warehouse never receives it."""
    with connection.cursor() as cursor:
        cursor.execute(EXTRACT, [])
        lines = pd.DataFrame(cursor.fetchall(), columns=COLUMNS)
        cursor.execute("""SELECT m.id, m.name, m.unit, f.kg_per_unit, f.co2_per_kg, f.source
                          FROM waste_material m JOIN analytics_materialimpact f ON f.material_id = m.id ORDER BY m.id""")
        materials = pd.DataFrame(cursor.fetchall(),
                                 columns=["material_id", "name", "unit", "kg_per_unit", "co2_per_kg", "source"])
    if not people:
        lines = lines.drop(columns=["person", "collector"])
    lines["day"] = pd.to_datetime(lines["day"])
    for column in ("quantity", "lng", "lat"):
        lines[column] = pd.to_numeric(lines[column])
    for column in ("kg_per_unit", "co2_per_kg"):
        materials[column] = pd.to_numeric(materials[column])
    return lines, materials


def transform(lines, materials):
    areas = pd.DataFrame([(i + 1, name) for i, name in enumerate([a[0] for a in AREAS] + [OTHER, UNKNOWN])],
                         columns=["area_id", "name"])
    keys = dict(zip(areas["name"], areas["area_id"]))
    facts = lines.copy()
    facts["area_id"] = [keys[area_of(*row)] for row in zip(facts["lng"], facts["lat"], facts["address"])]
    facts = facts.merge(materials[["material_id", "kg_per_unit", "co2_per_kg"]], on="material_id", how="left")
    facts["kg"] = facts["quantity"] * facts["kg_per_unit"]      # empty when the weight is unknown
    facts["co2_kg"] = facts["kg"] * facts["co2_per_kg"]         # empty when there is no factor
    facts["day"] = pd.to_datetime(facts["day"])
    facts["date_id"] = facts["day"].dt.strftime("%Y%m%d").astype(int) if len(facts) else pd.Series(dtype=int)

    days = pd.DataFrame({"day": pd.date_range(facts["day"].min(), facts["day"].max())} if len(facts)
                        else {"day": pd.to_datetime([])})
    days["date_id"] = days["day"].dt.strftime("%Y%m%d").astype(int) if len(days) else pd.Series(dtype=int)
    days["month"] = days["day"].dt.to_period("M").dt.start_time
    days["year"] = days["day"].dt.year
    facts = facts[["date_id", "area_id", "material_id", "source", "simulated", "quantity", "kg", "co2_kg"]]
    return days[["date_id", "day", "month", "year"]], areas, materials, facts


def load(days, areas, materials, facts):
    engine = warehouse_engine()
    with engine.begin() as db:
        # One ETL at a time: a second one waits here, then replaces the same data
        db.execute(text("LOCK TABLE warehouse.fact_collection IN SHARE ROW EXCLUSIVE MODE"))
        for table in ("fact_collection", "dim_date", "dim_area", "dim_material"):
            db.execute(text(f"DELETE FROM warehouse.{table}"))
        for table, frame in (("dim_date", days), ("dim_area", areas), ("dim_material", materials),
                             ("fact_collection", facts)):
            frame.to_sql(table, db, schema="warehouse", if_exists="append", index=False,
                         method="multi", chunksize=2000)
        db.execute(text("INSERT INTO warehouse.etl_run (finished_at, rows) VALUES (now(), :n)"), {"n": len(facts)})


def run_etl():
    ensure_factors()
    tables = transform(*extract())
    load(*tables)
    return len(tables[3])
