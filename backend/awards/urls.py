from django.urls import path
from . import views

urlpatterns = [
    path("", views.AwardsView.as_view(), name="awards"),
    path("rankings/", views.RankingsView.as_view(), name="rankings"),
    path("editions/<int:year>/", views.EditionView.as_view(), name="award_edition"),
    path("certificates/<str:code>/", views.CertificateView.as_view(), name="certificate"),
    path("report/", views.ReportView.as_view(), name="impact_report"),
]
