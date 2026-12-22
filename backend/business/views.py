from django.db import transaction
from django.db.models import Q
from django.utils import timezone
from rest_framework import generics, status
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import BasePermission
from rest_framework.response import Response
from rest_framework.views import APIView

from notifications.services import notify
from users.models import User
from users.permissions import IsApproved, IsBusiness, IsCollector
from .models import BusinessPickup, BusinessProfile, EcoPointTransaction, PickupSchedule, VisibilityPurchase
from .serializers import (
    BulkyPickupSerializer, BusinessPickupSerializer, BusinessProfileSerializer, BuyVisibilitySerializer,
    CompletePickupSerializer, EcoPointTransactionSerializer, PickupScheduleSerializer,
    VisibilityPurchaseSerializer,
)
from .services import (
    VISIBILITY_OPTIONS, accept_business_pickup, apply_schedule_change, buy_visibility, complete_business_pickup,
    generate_scheduled_pickups, get_eco_balance, green_label,
)


class IsBusinessOrFactory(BasePermission):
    message = "Only approved businesses and factories can do this."

    def has_permission(self, request, view):
        u = request.user
        return bool(u.is_authenticated and u.is_approved and u.role in ("business", "factory"))


def profile_of(user):
    profile, _ = BusinessProfile.objects.get_or_create(
        user=user, defaults={"display_name": user.username, "address": user.address,
                             "category": "factory" if user.role == "factory" else "other"}
    )
    return profile


class MyProfileView(APIView):
    """Business/factory: the public name, category and position shown to everyone."""
    permission_classes = [IsBusinessOrFactory]

    def get(self, request):
        return Response(BusinessProfileSerializer(profile_of(request.user)).data)

    def put(self, request):
        s = BusinessProfileSerializer(profile_of(request.user), data=request.data, partial=True)
        s.is_valid(raise_exception=True)
        s.save()
        return Response(s.data)


# ---------- US11: regular pickups ----------

class ScheduleListCreateView(generics.ListCreateAPIView):
    serializer_class = PickupScheduleSerializer
    permission_classes = [IsBusiness]

    def get_queryset(self):
        return PickupSchedule.objects.filter(business=self.request.user).prefetch_related("materials")

    def perform_create(self, serializer):
        serializer.save()
        generate_scheduled_pickups()  # create the pickups of the coming week right away


class ScheduleDetailView(generics.RetrieveUpdateAPIView):
    serializer_class = PickupScheduleSerializer
    permission_classes = [IsBusiness]

    def get_queryset(self):
        return PickupSchedule.objects.filter(business=self.request.user)

    def perform_update(self, serializer):
        was_active = serializer.instance.is_active
        apply_schedule_change(serializer.save(), was_active)


# ---------- pickups at businesses (regular + bulky) ----------

class BusinessPickupListView(generics.ListAPIView):
    """
    Business: its own pickups. Collector: open pickups + the ones they accepted.
    ?status=pending|accepted|completed|cancelled, ?kind=regular|bulky
    """
    serializer_class = BusinessPickupSerializer
    permission_classes = [IsApproved]

    def get_queryset(self):
        user = self.request.user
        qs = BusinessPickup.objects.select_related("business__business_profile", "collector").prefetch_related(
            "items__material")
        if user.role == "business":
            qs = qs.filter(business=user)
        elif user.role == "collector":
            qs = qs.filter(Q(status="pending", date__gte=timezone.localdate()) | Q(collector=user))
        elif user.role != "admin":
            return qs.none()
        for field in ("status", "kind"):
            value = self.request.query_params.get(field)
            if value:
                qs = qs.filter(**{field: value})
        return qs


class BulkyPickupCreateView(generics.CreateAPIView):
    """US12: a business asks for old machines or furniture to be removed."""
    serializer_class = BulkyPickupSerializer
    permission_classes = [IsBusiness]
    parser_classes = [MultiPartParser, FormParser, JSONParser]


class AcceptBusinessPickupView(APIView):
    permission_classes = [IsCollector]

    def post(self, request, pk):
        pickup = accept_business_pickup(request.user, pk)
        return Response(BusinessPickupSerializer(pickup, context={"request": request}).data)


class CancelBusinessPickupView(APIView):
    """Business cancels its pickup, or the collector gives it back to the pool."""
    permission_classes = [IsApproved]

    @transaction.atomic
    def post(self, request, pk):
        # Locked, so a cancel can't overwrite a collection being confirmed
        pickup = BusinessPickup.objects.select_for_update().filter(pk=pk).first()
        if pickup is None:
            raise ValidationError({"detail": "Pickup not found."})
        user = request.user
        if pickup.status not in ("pending", "accepted"):
            raise ValidationError({"detail": "This pickup can no longer be changed."})
        if user == pickup.business:
            pickup.status = "cancelled"
            pickup.save(update_fields=["status"])
            if pickup.collector:
                notify(pickup.collector, "pickup", f"{user.username} cancelled pickup #{pickup.pk}.",
                       "/collector/business-pickups")
        elif user == pickup.collector:
            pickup.status, pickup.collector, pickup.accepted_at = "pending", None, None
            pickup.save(update_fields=["status", "collector", "accepted_at"])
            notify(pickup.business, "pickup", f"Your pickup #{pickup.pk} is waiting for a new collector.",
                   "/business/pickups")
        else:
            raise PermissionDenied()
        return Response(BusinessPickupSerializer(pickup, context={"request": request}).data)


class CompleteBusinessPickupView(APIView):
    """Collector enters the real quantities; the business earns Eco Points."""
    permission_classes = [IsCollector]

    def post(self, request, pk):
        s = CompletePickupSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        pickup = complete_business_pickup(request.user, pk, s.validated_data["items"])
        return Response(BusinessPickupSerializer(pickup, context={"request": request}).data,
                        status=status.HTTP_201_CREATED)


# ---------- US13 + US14: Eco Points, green label, visibility ----------

class EcoPointsView(APIView):
    """Business/factory: balance, green label, history, visibility options."""
    permission_classes = [IsBusinessOrFactory]

    def get(self, request):
        user = request.user
        txs = EcoPointTransaction.objects.filter(user=user)[:100]
        purchases = VisibilityPurchase.objects.filter(business=user)[:50]
        return Response({
            "balance": get_eco_balance(user),
            "label": green_label(user),
            "transactions": EcoPointTransactionSerializer(txs, many=True).data,
            "visibility_options": [
                {"kind": k, "name": VisibilityPurchase.Kind(k).label, **v} for k, v in VISIBILITY_OPTIONS.items()
            ],
            "purchases": VisibilityPurchaseSerializer(purchases, many=True).data,
        })


class BuyVisibilityView(APIView):
    permission_classes = [IsBusiness]

    def post(self, request):
        s = BuyVisibilitySerializer(data=request.data)
        s.is_valid(raise_exception=True)
        purchase = buy_visibility(request.user, s.validated_data["kind"], s.validated_data["message"])
        return Response(VisibilityPurchaseSerializer(purchase).data, status=status.HTTP_201_CREATED)


def _public_card(user):
    profile = getattr(user, "business_profile", None)
    return {
        "id": user.pk,
        "name": profile.display_name if profile else user.username,
        "category": profile.category if profile else ("factory" if user.role == "factory" else "other"),
        "address": profile.address if profile else user.address,
        "lat": profile.location.y if profile and profile.location else None,
        "lng": profile.location.x if profile and profile.location else None,
        "role": user.role,
        "label": green_label(user)["level"],
    }


class DirectoryView(APIView):
    """Everyone: approved businesses and factories with their public green label (FR11)."""
    permission_classes = [IsApproved]

    def get(self, request):
        users = User.objects.filter(role__in=["business", "factory"], is_approved=True).exclude(
            username__startswith="sim_").select_related("business_profile")  # not the simulated ones
        now = timezone.now()
        featured_ids = set(VisibilityPurchase.objects.filter(
            kind="featured", starts_at__lte=now, ends_at__gt=now).values_list("business_id", flat=True))
        cards = [{**_public_card(u), "featured": u.pk in featured_ids} for u in users]
        cards.sort(key=lambda c: (not c["featured"], c["name"].lower()))
        return Response(cards)


class BannerListView(APIView):
    """Everyone: banners currently bought by businesses (shown on the offers page)."""
    permission_classes = [IsApproved]

    def get(self, request):
        now = timezone.now()
        banners = VisibilityPurchase.objects.filter(kind="banner", starts_at__lte=now, ends_at__gt=now) \
            .select_related("business__business_profile")
        return Response([
            {"id": b.pk, "business": _public_card(b.business)["name"], "message": b.message, "ends_at": b.ends_at}
            for b in banners
        ])
