"""
US20: unusual declarations, for an admin to check.

An Isolation Forest (scikit-learn) learns what declarations normally look like. A pending
declaration becomes an alert only if the model finds it unusual AND we can say why in plain
words: an admin should never have to trust a bare score.
"""
import numpy as np
import pandas as pd
from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from notifications.services import notify
from pickups.models import PickupRequest
from waste.models import Declaration
from .models import DeclarationAlert

MIN_ROWS = 50        # below this the model has nothing to learn from
MIN_SAME = 10        # declarations needed to know the usual quantity of a material
TIMES_USUAL = 5      # "5 times the usual quantity"
MANY_IN_A_DAY = 8
OVERSTATED = 1.5     # declared 1.5 times what collectors really found, on average
MODEL_LIMIT = 0.5    # Isolation Forest: above 0.5 is more isolated than average


def build_features():
    rows = pd.DataFrame(Declaration.objects.order_by("created_at", "id").values_list(
        "id", "user_id", "user__role", "material_id", "quantity", "status", "created_at",
        "collection_item__verified_quantity",
    ), columns=["id", "user", "role", "material", "quantity", "status", "at", "found"])
    if rows.empty:
        return rows
    rows["quantity"] = rows["quantity"].astype(float)
    rows["found"] = pd.to_numeric(rows["found"]).astype(float)

    # Usual quantity: a café and a household are not compared with each other
    known = rows[rows["status"] != "rejected"].groupby(["role", "material"])["quantity"].agg(["median", "count"])
    rows = rows.join(known, on=["role", "material"])
    rows["times_usual"] = np.where(rows["count"] >= MIN_SAME, rows["quantity"] / rows["median"], 1.0)
    rows["times_usual"] = rows["times_usual"].fillna(1.0)

    rows["in_a_day"] = _count_last_day(rows)

    # What collectors found for this person before (the current line is excluded)
    checked = rows["status"].isin(["verified", "rejected"])
    rows["ratio"] = np.where(rows["status"] == "verified", rows["quantity"] / rows["found"].where(rows["found"] > 0), np.nan)
    rows["refused"] = np.where(checked, (rows["status"] == "rejected").astype(float), np.nan)
    people = rows.groupby("user")
    for name, column in (("overstated", "ratio"), ("refused_before", "refused")):
        total = people[column].cumsum().groupby(rows["user"]).shift()
        count = people[column].transform(lambda s: s.notna().cumsum().shift())
        rows[name] = (total.groupby(rows["user"]).ffill() / count.where(count >= 2))
    rows["overstated"] = rows["overstated"].fillna(1.0)
    rows["refused_before"] = rows["refused_before"].fillna(0.0)
    return rows


def _count_last_day(rows):
    counts = np.ones(len(rows), dtype=int)
    for index in rows.groupby("user").indices.values():
        times = np.array([t.timestamp() for t in rows["at"].iloc[index]])
        counts[index] = np.arange(1, len(index) + 1) - np.searchsorted(times, times - 24 * 3600, side="right")
    return counts


def reasons_for(row):
    found = []
    if row.times_usual >= TIMES_USUAL:
        found.append({"code": "quantity", "value": round(row.times_usual, 1)})
    if row.in_a_day >= MANY_IN_A_DAY:
        found.append({"code": "many", "value": int(row.in_a_day)})
    if row.overstated >= OVERSTATED:
        found.append({"code": "overstated", "value": round(row.overstated, 1)})
    if row.refused_before >= 0.5:
        found.append({"code": "refused", "value": round(row.refused_before * 100)})
    return found


def scan():
    """Check every pending declaration that no admin has looked at. Returns the number of open alerts."""
    rows = build_features()
    if len(rows) >= MIN_ROWS:
        from sklearn.ensemble import IsolationForest
        columns = np.column_stack([np.log(rows["times_usual"].clip(lower=0.01)), np.log(rows["in_a_day"]),
                                   np.log(rows["overstated"].clip(lower=0.01)), rows["refused_before"]])
        forest = IsolationForest(n_estimators=100, random_state=1).fit(columns)
        waiting = (rows["status"] == "pending").to_numpy()
        found = {}
        if waiting.any():
            scores = -forest.score_samples(columns[waiting])
            for row, score in zip(rows[waiting].itertuples(), scores):
                reasons = reasons_for(row)
                if reasons and score > MODEL_LIMIT:
                    found[row.id] = (float(score), reasons)
        reviewed = set(DeclarationAlert.objects.exclude(status="open").values_list("declaration_id", flat=True))
        for pk, (score, reasons) in found.items():
            if pk not in reviewed:
                DeclarationAlert.objects.update_or_create(
                    declaration_id=pk, defaults={"score": score, "reasons": reasons})
        # No longer unusual, or already collected in the meantime
        DeclarationAlert.objects.filter(status="open").exclude(declaration_id__in=found).delete()
    return DeclarationAlert.objects.filter(status="open").count()


@transaction.atomic
def review(alert_id, admin, reject):
    """The admin's decision. Rejecting refuses the declaration, so it can never give Coins."""
    alert = DeclarationAlert.objects.select_for_update().get(pk=alert_id)
    declaration = Declaration.objects.select_for_update().select_related("material", "user").get(pk=alert.declaration_id)
    if alert.status != "open":
        raise ValidationError({"detail": "This alert was already reviewed."})
    if reject:
        if declaration.status != "pending":
            raise ValidationError({"detail": "This waste was already collected."})
        declaration.status = "rejected"
        declaration.save(update_fields=["status"])
        notify(declaration.user, "pickup",
               f"Your declaration of {declaration.quantity} {declaration.material.unit} {declaration.material.name} "
               "was refused after a check. Declare it again with the right quantity.", "/declare")
        # A pickup with nothing left to collect is closed
        for pickup in PickupRequest.objects.select_for_update().filter(
            declarations=declaration, status__in=["pending", "accepted"]
        ):
            if not pickup.declarations.filter(status="pending").exists():
                pickup.status = "cancelled"
                pickup.save(update_fields=["status"])
                if pickup.collector:
                    notify(pickup.collector, "pickup",
                           f"Pickup #{pickup.pk} was cancelled: nothing left to collect.", "/collector/pickups")
    alert.status = "confirmed" if reject else "cleared"
    alert.reviewed_by, alert.reviewed_at = admin, timezone.now()
    alert.save(update_fields=["status", "reviewed_by", "reviewed_at"])
    return alert
