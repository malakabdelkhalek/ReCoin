from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core import signing
from django.db import transaction
from django.db.models import Sum
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from notifications.services import notify, shorten
from .models import CoinTransaction, Coupon, Offer

QR_SALT = "recoin-citizen-qr"


# ---------- Citizen QR code ----------

def qr_code_for(user):
    """
    The text encoded in a citizen's QR code. It is signed with the SECRET_KEY,
    so a collector can trust it and nobody can forge someone else's code.
    """
    return "RECOIN:" + signing.dumps({"u": user.pk}, salt=QR_SALT)


def citizen_from_qr(code):
    """Return the citizen behind a scanned QR code, or raise ValidationError."""
    User = get_user_model()
    code = code.strip() if isinstance(code, str) else ""
    if code.startswith("RECOIN:"):
        code = code[len("RECOIN:"):]
    try:
        data = signing.loads(code, salt=QR_SALT)
        return User.objects.get(pk=data["u"], role="citizen")
    except (signing.BadSignature, KeyError, TypeError, User.DoesNotExist):
        raise ValidationError({"qr_code": "Invalid or unknown QR code."})


# ---------- Coins ----------

def get_balance(user):
    total = CoinTransaction.objects.filter(user=user).aggregate(s=Sum("amount"))["s"]
    return total or Decimal("0")


def credit_coins(user, amount, description, collection=None):
    return CoinTransaction.objects.create(
        user=user,
        amount=amount,
        reason=CoinTransaction.Reason.COLLECTION,
        description=shorten(description),
        collection=collection,
    )


# ---------- Offers & coupons ----------

@transaction.atomic
def redeem_offer(citizen, offer_id):
    """Exchange Coins for an offer: checks balance and stock, debits, issues a coupon."""
    User = get_user_model()
    # Lock the citizen row so two quick clicks can't spend the same Coins twice
    User.objects.select_for_update().get(pk=citizen.pk)
    try:
        offer = Offer.objects.select_for_update().get(pk=offer_id)
    except Offer.DoesNotExist:
        raise ValidationError({"detail": "Offer not found."})

    if not offer.is_active or not offer.business.is_approved:
        raise ValidationError({"detail": "This offer is no longer active."})
    if offer.valid_until and offer.valid_until < timezone.localdate():
        raise ValidationError({"detail": "This offer has expired."})
    if offer.stock is not None and offer.stock <= 0:
        raise ValidationError({"detail": "This offer is out of stock."})

    balance = get_balance(citizen)
    if balance < offer.coin_cost:
        raise ValidationError(
            {"detail": f"Not enough Coins: you have {balance}, this offer costs {offer.coin_cost}."}
        )

    coupon = Coupon.objects.create(offer=offer, citizen=citizen, coins_spent=offer.coin_cost)
    CoinTransaction.objects.create(
        user=citizen,
        amount=-offer.coin_cost,
        reason=CoinTransaction.Reason.REDEMPTION,
        description=shorten(f"Coupon {coupon.code} — {offer.title}"),
        coupon=coupon,
    )
    if offer.stock is not None:
        offer.stock -= 1
        offer.save(update_fields=["stock"])

    notify(
        offer.business, "coupon",
        f"{citizen.username} redeemed your offer “{offer.title}” (coupon {coupon.code}).",
        "/business/coupons",
    )
    return coupon


@transaction.atomic
def use_coupon(business, code):
    """Business marks a coupon as used when the citizen presents it."""
    code = code.strip().upper() if isinstance(code, str) else ""
    try:
        coupon = Coupon.objects.select_for_update().select_related("offer", "citizen").get(
            code=code
        )
    except Coupon.DoesNotExist:
        raise ValidationError({"detail": "Coupon not found."})
    if coupon.offer.business_id != business.pk:
        raise ValidationError({"detail": "This coupon belongs to another business."})
    if coupon.status == Coupon.Status.USED:
        raise ValidationError({"detail": f"Coupon already used on {coupon.used_at:%d/%m/%Y %H:%M}."})

    coupon.status = Coupon.Status.USED
    coupon.used_at = timezone.now()
    coupon.save(update_fields=["status", "used_at"])
    notify(
        coupon.citizen, "coupon",
        f"Your coupon {coupon.code} for “{coupon.offer.title}” was used at {business.username}.",
        "/offers",
    )
    return coupon
