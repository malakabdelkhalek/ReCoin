from rest_framework import serializers
from django.contrib.auth.password_validation import validate_password
from .models import User


class UniqueEmailMixin:
    """One account per email address, ignoring upper/lower case."""

    def validate_email(self, value):
        value = value.strip().lower()
        others = User.objects.filter(email__iexact=value)
        if self.instance:
            others = others.exclude(pk=self.instance.pk)
        if others.exists():
            raise serializers.ValidationError("An account already uses this email.")
        return value


class RegisterSerializer(UniqueEmailMixin, serializers.ModelSerializer):
    # Admin accounts are never created from the public sign-up page
    role = serializers.ChoiceField(
        choices=[c for c in User.Role.choices if c[0] != User.Role.ADMIN], default=User.Role.CITIZEN
    )
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, validators=[validate_password])

    class Meta:
        model = User
        fields = ["id", "username", "email", "password", "role", "phone", "address"]

    def create(self, validated_data):
        # Use create_user so the password is properly hashed
        return User.objects.create_user(**validated_data)


class UserProfileSerializer(UniqueEmailMixin, serializers.ModelSerializer):
    email = serializers.EmailField(required=False)

    class Meta:
        model = User
        fields = ["id", "username", "email", "role", "phone", "address", "is_approved", "show_in_rankings"]
        # These fields must not be changed through the profile endpoint
        read_only_fields = ["id", "role", "is_approved"]


class AdminUserSerializer(serializers.ModelSerializer):
    """Used by admins to list and approve accounts."""
    class Meta:
        model = User
        fields = ["id", "username", "email", "role", "phone", "is_approved", "date_joined"]
        read_only_fields = ["id", "username", "email", "role", "date_joined"]
