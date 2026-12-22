from django.db import migrations

# Star schema: one fact table (one verified line) and three dimensions. No personal data.
# The views at the end are ready to be opened in Power BI.
CREATE = """
CREATE SCHEMA IF NOT EXISTS warehouse;
CREATE TABLE warehouse.dim_date (date_id integer PRIMARY KEY, day date NOT NULL UNIQUE, month date NOT NULL, year integer NOT NULL);
CREATE TABLE warehouse.dim_area (area_id integer PRIMARY KEY, name varchar(100) NOT NULL UNIQUE);
CREATE TABLE warehouse.dim_material (material_id bigint PRIMARY KEY, name varchar(100) NOT NULL, unit varchar(20) NOT NULL,
    kg_per_unit double precision, co2_per_kg double precision, source varchar(300));
CREATE TABLE warehouse.fact_collection (
    date_id integer NOT NULL REFERENCES warehouse.dim_date DEFERRABLE INITIALLY DEFERRED,
    area_id integer NOT NULL REFERENCES warehouse.dim_area DEFERRABLE INITIALLY DEFERRED,
    material_id bigint NOT NULL REFERENCES warehouse.dim_material DEFERRABLE INITIALLY DEFERRED,
    source varchar(10) NOT NULL, simulated boolean NOT NULL,
    quantity double precision NOT NULL, kg double precision, co2_kg double precision);
CREATE INDEX fact_collection_date ON warehouse.fact_collection (date_id);
CREATE TABLE warehouse.etl_run (id serial PRIMARY KEY, finished_at timestamptz NOT NULL, rows integer NOT NULL);
CREATE TABLE warehouse.forecast (material_id bigint NOT NULL, month date NOT NULL, expected double precision NOT NULL,
    low double precision NOT NULL, high double precision NOT NULL, PRIMARY KEY (material_id, month));
CREATE TABLE warehouse.forecast_test (material_id bigint PRIMARY KEY, method varchar(10) NOT NULL, error_pct double precision,
    prophet_error_pct double precision, simple_error_pct double precision, days integer NOT NULL);

CREATE VIEW warehouse.v_collection AS
    SELECT d.day, d.month, d.year, a.name AS area, m.name AS material, m.unit, f.source, f.simulated, f.quantity, f.kg, f.co2_kg
    FROM warehouse.fact_collection f JOIN warehouse.dim_date d USING (date_id)
    JOIN warehouse.dim_area a USING (area_id) JOIN warehouse.dim_material m USING (material_id);
CREATE VIEW warehouse.v_monthly_impact AS
    SELECT month, area, material, unit, source, simulated, count(*) AS lines, sum(quantity) AS quantity, sum(kg) AS kg, sum(co2_kg) AS co2_kg
    FROM warehouse.v_collection GROUP BY 1, 2, 3, 4, 5, 6;
CREATE VIEW warehouse.v_forecast AS
    SELECT p.month, m.name AS material, m.unit, p.expected, p.low, p.high, t.method, t.error_pct
    FROM warehouse.forecast p JOIN warehouse.dim_material m USING (material_id) LEFT JOIN warehouse.forecast_test t USING (material_id);
"""


class Migration(migrations.Migration):
    dependencies = [("analytics", "0001_initial")]
    operations = [migrations.RunSQL(CREATE, "DROP SCHEMA warehouse CASCADE")]
