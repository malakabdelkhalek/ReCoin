from django.db import transaction
from django.db.models import Q
from django.utils import timezone
from rest_framework import generics, status
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from locations.models import DropOffPoint
from notifications.services import notify
from rewards.services import citizen_from_qr
from users.models import User
from users.permissions import IsApproved, IsCollector
from waste.models import Declaration
from waste.serializers import DeclarationSerializer
from .models import Collection, PickupRequest
from .serializers import (
    CollectionSerializer, PickupRequestSerializer, ValidateCollectionSerializer,
)
from .services import validate_collection


class PickupRequestListCreateView(generics.ListCreateAPIView):
    """
    Citizen: list own pickup requests / create a new one.
    Collector: list open requests (not yet taken) + the ones they accepted.
    """
    serializer_class = PickupRequestSerializer
    permission_classes = [IsApproved]

    def get_queryset(self):
        user = self.request.user
        qs = PickupRequest.objects.select_related("citizen", "collector").prefetch_related(
            "declarations__material"
        )
        if user.role == User.Role.CITIZEN:
            qs = qs.filter(citizen=user)
        elif user.role == User.Role.COLLECTOR:
            qs = qs.filter(Q(status=PickupRequest.Status.PENDING) | Q(collector=user))
        elif user.role != User.Role.ADMIN:
            return qs.none()
        status_filter = self.request.query_params.get("status")
        if status_filter:
            qs = qs.filter(status=status_filter)
        return qs

    @transaction.atomic
    def create(self, request, *args, **kwargs):
        # One request at a time per citizen: a double click can't book the same waste twice
        User.objects.select_for_update().get(pk=request.user.pk)
        return super().create(request, *args, **kwargs)

    def perform_create(self, serializer):
        if self.request.user.role != User.Role.CITIZEN:
            raise PermissionDenied("Only citizens can request a pickup.")
        serializer.save()


class AcceptPickupView(APIView):
    permission_classes = [IsCollector]

    def post(self, request, pk):
        updated = PickupRequest.objects.filter(pk=pk, status=PickupRequest.Status.PENDING).update(
            status=PickupRequest.Status.ACCEPTED, collector=request.user, accepted_at=timezone.now()
        )
        if not updated:  # atomic update: two collectors can't take the same request
            raise ValidationError({"detail": "This request is no longer available."})
        pickup = PickupRequest.objects.get(pk=pk)
        notify(
            pickup.citizen, "pickup",
            f"{request.user.username} accepted your pickup for {pickup.preferred_date:%d/%m/%Y}. "
            "Have your QR code ready.",
            "/pickups",
        )
        return Response(PickupRequestSerializer(pickup, context={"request": request}).data)


class CancelPickupView(APIView):
    """Citizen cancels their request, or collector releases one they accepted."""
    permission_classes = [IsApproved]

    @transaction.atomic
    def post(self, request, pk):
        try:
            # Locked, so a cancel can't overwrite a collection being validated
            pickup = PickupRequest.objects.select_for_update().get(pk=pk)
        except PickupRequest.DoesNotExist:
            return Response(status=status.HTTP_404_NOT_FOUND)
        user = request.user
        if pickup.status not in (PickupRequest.Status.PENDING, PickupRequest.Status.ACCEPTED):
            raise ValidationError({"detail": "This request can't be cancelled anymore."})

        if user == pickup.citizen:
            pickup.status = PickupRequest.Status.CANCELLED
            pickup.save(update_fields=["status"])
            if pickup.collector:
                notify(pickup.collector, "pickup",
                       f"{user.username} cancelled pickup #{pickup.pk}.", "/collector/pickups")
        elif user == pickup.collector:
            # Collector gives the request back to the pool
            pickup.status, pickup.collector, pickup.accepted_at = PickupRequest.Status.PENDING, None, None
            pickup.save(update_fields=["status", "collector", "accepted_at"])
            notify(pickup.citizen, "pickup",
                   f"Your pickup #{pickup.pk} is waiting for a new collector.", "/pickups")
        else:
            raise PermissionDenied()
        return Response(PickupRequestSerializer(pickup, context={"request": request}).data)


class ScanQRView(APIView):
    """
    Collector scans a citizen's QR code: returns who they are, their pending
    declarations, and the pickups this collector accepted for them.
    """
    permission_classes = [IsCollector]

    def post(self, request):
        citizen = citizen_from_qr(request.data.get("qr_code"))
        pending = Declaration.objects.filter(user=citizen, status=Declaration.Status.PENDING).select_related("material")
        pickups = PickupRequest.objects.filter(citizen=citizen, collector=request.user, status=PickupRequest.Status.ACCEPTED)
        return Response({
            "citizen": {"id": citizen.pk, "username": citizen.username, "phone": citizen.phone},
            "declarations": [
                {**DeclarationSerializer(d).data, "unit": d.material.unit,
                 "coins_per_unit": d.material.coins_per_unit}
                for d in pending
            ],
            "pickups": PickupRequestSerializer(pickups, many=True, context={"request": request}).data,
        })


class CollectionListCreateView(generics.ListCreateAPIView):
    """
    GET  — collector: collections they validated; citizen: collections they received.
    POST — collector validates a collection (QR code + verified quantities).
    """
    serializer_class = CollectionSerializer
    permission_classes = [IsApproved]

    def get_queryset(self):
        user = self.request.user
        qs = Collection.objects.select_related("citizen", "collector", "dropoff_point").prefetch_related(
            "items__declaration__material"
        )
        if user.role == User.Role.COLLECTOR:
            return qs.filter(collector=user)
        if user.role == User.Role.CITIZEN:
            return qs.filter(citizen=user)
        if user.role == User.Role.ADMIN:
            return qs
        return qs.none()

    def create(self, request, *args, **kwargs):
        if not IsCollector().has_permission(request, self):
            raise PermissionDenied("Only approved collectors can validate a collection.")
        payload = ValidateCollectionSerializer(data=request.data)
        payload.is_valid(raise_exception=True)
        data = payload.validated_data

        citizen = citizen_from_qr(data["qr_code"])
        pickup = None
        if data.get("pickup"):
            pickup = PickupRequest.objects.filter(pk=data["pickup"]).first()
            if not pickup:
                raise ValidationError({"pickup": "Pickup not found."})
        dropoff = None
        if data.get("dropoff_point"):
            dropoff = DropOffPoint.objects.filter(pk=data["dropoff_point"], is_active=True).first()
            if not dropoff:
                raise ValidationError({"dropoff_point": "Drop-off point not found."})

        collection = validate_collection(
            request.user, citizen, data["items"], pickup=pickup, dropoff_point=dropoff
        )
        return Response(CollectionSerializer(collection).data, status=status.HTTP_201_CREATED)
