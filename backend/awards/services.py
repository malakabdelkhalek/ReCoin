"""
Rankings, Green Awards and impact reports.

Everyone is ranked by the weight that collectors verified, in kilograms, so that a bottle and
a computer can be compared. Citizens and collectors are people: their name appears only if they
asked for it in their profile. Businesses and factories are public, as in the directory.
"""
from datetime import date, datetime, time, timedelta

from django.db import connection, transaction
from django.db.models import Q
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from analytics.areas import OTHER, UNKNOWN
from analytics.etl import SIMULATED, extract, transform
from analytics.factors import ensure_factors
from business.models import VisibilityPurchase
from notifications.services import notify
from users.models import User
from .models import Award, AwardEdition

# Order of the pages. Businesses are split by type, as in the specification.
CATEGORIES = ["citizen", "area", "cafe", "restaurant", "hotel", "gym", "shop", "other", "factory", "collector"]
PRIVATE = ("citizen", "collector")
TOP = 10
PROMOTION_DAYS = 365
MIN_PEOPLE = 5  # a report never shows a group smaller than this

FACTORY_KG = """
SELECT o.factory_id, (o.delivered_at AT TIME ZONE 'Africa/Tunis')::date, (l.quantity * f.kg_per_unit)::float
FROM lots_order o JOIN lots_lot l ON l.id = o.lot_id
JOIN analytics_materialimpact f ON f.material_id = l.material_id
WHERE o.status = 'delivered' AND f.kg_per_unit IS NOT NULL
"""


def verified_lines():
    """Every verified line with its weight and area, and who gave and collected it. Never leaves this module."""
    ensure_factors()
    lines, materials = extract(people=True)
    _, areas, _, facts = transform(lines, materials)
    lines["kg"], lines["co2_kg"] = facts["kg"].values, facts["co2_kg"].values
    lines["area"] = facts["area_id"].map(dict(zip(areas["area_id"], areas["name"]))).values
    lines["material"] = lines["material_id"].map(dict(zip(materials["material_id"], materials["name"])))
    lines["day"] = lines["day"].dt.date
    return lines


def between(lines, start, end):
    return lines[(lines["day"] >= start) & (lines["day"] < end)]


def public_name(user, viewer=None):
    """None means "anonymous": the page writes it in the language of the visitor."""
    if user.role in PRIVATE:
        return user.username if user.show_in_rankings or user == viewer else None
    profile = getattr(user, "business_profile", None)
    return profile.display_name if profile else user.username


def ranked(start, end):
    """{category: [(user id or area name, kg), …]} from the first to the last."""
    lines = between(verified_lines(), start, end).dropna(subset=["kg"])
    citizens = lines[lines["source"] == "citizen"].groupby("person")["kg"].sum()
    shops = lines[lines["source"] == "business"].groupby("person")["kg"].sum()
    areas = lines[~lines["area"].isin([OTHER, UNKNOWN])].groupby("area")["kg"].sum()
    collectors = lines.dropna(subset=["collector"]).groupby("collector")["kg"].sum()

    factories = {}
    with connection.cursor() as cursor:
        cursor.execute(FACTORY_KG)
        for pk, day, kg in cursor.fetchall():
            if start <= day < end:
                factories[pk] = factories.get(pk, 0) + kg

    types = dict(User.objects.filter(role="business", business_profile__isnull=False)
                 .values_list("pk", "business_profile__category"))
    totals = {c: {} for c in CATEGORIES}
    totals["citizen"], totals["area"] = citizens.to_dict(), areas.to_dict()
    totals["factory"], totals["collector"] = factories, collectors.to_dict()
    for pk, kg in shops.items():
        category = types.get(pk, "other")
        totals[category if category in CATEGORIES and category != "factory" else "other"][pk] = kg
    return {c: sorted(((k, float(v)) for k, v in totals[c].items() if v > 0), key=lambda x: (-x[1], str(x[0])))
            for c in CATEGORIES}


def period_dates(period, today):
    if period == "month":
        start = today.replace(day=1)
        return start, (start + timedelta(days=32)).replace(day=1)
    return date(today.year, 1, 1), date(today.year + 1, 1, 1)


def rankings(period, viewer):
    start, end = period_dates(period, timezone.localdate())
    lists = ranked(start, end)
    shown = {pk for c in CATEGORIES if c != "area" for pk, _ in lists[c][:TOP]}
    users = User.objects.select_related("business_profile").in_bulk([int(pk) for pk in shown])
    result, simulated = [], False
    for category in CATEGORIES:
        rows, mine = [], None
        for position, (key, kg) in enumerate(lists[category], 1):
            me = category != "area" and int(key) == viewer.pk
            if me:
                mine = {"position": position, "kg": kg, "out_of": len(lists[category])}
            if position > TOP:
                continue
            if category == "area":
                rows.append({"position": position, "name": key, "kg": kg, "me": False})
            else:
                user = users[int(key)]
                simulated = simulated or user.username.startswith(SIMULATED)
                rows.append({"position": position, "name": public_name(user, viewer), "kg": kg, "me": me})
        if rows:
            result.append({"category": category, "rows": rows, "mine": mine})
    return {"categories": result, "simulated": simulated}


# ---------- Green Awards ----------

def winners(year):
    """[(category, user or None, area, kg)] for one year."""
    lists = ranked(date(year, 1, 1), date(year + 1, 1, 1))
    first = {c: rows[0] for c, rows in lists.items() if rows}
    users = User.objects.select_related("business_profile").in_bulk(
        [int(key) for c, (key, _) in first.items() if c != "area"])
    return [(c, None if c == "area" else users[int(key)], key if c == "area" else "", kg)
            for c, (key, kg) in first.items()]


def check_year(year):
    if not 2020 <= year <= timezone.localdate().year:
        raise ValidationError({"detail": "This year is not valid."})


@transaction.atomic
def publish(year, admin):
    check_year(year)
    edition, created = AwardEdition.objects.get_or_create(year=year, defaults={"published_by": admin})
    if not created:
        raise ValidationError({"detail": "The awards of this year are already published."})
    found = winners(year)
    if not found:
        raise ValidationError({"detail": "Nothing was collected this year: there is no winner."})
    now = timezone.now()
    for category, user, area, kg in found:
        promotion = None
        if user and user.role in ("business", "factory"):  # the prize: one year in front on the map
            promotion = VisibilityPurchase.objects.create(
                business=user, kind="featured", cost=0, starts_at=now, ends_at=now + timedelta(days=PROMOTION_DAYS))
        award = Award.objects.create(edition=edition, category=category, winner=user, area=area, kg=kg, promotion=promotion)
        if user:
            notify(user, "account", f"You won a ReCoin Green Award {year}! Your certificate is ready.",
                   f"/certificate/{award.code}")
    return edition


@transaction.atomic
def cancel_edition(year):
    """Take back a publication made by mistake, with the promotions it gave."""
    edition = AwardEdition.objects.select_for_update().filter(year=year).first()
    if edition is None:
        raise ValidationError({"detail": "The awards of this year are not published."})
    awards = list(edition.awards.select_related("promotion", "winner"))
    VisibilityPurchase.objects.filter(pk__in=[a.promotion_id for a in awards if a.promotion_id]).delete()
    for a in awards:
        if a.winner:
            a.winner.notifications.filter(link=f"/certificate/{a.code}").delete()
            notify(a.winner, "account", f"The ReCoin Green Awards {year} were taken back and will be published again.", "/rankings")
    edition.delete()


# ---------- Impact report ----------

def report(year, area=None):
    """
    Totals of one year for a municipality or an association. Anonymous: a group of fewer than
    MIN_PEOPLE people or businesses is never shown alone, because it could point to someone.
    """
    check_year(year)
    lines = between(verified_lines(), date(year, 1, 1), date(year + 1, 1, 1))
    areas = sorted(a for a, group in lines.groupby("area") if group["person"].nunique() >= MIN_PEOPLE and a != UNKNOWN)
    if area:
        lines = lines[lines["area"] == area]
    people = lines["person"].nunique()
    if people < MIN_PEOPLE:
        return {"year": year, "area": area, "areas": areas, "too_small": True, "minimum": MIN_PEOPLE}

    def total(group):
        return {"kg": float(group["kg"].sum()), "co2_kg": float(group["co2_kg"].sum())}

    def groups(column):
        names, small = [], []
        for name, group in lines.groupby(column):
            (names if group["person"].nunique() >= MIN_PEOPLE else small).append(name)
        rows = [{"name": name, **total(lines[lines[column] == name])} for name in names]
        rows.sort(key=lambda r: (-r["kg"], r["name"]))
        # The rest must be a big enough group too, or it could be found by subtraction
        while small and rows and lines[lines[column].isin(small)]["person"].nunique() < MIN_PEOPLE:
            small.append(rows.pop()["name"])
        if small:
            rows.append({"name": None, **total(lines[lines[column].isin(small)])})
        return rows

    months = lines.assign(month=[d.month for d in lines["day"]])
    by_month = []
    for month in range(1, 13):
        group = months[months["month"] == month]
        if date(year, month, 1) > timezone.localdate():
            break
        hidden = 0 < group["person"].nunique() < MIN_PEOPLE
        by_month.append({"month": date(year, month, 1), "hidden": hidden, **total(group)})
    if sum(m["hidden"] for m in by_month) == 1:  # a single hidden month could be found by subtraction
        shown = [m for m in by_month if m["kg"] and not m["hidden"]]
        if shown:
            min(shown, key=lambda m: m["kg"])["hidden"] = True
    for m in by_month:
        if m.pop("hidden"):
            m["kg"] = m["co2_kg"] = None
    return {
        "year": year, "area": area, "areas": areas, "too_small": False, "minimum": MIN_PEOPLE,
        "finished": year < timezone.localdate().year, "today": timezone.localdate(),
        "total": total(lines), "participants": people,
        "by_material": groups("material"), "by_area": [] if area else groups("area"), "by_month": by_month,
        "simulated": bool(lines["simulated"].any()),
    }
