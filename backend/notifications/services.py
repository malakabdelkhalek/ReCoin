from .models import Notification


MAX_MESSAGE = Notification._meta.get_field("message").max_length


def shorten(text, limit=MAX_MESSAGE):
    """Cut a text that is too long for its column instead of crashing the request."""
    return text if len(text) <= limit else text[: limit - 1] + "…"


def notify(user, kind, message, link=""):
    """Create one notification. Called by the system after each important event."""
    return Notification.objects.create(user=user, kind=kind, message=shorten(message), link=link)


def notify_many(users, kind, message, link=""):
    """Send the same notification to several users in one query."""
    message = shorten(message)
    Notification.objects.bulk_create(
        [Notification(user=u, kind=kind, message=message, link=link) for u in users]
    )
