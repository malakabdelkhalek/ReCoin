from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/users/", include("users.urls")),
    path("api/waste/", include("waste.urls")),
    path("api/locations/", include("locations.urls")),
    path("api/pickups/", include("pickups.urls")),
    path("api/rewards/", include("rewards.urls")),
    path("api/notifications/", include("notifications.urls")),
    path("api/business/", include("business.urls")),
    path("api/lots/", include("lots.urls")),
    path("api/analytics/", include("analytics.urls")),
    path("api/awards/", include("awards.urls")),
    # Swagger
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
