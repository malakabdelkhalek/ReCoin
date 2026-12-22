"""
US18: volumes expected in the next months, one Prophet model per material.

Honest by construction: before forecasting the future, the model is tested on past months it
has not seen, against a simple guess (the average of the three months before). For each material
the method that was closer is used, and its average error is shown next to the forecast.
"""
import logging

import numpy as np
import pandas as pd
from django.db import connection
from sqlalchemy import text

from .etl import warehouse_engine

MONTHS = 3            # how far we look ahead, after the current month
MIN_DAYS = 180        # less history than this: no forecast at all
WINDOWS = 4           # tests: the last 4 x 3 months
SAMPLES = 500


def daily_series():
    """{material_id: daily quantities}, days without any collection included as 0."""
    with connection.cursor() as cursor:
        cursor.execute("""SELECT f.material_id, d.day, SUM(f.quantity)::float
                          FROM warehouse.fact_collection f JOIN warehouse.dim_date d USING (date_id)
                          GROUP BY 1, 2 ORDER BY 1, 2""")
        rows = pd.DataFrame(cursor.fetchall(), columns=["material_id", "ds", "y"])
    rows["ds"] = pd.to_datetime(rows["ds"])
    if rows.empty:
        return {}
    last = rows["ds"].max()
    return {
        int(key): group.set_index("ds")["y"].reindex(pd.date_range(group["ds"].min(), last), fill_value=0)
        for key, group in rows.groupby("material_id")
    }


def predict(series, start, months):
    """Expected, low and high total of each month (80% of the simulated futures fall in between)."""
    from prophet import Prophet  # slow import: only when a forecast is really computed
    for name in ("cmdstanpy", "prophet", "prophet.plot"):
        logging.getLogger(name).setLevel(logging.ERROR)

    model = Prophet(yearly_seasonality=6 if len(series) >= 730 else False, weekly_seasonality=True,
                    daily_seasonality=False, interval_width=0.8, uncertainty_samples=SAMPLES)
    model.fit(pd.DataFrame({"ds": series.index, "y": series.values}), seed=1)
    np.random.seed(1)  # the same data always gives the same range
    days = pd.date_range(start, start + pd.DateOffset(months=months) - pd.Timedelta(days=1))
    future = pd.DataFrame({"ds": days})
    period = days.to_period("M").to_timestamp()
    expected = model.predict(future)["yhat"].groupby(period).sum()
    futures = pd.DataFrame(model.predictive_samples(future)["yhat"]).groupby(period).sum()
    return pd.DataFrame({"expected": expected, "low": futures.quantile(0.1, axis=1),
                         "high": futures.quantile(0.9, axis=1)}).clip(lower=0)


def mean_error(guess, real):
    real, guess = real.astype(float), guess.astype(float)
    return float((guess - real).abs().sum() / real.sum() * 100) if real.sum() else None


def simple_guess(past, months):
    """The average of the last three months, repeated."""
    split = past.index.max() + pd.Timedelta(days=1)
    average = past[past.index >= split - pd.DateOffset(months=3)].resample("MS").sum().mean()
    return pd.Series(average, index=pd.date_range(split, periods=months, freq="MS"))


def forecast_material(series, today):
    this_month = pd.Timestamp(today).to_period("M").to_timestamp()
    full = series[series.index < this_month]  # finished months only
    if len(full) < MIN_DAYS:
        return None, None
    # Test: go back 3, 6, 9 and 12 months, forecast from there, compare with what happened
    errors = []
    for window in range(1, WINDOWS + 1):
        split = this_month - pd.DateOffset(months=MONTHS * window)
        past = full[full.index < split]
        if len(past) < MIN_DAYS:
            break
        real = full[(full.index >= split) & (full.index < split + pd.DateOffset(months=MONTHS))].resample("MS").sum()
        pair = (mean_error(predict(past, split, MONTHS)["expected"], real), mean_error(simple_guess(past, MONTHS), real))
        if None not in pair:
            errors.append(pair)
    prophet, simple = (sum(e) / len(errors) for e in zip(*errors)) if errors else (None, None)
    test = {"prophet_error_pct": prophet, "simple_error_pct": simple, "error_pct": prophet,
            "method": "prophet", "days": len(full)}
    if errors and simple < prophet:
        guess = simple_guess(full, MONTHS + 1)
        spread = guess * simple / 100 * 1.6  # 80% of the results, for errors that follow a bell curve
        test.update(method="average", error_pct=simple)
        return pd.DataFrame({"expected": guess, "low": (guess - spread).clip(lower=0), "high": guess + spread}), test
    return predict(full, this_month, MONTHS + 1), test


def run_forecasts(today):
    months, tests = [], []
    for material_id, series in daily_series().items():
        result, test = forecast_material(series, today)
        if result is None:
            continue
        months += [{"material_id": material_id, "month": m, **row} for m, row in result.to_dict("index").items()]
        tests.append({"material_id": material_id, **test})
    with warehouse_engine().begin() as db:
        db.execute(text("LOCK TABLE warehouse.forecast IN SHARE ROW EXCLUSIVE MODE"))
        for name, rows in (("forecast", months), ("forecast_test", tests)):
            db.execute(text(f"DELETE FROM warehouse.{name}"))
            if rows:
                pd.DataFrame(rows).to_sql(name, db, schema="warehouse", if_exists="append", index=False)
    return len(tests)
