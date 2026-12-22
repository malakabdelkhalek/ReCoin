from decimal import Decimal

from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from notifications.services import notify
from rewards.services import credit_coins
from waste.models import Declaration
from .models import Collection, CollectionItem, PickupRequest

# Largest amount the Coins columns can store
MAX_COINS = Decimal("99999999.99")


@transaction.atomic
def validate_collection(collector, citizen, items, pickup=None, dropoff_point=None):
    """
    Record a verified collection and credit Coins automatically.

    items: list of {"declaration": id, "verified_quantity": Decimal}
           verified_quantity == 0 means the collector rejects that declaration.
    """
    if not items:
        raise ValidationError({"items": "Check at least one declaration."})

    if pickup is not None:
        pickup = PickupRequest.objects.select_for_update().get(pk=pickup.pk)
        if pickup.citizen_id != citizen.pk:
            raise ValidationError({"pickup": "This pickup belongs to another citizen."})
        if pickup.collector_id != collector.pk or pickup.status != PickupRequest.Status.ACCEPTED:
            raise ValidationError({"pickup": "You can only complete a pickup you accepted."})

    ids = [i["declaration"] for i in items]
    if len(ids) != len(set(ids)):
        raise ValidationError({"items": "The same declaration appears twice."})
    declarations = {
        d.pk: d
        for d in Declaration.objects.select_for_update()
        .select_related("material")
        .filter(pk__in=ids, user=citizen, status=Declaration.Status.PENDING)
    }
    missing = set(ids) - set(declarations)
    if missing:
        raise ValidationError(
            {"items": f"Declarations {sorted(missing)} are not pending declarations of this citizen."}
        )

    if pickup is not None:
        outside = set(ids) - set(pickup.declarations.values_list("pk", flat=True))
        if outside:
            raise ValidationError({"items": f"Declarations {sorted(outside)} are not part of pickup #{pickup.pk}."})

    # A declaration promised to an accepted pickup can only be validated through that pickup
    reserved = PickupRequest.objects.filter(
        declarations__in=ids, status=PickupRequest.Status.ACCEPTED
    ).exclude(pk=pickup.pk if pickup else None).first()
    if reserved:
        raise ValidationError({"items": f"Some of this waste is reserved for pickup #{reserved.pk}."})

    collection = Collection.objects.create(
        collector=collector, citizen=citizen, pickup=pickup, dropoff_point=dropoff_point
    )
    total = Decimal("0")
    accepted_lines, rejected = [], 0
    for item in items:
        decl = declarations[item["declaration"]]
        qty = Decimal(item["verified_quantity"])
        if qty <= 0:
            decl.status = Declaration.Status.REJECTED
            decl.save(update_fields=["status"])
            rejected += 1
            continue
        coins = (qty * decl.material.coins_per_unit).quantize(Decimal("0.01"))
        if total + coins > MAX_COINS:
            raise ValidationError({"items": "This quantity is too large. Check what you typed."})
        CollectionItem.objects.create(
            collection=collection, declaration=decl,
            declared_quantity=decl.quantity, verified_quantity=qty, coins=coins,
        )
        decl.status = Declaration.Status.VERIFIED
        decl.save(update_fields=["status"])
        total += coins
        accepted_lines.append(f"{qty} {decl.material.unit} {decl.material.name}")

    collection.total_coins = total
    collection.save(update_fields=["total_coins"])

    if total > 0:
        credit_coins(
            citizen, total,
            f"Collection #{collection.pk}: " + ", ".join(accepted_lines),
            collection=collection,
        )

    if pickup is not None:
        pickup.status = PickupRequest.Status.COMPLETED
        pickup.completed_at = timezone.now()
        pickup.save(update_fields=["status", "completed_at"])

    # Requests still waiting for a collector are closed once nothing is left to pick up
    for waiting in PickupRequest.objects.select_for_update().filter(
        citizen=citizen, status=PickupRequest.Status.PENDING
    ):
        if not waiting.declarations.filter(status=Declaration.Status.PENDING).exists():
            waiting.status = PickupRequest.Status.CANCELLED
            waiting.save(update_fields=["status"])

    msg = f"Collection validated by {collector.username}"
    msg += f": +{total} Coins." if total > 0 else "."
    if rejected:
        msg += f" {rejected} declaration(s) rejected."
    notify(citizen, "coins", msg, "/wallet")
    return collection
