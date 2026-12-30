"""Business rules of Sprint 3 for businesses: written once here, used by the views and the tests."""
from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.db import transaction
from django.db.models import Count, Sum
from django.utils import timezone
from rest_framework.exceptions import PermissionDenied, ValidationError

from notifications.services import notify, notify_many, shorten
from waste.models import Material
from .models import (
    BusinessPickup, BusinessPickupItem, BusinessProfile, EcoPointTransaction, PickupSchedule, VisibilityPurchase,
)

# ---------- public profile ----------

def profile_of(user):
    """The public profile of a business or factory, created the first time it is needed."""
    profile, _ = BusinessProfile.objects.get_or_create(
        user=user, defaults={"display_name": user.username, "address": user.address,
                             "category": "factory" if user.role == "factory" else "other"}
    )
    return profile


# ---------- Eco Points ----------

# Largest amount the Eco Points columns can store
MAX_POINTS = Decimal("99999999.99")

# Green label levels: (name, Eco Points earned in total, completed pickups in the last 90 days)
LABEL_LEVELS = [
    ("gold", Decimal("1500"), 8),
    ("silver", Decimal("500"), 4),
    ("bronze", Decimal("100"), 0),
]
LABEL_WINDOW_DAYS = 90

# What a business can buy with its Eco Points: cost and duration (days)
VISIBILITY_OPTIONS = {
    VisibilityPurchase.Kind.FEATURED: {"cost": 200, "days": 7},
    VisibilityPurchase.Kind.NOTIFICATION: {"cost": 300, "days": 0},
    VisibilityPurchase.Kind.BANNER: {"cost": 400, "days": 7},
}


def get_eco_balance(user):
    total = EcoPointTransaction.objects.filter(user=user).aggregate(s=Sum("amount"))["s"]
    return total or Decimal("0")


def get_eco_earned(user):
    """Eco Points earned in total. Spending them does not lower the green label."""
    total = EcoPointTransaction.objects.filter(user=user, amount__gt=0).aggregate(s=Sum("amount"))["s"]
    return total or Decimal("0")


def recent_activity(user, days=LABEL_WINDOW_DAYS):
    """Regularity: completed pickups (business) or delivered orders (factory) in the last N days."""
    since = timezone.now() - timedelta(days=days)
    if user.role == "factory":
        return user.orders.filter(status="delivered", delivered_at__gte=since).count()
    return BusinessPickup.objects.filter(
        business=user, status=BusinessPickup.Status.COMPLETED, completed_at__gte=since
    ).count()


def level_for(earned, activity):
    """The best level whose two conditions are met, or None."""
    return next((name for name, points, count in LABEL_LEVELS if earned >= points and activity >= count), None)


def label_levels(users):
    """{user id: level} for many users at once: 3 queries whatever their number (used by the directory)."""
    since = timezone.now() - timedelta(days=LABEL_WINDOW_DAYS)
    earned = dict(EcoPointTransaction.objects.filter(user__in=users, amount__gt=0)
                  .order_by().values_list("user").annotate(Sum("amount")))
    pickups = dict(BusinessPickup.objects.filter(
        business__in=users, status=BusinessPickup.Status.COMPLETED, completed_at__gte=since
    ).order_by().values_list("business").annotate(Count("id")))
    orders = dict(get_user_model().objects.filter(
        pk__in=[u.pk for u in users], orders__status="delivered", orders__delivered_at__gte=since
    ).values_list("pk").annotate(Count("orders")))
    return {
        u.pk: level_for(earned.get(u.pk, 0), (orders if u.role == "factory" else pickups).get(u.pk, 0))
        for u in users
    }


def green_label(user):
    """
    Bronze / Silver / Gold, from the volume recycled (Eco Points earned)
    and the regularity (activity in the last 90 days).
    """
    earned = get_eco_earned(user)
    activity = recent_activity(user)
    level = level_for(earned, activity)
    # What is missing for the next level
    order = [lv[0] for lv in reversed(LABEL_LEVELS)]  # bronze, silver, gold
    nxt = None
    if level != "gold":
        idx = order.index(level) + 1 if level else 0
        name, points, count = next(lv for lv in LABEL_LEVELS if lv[0] == order[idx])
        nxt = {
            "level": name,
            "missing_points": max(points - earned, Decimal("0")),
            "missing_activity": max(count - activity, 0),
        }
    return {"level": level, "earned": earned, "activity_90_days": activity, "next": nxt}


def credit_eco_points(user, amount, reason, description, pickup=None):
    return EcoPointTransaction.objects.create(
        user=user, amount=amount, reason=reason, description=shorten(description), pickup=pickup
    )


# ---------- US11: scheduled pickups ----------

def generate_scheduled_pickups(today=None, days_ahead=7):
    """
    Create the pickups of the coming days for every active schedule.
    Safe to run many times (one pickup per schedule and day, thanks to a unique constraint).
    Run it every day:  python manage.py generate_pickups
    """
    today = today or timezone.localdate()
    created = 0
    schedules = PickupSchedule.objects.filter(is_active=True, business__is_approved=True)
    for schedule in schedules:
        for offset in range(days_ahead):
            day = today + timedelta(days=offset)
            if day.weekday() != schedule.weekday:
                continue
            _, was_created = BusinessPickup.objects.get_or_create(
                schedule=schedule, date=day,
                defaults={
                    "business": schedule.business, "kind": BusinessPickup.Kind.REGULAR,
                    "time_slot": schedule.time_slot, "address": schedule.address,
                    "location": schedule.location,
                    "description": "Regular pickup: " + ", ".join(m.name for m in schedule.materials.all()),
                },
            )
            created += was_created
    return created


@transaction.atomic
def apply_schedule_change(schedule, was_active):
    """Keep the coming pickups in step with a schedule that was stopped, restarted or edited."""
    today = timezone.localdate()
    coming = schedule.pickups.filter(date__gte=today)
    if not schedule.is_active:
        # Stopping cancels the coming pickups that nobody accepted yet
        coming.filter(status="pending").update(status="cancelled")
        return
    if not was_active:
        # Restarting brings back the pickups that stopping had cancelled
        coming.filter(status="cancelled").update(status="pending", collector=None, accepted_at=None)
    names = ", ".join(m.name for m in schedule.materials.all())
    for pickup in coming.filter(status="pending"):
        if pickup.date.weekday() != schedule.weekday:
            pickup.delete()  # the day changed: a new pickup is created below
            continue
        pickup.address, pickup.location = schedule.address, schedule.location
        pickup.time_slot, pickup.description = schedule.time_slot, f"Regular pickup: {names}"
        pickup.save(update_fields=["address", "location", "time_slot", "description"])
    generate_scheduled_pickups()


# ---------- collectors: accept and complete a business pickup ----------

def accept_business_pickup(collector, pickup_id):
    # Atomic update: two collectors can't take the same pickup.
    updated = BusinessPickup.objects.filter(
        pk=pickup_id, status=BusinessPickup.Status.PENDING, date__gte=timezone.localdate()
    ).update(
        status=BusinessPickup.Status.ACCEPTED, collector=collector, accepted_at=timezone.now()
    )
    if not updated:
        raise ValidationError({"detail": "This pickup is no longer available."})
    pickup = BusinessPickup.objects.get(pk=pickup_id)
    notify(pickup.business, "pickup",
           f"{collector.username} accepted your {pickup.get_kind_display().lower()} pickup of {pickup.date}.",
           "/business/pickups")
    return pickup


@transaction.atomic
def complete_business_pickup(collector, pickup_id, items):
    """
    The collector enters what was really collected; the business earns Eco Points.
    items: list of {"material": id, "quantity": Decimal}
    """
    pickup = BusinessPickup.objects.select_for_update().filter(pk=pickup_id).first()
    if pickup is None:
        raise ValidationError({"detail": "Pickup not found."})
    if pickup.collector_id != collector.pk or pickup.status != BusinessPickup.Status.ACCEPTED:
        raise PermissionDenied("You can only complete a pickup you accepted.")

    lines = [i for i in items if Decimal(str(i["quantity"])) > 0]
    if not lines:
        raise ValidationError({"items": "Enter at least one quantity, or release the pickup."})
    ids = [i["material"] for i in lines]
    if len(ids) != len(set(ids)):
        raise ValidationError({"items": "The same material appears twice."})
    materials = Material.objects.in_bulk(ids)
    if len(materials) != len(ids):
        raise ValidationError({"items": "Unknown material."})

    total = Decimal("0")
    summary = []
    for line in lines:
        material = materials[line["material"]]
        qty = Decimal(str(line["quantity"]))
        points = (qty * material.eco_points_per_unit).quantize(Decimal("0.01"))
        if total + points > MAX_POINTS:
            raise ValidationError({"items": "This quantity is too large. Check what you typed."})
        BusinessPickupItem.objects.create(pickup=pickup, material=material, quantity=qty, eco_points=points)
        total += points
        summary.append(f"{qty} {material.unit} {material.name}")

    pickup.status = BusinessPickup.Status.COMPLETED
    pickup.completed_at = timezone.now()
    pickup.eco_points = total
    pickup.save(update_fields=["status", "completed_at", "eco_points"])

    credit_eco_points(pickup.business, total, EcoPointTransaction.Reason.PICKUP,
                      f"Pickup #{pickup.pk}: " + ", ".join(summary), pickup=pickup)
    notify(pickup.business, "eco_points",
           f"Pickup #{pickup.pk} completed by {collector.username}: +{total} Eco Points.", "/business/eco-points")
    return pickup


# ---------- US14: spend Eco Points on visibility ----------

@transaction.atomic
def buy_visibility(business, kind, message=""):
    if kind not in VISIBILITY_OPTIONS:
        raise ValidationError({"kind": "Unknown visibility option."})
    option = VISIBILITY_OPTIONS[kind]
    if kind in (VisibilityPurchase.Kind.NOTIFICATION, VisibilityPurchase.Kind.BANNER) and not message.strip():
        raise ValidationError({"message": "Write the message citizens will see."})

    # Lock the business row: two quick clicks can't spend the same points twice.
    get_user_model().objects.select_for_update().get(pk=business.pk)
    if get_eco_balance(business) < option["cost"]:
        raise ValidationError({"detail": f"Not enough Eco Points (this costs {option['cost']})."})

    now = starts_at = timezone.now()
    if option["days"]:
        # Buying the same option again adds time after the one already running
        running = VisibilityPurchase.objects.filter(
            business=business, kind=kind, ends_at__gt=now).order_by("-ends_at").first()
        if running and hasattr(running, "award"):  # nothing to pay during the year won at the Green Awards
            raise ValidationError({"detail": f"Your Green Award already puts you in front until {timezone.localdate(running.ends_at):%d/%m/%Y}."})
        if running:
            starts_at = running.ends_at
    purchase = VisibilityPurchase.objects.create(
        business=business, kind=kind, message=message.strip(), cost=option["cost"],
        starts_at=starts_at, ends_at=starts_at + timedelta(days=option["days"]),
    )
    credit_eco_points(business, -option["cost"], EcoPointTransaction.Reason.VISIBILITY,
                      f"{purchase.get_kind_display()} ({option['days']} days)" if option["days"]
                      else purchase.get_kind_display())

    if kind == VisibilityPurchase.Kind.NOTIFICATION:
        name = getattr(getattr(business, "business_profile", None), "display_name", business.username)
        citizens = get_user_model().objects.filter(role="citizen", is_active=True)
        notify_many(citizens, "offer", f"{name}: {purchase.message}", "/offers")
    return purchase
