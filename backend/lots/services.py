"""Business rules of Sprint 3 for lots and factory orders."""
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import PermissionDenied, ValidationError

from business.models import BusinessPickup, BusinessPickupItem, EcoPointTransaction
from business.services import credit_eco_points
from notifications.services import notify, notify_many
from pickups.models import CollectionItem
from waste.models import Material
from .models import Lot, LotEntry, Order


# Largest price an order can store (TND)
MAX_PRICE = Decimal("999999999.999")


# ---------- US10: collector groups materials into lots ----------

def available_items(collector):
    """Verified items collected by this collector that are not in a lot yet."""
    citizen_items = (
        CollectionItem.objects.filter(collection__collector=collector, lot_entry__isnull=True)
        .select_related("declaration__material", "collection")
    )
    business_items = (
        BusinessPickupItem.objects.filter(
            pickup__collector=collector, pickup__status=BusinessPickup.Status.COMPLETED,
            lot_entry__isnull=True,
        ).select_related("material", "pickup")
    )
    return citizen_items, business_items


@transaction.atomic
def create_lot(collector, material_id, collection_item_ids, business_item_ids, price_per_unit, region):
    material = Material.objects.filter(pk=material_id).first()
    if material is None:
        raise ValidationError({"material": "Unknown material."})
    if not collection_item_ids and not business_item_ids:
        raise ValidationError({"items": "Choose at least one item."})
    if Decimal(str(price_per_unit)) <= 0:
        raise ValidationError({"price_per_unit": "The price must be positive."})

    # Lock the items so the same item can't go into two lots at the same time.
    citizen_items = list(
        CollectionItem.objects.select_for_update()
        .filter(pk__in=collection_item_ids, collection__collector=collector)
        .select_related("declaration")
    )
    business_items = list(
        BusinessPickupItem.objects.select_for_update()
        .filter(pk__in=business_item_ids, pickup__collector=collector,
                pickup__status=BusinessPickup.Status.COMPLETED)
    )
    if len(citizen_items) != len(set(collection_item_ids)) or len(business_items) != len(set(business_item_ids)):
        raise ValidationError({"items": "Some items are not items you collected."})
    if any(i.declaration.material_id != material.pk for i in citizen_items) or \
            any(i.material_id != material.pk for i in business_items):
        raise ValidationError({"items": f"A lot holds one material only ({material.name})."})
    used = LotEntry.objects.filter(collection_item__in=citizen_items).exists() or \
        LotEntry.objects.filter(business_item__in=business_items).exists()
    if used:
        raise ValidationError({"items": "Some items are already in another lot."})

    total = sum((i.verified_quantity for i in citizen_items), Decimal("0")) + \
        sum((i.quantity for i in business_items), Decimal("0"))
    if total * Decimal(str(price_per_unit)) > MAX_PRICE or total > MAX_PRICE:
        raise ValidationError({"price_per_unit": "This price is too large. Check what you typed."})
    lot = Lot.objects.create(
        collector=collector, material=material, quantity=total,
        region=region.strip(), price_per_unit=price_per_unit,
    )
    LotEntry.objects.bulk_create(
        [LotEntry(lot=lot, collection_item=i, quantity=i.verified_quantity) for i in citizen_items]
        + [LotEntry(lot=lot, business_item=i, quantity=i.quantity) for i in business_items]
    )

    # Tell the factories that need this material.
    factories = get_user_model().objects.filter(
        material_needs__material=material, material_needs__is_active=True, is_approved=True
    ).distinct()
    notify_many(factories, "lot",
                f"New lot {lot.code}: {lot.quantity} {material.unit} of {material.name} in {lot.region}.",
                "/factory/lots")
    return lot


# ---------- US16: factory orders a lot ----------

@transaction.atomic
def place_order(factory, lot_id):
    lot = Lot.objects.select_for_update().select_related("material", "collector").filter(pk=lot_id).first()
    if lot is None:
        raise ValidationError({"detail": "Lot not found."})
    if lot.status != Lot.Status.AVAILABLE:
        raise ValidationError({"detail": "This lot is no longer available."})
    order = Order.objects.create(
        factory=factory, lot=lot,
        total_price=(lot.quantity * lot.price_per_unit).quantize(Decimal("0.001")),
    )
    lot.status = Lot.Status.ORDERED
    lot.save(update_fields=["status"])
    notify(lot.collector, "order",
           f"{factory.username} ordered your lot {lot.code}. Deliver it and confirm in the app.", "/collector/lots")
    return order


@transaction.atomic
def cancel_order(factory, order_id):
    order = Order.objects.select_for_update().select_related("lot").filter(pk=order_id, factory=factory).first()
    if order is None:
        raise ValidationError({"detail": "Order not found."})
    if order.status != Order.Status.PLACED:
        raise ValidationError({"detail": "Only a placed order can be cancelled."})
    order.status = Order.Status.CANCELLED
    order.save(update_fields=["status"])
    lot = Lot.objects.select_for_update().get(pk=order.lot_id)
    lot.status = Lot.Status.AVAILABLE
    lot.save(update_fields=["status"])
    notify(lot.collector, "order", f"The order for lot {lot.code} was cancelled; it is available again.",
           "/collector/lots")
    return order


@transaction.atomic
def deliver_order(collector, order_id):
    """The collector confirms delivery; the factory earns Eco Points for the material it recycles."""
    order = Order.objects.select_for_update().select_related("lot__material", "factory").filter(pk=order_id).first()
    if order is None:
        raise ValidationError({"detail": "Order not found."})
    if order.lot.collector_id != collector.pk:
        raise PermissionDenied("This is not one of your lots.")
    if order.status != Order.Status.PLACED:
        raise ValidationError({"detail": "This order is not waiting for delivery."})

    lot = order.lot
    points = (lot.quantity * lot.material.eco_points_per_unit).quantize(Decimal("0.01"))
    order.status = Order.Status.DELIVERED
    order.delivered_at = timezone.now()
    order.eco_points = points
    order.save(update_fields=["status", "delivered_at", "eco_points"])
    lot.status = Lot.Status.DELIVERED
    lot.save(update_fields=["status"])

    credit_eco_points(order.factory, points, EcoPointTransaction.Reason.DELIVERY,
                      f"Lot {lot.code}: {lot.quantity} {lot.material.unit} {lot.material.name}")
    notify(order.factory, "order",
           f"Lot {lot.code} delivered: +{points} Eco Points. Its traceability is in your orders.", "/factory/orders")
    return order


def traceability(lot):
    """
    Where the material of a lot comes from. Citizens stay anonymous (privacy requirement);
    businesses are public partners, so their name is shown.
    """
    rows = []
    for e in lot.entries.select_related(
        "collection_item__collection", "business_item__pickup__business__business_profile"
    ):
        if e.collection_item_id:
            c = e.collection_item.collection
            rows.append({"source": "Citizen collection", "reference": f"#{c.pk}",
                         "date": c.created_at.date(), "quantity": e.quantity})
        else:
            p = e.business_item.pickup
            profile = getattr(p.business, "business_profile", None)
            rows.append({"source": f"Business pickup ({p.get_kind_display().lower()})",
                         "reference": f"#{p.pk} — {profile.display_name if profile else p.business.username}",
                         "date": p.completed_at.date() if p.completed_at else p.date, "quantity": e.quantity})
    return sorted(rows, key=lambda r: r["date"])
