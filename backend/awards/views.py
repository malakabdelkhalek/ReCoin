from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework.exceptions import NotFound, ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from users.permissions import IsAdmin, IsApproved
from . import services
from .models import Award, AwardEdition


class RankingsView(APIView):
    """US21 — GET ?period=month|year: the first ten of each category, and the reader's own place."""
    permission_classes = [IsApproved]

    def get(self, request):
        period = request.query_params.get("period", "year")
        if period not in ("month", "year"):
            raise ValidationError({"detail": "Choose month or year."})
        return Response(services.rankings(period, request.user))


def award_data(category, winner, area, kg, viewer, code=None):
    is_admin = viewer.role == "admin"
    can_open = code and (is_admin or winner is None or winner == viewer or services.public_name(winner))
    return {
        "category": category, "kg": kg, "code": code if can_open else None,
        "name": area or (services.public_name(winner, viewer) or (winner.username if is_admin else None)),
        "public": bool(area or services.public_name(winner)),
    }


class AwardsView(APIView):
    """US21 — GET: the published awards, the latest year first."""
    permission_classes = [IsApproved]

    def get(self, request):
        editions = AwardEdition.objects.prefetch_related("awards__winner__business_profile")
        return Response([{
            "year": e.year, "published_at": e.published_at,
            "awards": [award_data(a.category, a.winner, a.area, a.kg, request.user, a.code) for a in e.awards.all()],
        } for e in editions])


class EditionView(APIView):
    """US21, admin — GET: who would win; POST: publish; DELETE: take the publication back."""
    permission_classes = [IsAdmin]

    def get(self, request, year):
        services.check_year(year)
        edition = AwardEdition.objects.filter(year=year).first()
        if edition:
            rows = [(a.category, a.winner, a.area, a.kg, a.code)
                    for a in edition.awards.select_related("winner__business_profile")]
        else:
            rows = [(*w, None) for w in services.winners(year)]
        users = [r[1] for r in rows if r[1]]
        return Response({
            "year": year, "published_at": edition.published_at if edition else None,
            "finished": year < timezone.localdate().year,
            "simulated": any(u.username.startswith(services.SIMULATED) for u in users),
            "awards": [award_data(c, w, area, kg, request.user, code) for c, w, area, kg, code in rows],
        })

    def post(self, request, year):
        services.publish(year, request.user)
        return self.get(request, year)

    def delete(self, request, year):
        services.cancel_edition(year)
        return self.get(request, year)


class CertificateView(APIView):
    """US21 — the certificate of one award: the winner, an admin, or anyone if the name is public."""
    permission_classes = [IsApproved]

    def get(self, request, code):
        award = get_object_or_404(Award.objects.select_related("edition", "winner__business_profile"), code=code)
        data = award_data(award.category, award.winner, award.area, award.kg, request.user, award.code)
        if data["code"] is None:
            raise NotFound()
        return Response({**data, "year": award.edition.year, "published_at": award.edition.published_at,
                         "simulated": bool(award.winner and award.winner.username.startswith(services.SIMULATED))})


class ReportView(APIView):
    """Impact report — GET ?year=2026&area=Ariana. Anonymous totals, made to be printed or shared."""
    permission_classes = [IsAdmin]

    def get(self, request):
        year = request.query_params.get("year", str(timezone.localdate().year))
        if not year.isdigit() or len(year) != 4:
            raise ValidationError({"detail": "This year is not valid."})
        return Response(services.report(int(year), request.query_params.get("area") or None))
