from django.urls import path
from . import views

urlpatterns = [
    path("impact/", views.ImpactView.as_view(), name="impact"),
    path("refresh/", views.RefreshView.as_view(), name="analytics_refresh"),
    path("forecasts/", views.ForecastView.as_view(), name="forecasts"),
    path("route/", views.RouteView.as_view(), name="collector_route"),
    path("alerts/", views.AlertListView.as_view(), name="alerts"),
    path("alerts/<int:pk>/review/", views.ReviewAlertView.as_view(), name="alert_review"),
]
