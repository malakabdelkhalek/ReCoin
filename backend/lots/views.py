from collections import defaultdict

from rest_framework import generics, status
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response
from rest_framework.views import APIView

from users.models import User
from users.permissions import IsApproved, IsCollector, IsFactory
from .models import Lot, MaterialNeed, Order
from .serializers import (
    CreateLotSerializer, LotFilterSerializer, LotSerializer, MaterialNeedSerializer, OrderSerializer,
    PlaceOrderSerializer,
)
from .services import available_items, cancel_order, create_lot, deliver_order, place_order, traceability


class AvailableItemsView(APIView):
    """US10 — collector: verified items not in a lot yet, grouped by material."""
    permission_classes = [IsCollector]

    def get(self, request):
        citizen_items, business_items = available_items(request.user)
        groups = defaultdict(lambda: {"items": [], "total": 0})
        for i in citizen_items:
            m = i.declaration.material
            g = groups[m.pk]
            g.update(material=m.pk, material_name=m.name, unit=m.unit)
            g["items"].append({"type": "collection", "id": i.pk, "quantity": i.verified_quantity,
                               "source": f"Citizen collection #{i.collection_id}",
                               "date": i.collection.created_at.date()})
            g["total"] += i.verified_quantity
        for i in business_items:
            m = i.material
            g = groups[m.pk]
            g.update(material=m.pk, material_name=m.name, unit=m.unit)
            g["items"].append({"type": "business", "id": i.pk, "quantity": i.quantity,
                               "source": f"Business pickup #{i.pickup_id}",
                               "date": (i.pickup.completed_at or i.pickup.created_at).date()})
            g["total"] += i.quantity
        return Response(sorted(groups.values(), key=lambda g: g["material_name"]))


class LotListCreateView(generics.ListCreateAPIView):
    """
    Collector: own lots (GET) and create a lot (POST).
    Factory: lots available to order. ?material=<id>&region=<text>
    """
    serializer_class = LotSerializer
    permission_classes = [IsApproved]

    def get_queryset(self):
        user = self.request.user
        qs = Lot.objects.select_related("material", "collector").prefetch_related("entries")
        if user.role == User.Role.COLLECTOR:
            qs = qs.filter(collector=user)
        elif user.role == User.Role.FACTORY:
            qs = qs.filter(status=Lot.Status.AVAILABLE)
        elif user.role != User.Role.ADMIN:
            return qs.none()
        filters = LotFilterSerializer(data=self.request.query_params)
        filters.is_valid(raise_exception=True)
        material = filters.validated_data.get("material")
        region = filters.validated_data.get("region")
        if material:
            qs = qs.filter(material_id=material)
        if region:
            qs = qs.filter(region__icontains=region)
        return qs

    def create(self, request, *args, **kwargs):
        if not IsCollector().has_permission(request, self):
            raise PermissionDenied("Only approved collectors can create lots.")
        s = CreateLotSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        d = s.validated_data
        lot = create_lot(request.user, d["material"], d["collection_items"], d["business_items"],
                         d["price_per_unit"], d["region"])
        return Response(LotSerializer(lot).data, status=status.HTTP_201_CREATED)


class MaterialNeedListCreateView(generics.ListCreateAPIView):
    """Factory: own needs (GET/POST). Collector: active needs of all factories (GET)."""
    serializer_class = MaterialNeedSerializer
    permission_classes = [IsApproved]

    def get_queryset(self):
        user = self.request.user
        qs = MaterialNeed.objects.select_related("material", "factory__business_profile")
        if user.role == User.Role.FACTORY:
            return qs.filter(factory=user)
        if user.role in (User.Role.COLLECTOR, User.Role.ADMIN):
            return qs.filter(is_active=True)
        return qs.none()

    def perform_create(self, serializer):
        if not IsFactory().has_permission(self.request, self):
            raise PermissionDenied("Only approved factories can publish needs.")
        serializer.save()


class MaterialNeedDetailView(generics.RetrieveUpdateAPIView):
    serializer_class = MaterialNeedSerializer
    permission_classes = [IsFactory]

    def get_queryset(self):
        return MaterialNeed.objects.filter(factory=self.request.user)


class OrderListCreateView(generics.ListCreateAPIView):
    """Factory: own orders, and order a lot. Collector: orders on their lots."""
    serializer_class = OrderSerializer
    permission_classes = [IsApproved]

    def get_queryset(self):
        user = self.request.user
        qs = Order.objects.select_related("lot__material", "lot__collector", "factory").prefetch_related("lot__entries")
        if user.role == User.Role.FACTORY:
            return qs.filter(factory=user)
        if user.role == User.Role.COLLECTOR:
            return qs.filter(lot__collector=user)
        if user.role == User.Role.ADMIN:
            return qs
        return qs.none()

    def create(self, request, *args, **kwargs):
        if not IsFactory().has_permission(request, self):
            raise PermissionDenied("Only approved factories can order lots.")
        s = PlaceOrderSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        order = place_order(request.user, s.validated_data["lot_id"])
        return Response(OrderSerializer(order).data, status=status.HTTP_201_CREATED)


class OrderDetailView(APIView):
    """Order with the traceability of its lot (factory that ordered it, or the lot's collector)."""
    permission_classes = [IsApproved]

    def get(self, request, pk):
        order = Order.objects.select_related("lot__material", "lot__collector", "factory").filter(pk=pk).first()
        allowed = order and (request.user.role == User.Role.ADMIN or request.user in (order.factory, order.lot.collector))
        if not allowed:
            raise PermissionDenied()
        return Response({**OrderSerializer(order).data, "traceability": traceability(order.lot)})


class DeliverOrderView(APIView):
    permission_classes = [IsCollector]

    def post(self, request, pk):
        return Response(OrderSerializer(deliver_order(request.user, pk)).data)


class CancelOrderView(APIView):
    permission_classes = [IsFactory]

    def post(self, request, pk):
        return Response(OrderSerializer(cancel_order(request.user, pk)).data)
