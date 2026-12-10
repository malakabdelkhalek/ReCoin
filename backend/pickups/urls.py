from django.urls import path
from . import views

urlpatterns = [
    path("requests/", views.PickupRequestListCreateView.as_view(), name="pickup_requests"),
    path("requests/<int:pk>/accept/", views.AcceptPickupView.as_view(), name="pickup_accept"),
    path("requests/<int:pk>/cancel/", views.CancelPickupView.as_view(), name="pickup_cancel"),
    path("scan/", views.ScanQRView.as_view(), name="scan_qr"),
    path("collections/", views.CollectionListCreateView.as_view(), name="collections"),
]
