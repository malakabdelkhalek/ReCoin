from django.urls import path
from . import views

urlpatterns = [
    # Citizen
    path("wallet/", views.WalletView.as_view(), name="wallet"),
    path("offers/", views.OfferListView.as_view(), name="offers"),
    path("offers/<int:pk>/redeem/", views.RedeemOfferView.as_view(), name="redeem_offer"),
    path("coupons/", views.MyCouponsView.as_view(), name="my_coupons"),
    # Business
    path("business/offers/", views.BusinessOfferListCreateView.as_view(), name="business_offers"),
    path("business/offers/<int:pk>/", views.BusinessOfferDetailView.as_view(), name="business_offer"),
    path("business/coupons/", views.BusinessCouponListView.as_view(), name="business_coupons"),
    path("business/coupons/lookup/", views.CouponLookupView.as_view(), name="coupon_lookup"),
    path("business/coupons/use/", views.UseCouponView.as_view(), name="coupon_use"),
]
