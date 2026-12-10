from django.urls import path
from . import views

urlpatterns = [
    path("profile/", views.MyProfileView.as_view(), name="business_profile"),
    path("schedules/", views.ScheduleListCreateView.as_view(), name="schedules"),
    path("schedules/<int:pk>/", views.ScheduleDetailView.as_view(), name="schedule"),
    path("pickups/", views.BusinessPickupListView.as_view(), name="business_pickups"),
    path("pickups/bulky/", views.BulkyPickupCreateView.as_view(), name="bulky_pickup"),
    path("pickups/<int:pk>/accept/", views.AcceptBusinessPickupView.as_view(), name="business_pickup_accept"),
    path("pickups/<int:pk>/cancel/", views.CancelBusinessPickupView.as_view(), name="business_pickup_cancel"),
    path("pickups/<int:pk>/complete/", views.CompleteBusinessPickupView.as_view(), name="business_pickup_complete"),
    path("eco-points/", views.EcoPointsView.as_view(), name="eco_points"),
    path("visibility/", views.BuyVisibilityView.as_view(), name="buy_visibility"),
    path("directory/", views.DirectoryView.as_view(), name="directory"),
    path("banners/", views.BannerListView.as_view(), name="banners"),
]
