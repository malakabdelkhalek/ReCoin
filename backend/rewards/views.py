from django.db.models import Q
from django.utils import timezone
from rest_framework import generics, status
from rest_framework.response import Response
from rest_framework.views import APIView

from notifications.services import notify_many
from users.models import User
from users.permissions import IsBusiness, IsCitizen
from .models import CoinTransaction, Coupon, Offer
from .serializers import CoinTransactionSerializer, CouponSerializer, OfferSerializer
from .services import get_balance, qr_code_for, redeem_offer, use_coupon


class WalletView(APIView):
    """Citizen: Coin balance, personal QR code and transaction history."""
    permission_classes = [IsCitizen]

    def get(self, request):
        txs = CoinTransaction.objects.filter(user=request.user)[:100]
        return Response({
            "balance": get_balance(request.user),
            "qr_code": qr_code_for(request.user),
            "transactions": CoinTransactionSerializer(txs, many=True).data,
        })


class OfferListView(generics.ListAPIView):
    """Citizen: all offers currently available."""
    serializer_class = OfferSerializer
    permission_classes = [IsCitizen]

    def get_queryset(self):
        today = timezone.localdate()
        return (
            Offer.objects.filter(is_active=True, business__is_approved=True)
            .filter(Q(valid_until__isnull=True) | Q(valid_until__gte=today))
            .filter(Q(stock__isnull=True) | Q(stock__gt=0))
            .select_related("business").with_redeemed_count()
        )


class RedeemOfferView(APIView):
    permission_classes = [IsCitizen]

    def post(self, request, pk):
        coupon = redeem_offer(request.user, pk)
        return Response(CouponSerializer(coupon).data, status=status.HTTP_201_CREATED)


class MyCouponsView(generics.ListAPIView):
    serializer_class = CouponSerializer
    permission_classes = [IsCitizen]

    def get_queryset(self):
        return Coupon.objects.filter(citizen=self.request.user).select_related("offer__business")


# ---------- Business side ----------

class BusinessOfferListCreateView(generics.ListCreateAPIView):
    """Business: list and create its own offers."""
    serializer_class = OfferSerializer
    permission_classes = [IsBusiness]

    def get_queryset(self):
        return Offer.objects.filter(business=self.request.user).select_related("business").with_redeemed_count()

    def perform_create(self, serializer):
        offer = serializer.save(business=self.request.user)
        # Tell every citizen there is a new offer
        notify_many(
            User.objects.filter(role=User.Role.CITIZEN, is_active=True), "offer",
            f"New offer from {self.request.user.username}: “{offer.title}” for {offer.coin_cost} Coins.",
            "/offers",
        )


class BusinessOfferDetailView(generics.RetrieveUpdateAPIView):
    """Business: edit or deactivate one of its offers."""
    serializer_class = OfferSerializer
    permission_classes = [IsBusiness]

    def get_queryset(self):
        return Offer.objects.filter(business=self.request.user).select_related("business").with_redeemed_count()


class BusinessCouponListView(generics.ListAPIView):
    """Business: coupons redeemed on its offers."""
    serializer_class = CouponSerializer
    permission_classes = [IsBusiness]

    def get_queryset(self):
        return Coupon.objects.filter(offer__business=self.request.user).select_related(
            "offer__business", "citizen"
        )


class CouponLookupView(APIView):
    """Business: check a coupon code before accepting it."""
    permission_classes = [IsBusiness]

    def get(self, request):
        code = request.query_params.get("code", "").strip().upper()
        coupon = Coupon.objects.filter(code=code, offer__business=request.user).first()
        if not coupon:
            return Response({"detail": "Coupon not found for your business."},
                            status=status.HTTP_404_NOT_FOUND)
        return Response(CouponSerializer(coupon).data)


class UseCouponView(APIView):
    """Business: mark a coupon as used."""
    permission_classes = [IsBusiness]

    def post(self, request):
        coupon = use_coupon(request.user, request.data.get("code", ""))
        return Response(CouponSerializer(coupon).data)
