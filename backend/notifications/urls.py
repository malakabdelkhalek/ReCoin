from django.urls import path
from .views import NotificationListView, UnreadCountView, MarkReadView, MarkAllReadView

urlpatterns = [
    path("", NotificationListView.as_view(), name="notifications"),
    path("unread-count/", UnreadCountView.as_view(), name="notifications_unread"),
    path("<int:pk>/read/", MarkReadView.as_view(), name="notification_read"),
    path("read-all/", MarkAllReadView.as_view(), name="notifications_read_all"),
]
