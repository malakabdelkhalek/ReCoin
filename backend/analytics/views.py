from datetime import date

from django.db.models import Count
from django.utils import timezone
from rest_framework.exceptions import NotFound, ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from business.models import BusinessPickup
from pickups.models import PickupRequest
from users.permissions import IsAdmin, IsCollector, IsFactory
from . import fraud, stats
from .etl import run_etl
from .models import DeclarationAlert
from .route import MAX_STOPS, plan


class ImpactView(APIView):
    """US17 — GET ?months=12&area=Ariana&material=Textile. Totals only, no personal data."""
    permission_classes = [IsAdmin]

    def get(self, request):
        months = request.query_params.get("months")
        if months and (not months.isdigit() or not 1 <= int(months) <= 120):
            raise ValidationError({"months": "Give a number of months between 1 and 120."})
        return Response(stats.impact(timezone.localdate(), int(months) if months else None,
                                     request.query_params.get("area"), request.query_params.get("material")))


class RefreshView(APIView):
    """US17 — POST: run the ETL now, without waiting for the nightly one."""
    permission_classes = [IsAdmin]

    def post(self, request):
        return Response({"rows": run_etl()})


class ForecastView(APIView):
    """US18 — volumes of the last 12 months and the next 3, per material."""
    permission_classes = [IsFactory]

    def get(self, request):
        return Response(stats.forecasts(timezone.localdate(), request.user))


def alert_data(alert, request):
    d = alert.declaration
    return {
        "id": alert.pk, "score": round(alert.score, 2), "reasons": alert.reasons, "status": alert.status,
        "created_at": alert.created_at, "reviewed_at": alert.reviewed_at,
        "declaration": {"id": d.pk, "username": d.user.username, "role": d.user.role, "material": d.material.name,
                        "unit": d.material.unit, "quantity": d.quantity, "created_at": d.created_at, "status": d.status,
                        "photo": request.build_absolute_uri(d.photo.url) if d.photo else None},
    }


class AlertListView(APIView):
    """US20 — GET ?status=open: declarations to check. POST: look for new ones now."""
    permission_classes = [IsAdmin]

    def get(self, request):
        alerts = DeclarationAlert.objects.select_related("declaration__user", "declaration__material")
        if request.query_params.get("status") == "reviewed":
            alerts = alerts.exclude(status="open").order_by("-reviewed_at")[:50]
        else:
            alerts = alerts.filter(status="open", declaration__status="pending")
        return Response([alert_data(a, request) for a in alerts])

    def post(self, request):
        return Response({"open": fraud.scan()})


class ReviewAlertView(APIView):
    """US20 — POST {"reject": true | false}"""
    permission_classes = [IsAdmin]

    def post(self, request, pk):
        reject = request.data.get("reject")
        if not isinstance(reject, bool):
            raise ValidationError({"reject": "Say true or false."})
        try:
            return Response(alert_data(fraud.review(pk, request.user, reject), request))
        except DeclarationAlert.DoesNotExist:
            raise NotFound()


def number(params, name, limit):
    try:
        value = float(params[name])
    except ValueError:
        value = None
    if value is None or not abs(value) <= limit:
        raise ValidationError({"detail": "This position is not valid."})
    return value


class RouteView(APIView):
    """US19 — GET ?date=2026-12-23&latitude=…&longitude=… (the position is optional)."""
    permission_classes = [IsCollector]

    def get(self, request):
        homes = PickupRequest.objects.filter(collector=request.user, status="accepted")
        shops = BusinessPickup.objects.filter(collector=request.user, status="accepted")
        days = {}
        for queryset, field in ((homes, "preferred_date"), (shops, "date")):
            for row in queryset.values(field).annotate(n=Count("id")):
                days[row[field]] = days.get(row[field], 0) + row["n"]
        days = [{"date": d, "pickups": days[d]} for d in sorted(days)]

        chosen = request.query_params.get("date")
        try:
            chosen = date.fromisoformat(chosen) if chosen else None
        except ValueError:
            raise ValidationError({"detail": "This date is not valid."})
        if chosen is None:  # the next day with work, otherwise the latest one
            today = timezone.localdate()
            chosen = next((d["date"] for d in days if d["date"] >= today), days[-1]["date"] if days else today)

        start = None
        if request.query_params.get("latitude") and request.query_params.get("longitude"):
            start = (number(request.query_params, "longitude", 180), number(request.query_params, "latitude", 90))

        stops, not_located = [], []
        for p in homes.filter(preferred_date=chosen).select_related("citizen").order_by("accepted_at", "id"):
            self.add(stops, not_located, p, "citizen", p.citizen)
        for p in shops.filter(date=chosen).select_related("business").order_by("accepted_at", "id"):
            self.add(stops, not_located, p, "business", p.business)
        if len(stops) > MAX_STOPS:
            raise ValidationError({"detail": f"A route can have {MAX_STOPS} stops at most."})
        data = plan(stops, start) if stops else None
        return Response({"date": chosen, "days": days, "route": data, "not_located": not_located})

    @staticmethod
    def add(stops, not_located, pickup, kind, person):
        stop = {"kind": kind, "id": pickup.pk, "name": person.username, "phone": person.phone,
                "address": pickup.address, "time_slot": pickup.time_slot}
        if pickup.location:
            stops.append({**stop, "longitude": pickup.location.x, "latitude": pickup.location.y})
        else:
            not_located.append(stop)
