from .models import Notification


def notify(user, kind, message, link=""):
    """Create one notification. Called by the system after each important event."""
    return Notification.objects.create(user=user, kind=kind, message=message, link=link)


def notify_many(users, kind, message, link=""):
    """Send the same notification to several users in one query."""
    Notification.objects.bulk_create(
        [Notification(user=u, kind=kind, message=message, link=link) for u in users]
    )
