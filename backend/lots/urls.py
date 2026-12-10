from django.urls import path
from . import views

urlpatterns = [
    path("", views.LotListCreateView.as_view(), name="lots"),
    path("items/", views.AvailableItemsView.as_view(), name="lot_items"),
    path("needs/", views.MaterialNeedListCreateView.as_view(), name="needs"),
    path("needs/<int:pk>/", views.MaterialNeedDetailView.as_view(), name="need"),
    path("orders/", views.OrderListCreateView.as_view(), name="orders"),
    path("orders/<int:pk>/", views.OrderDetailView.as_view(), name="order"),
    path("orders/<int:pk>/deliver/", views.DeliverOrderView.as_view(), name="order_deliver"),
    path("orders/<int:pk>/cancel/", views.CancelOrderView.as_view(), name="order_cancel"),
]
