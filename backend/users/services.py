from notifications.services import notify


def approve_account(user):
    """Approve one account and tell its owner. Used by the API and by the Django admin."""
    user.is_approved = True
    user.save(update_fields=["is_approved"])
    notify(user, "account", "Your account has been approved. Welcome to ReCoin!", "/profile")
