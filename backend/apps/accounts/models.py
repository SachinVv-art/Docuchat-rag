"""
DocuChat AI — Accounts App: Custom User Model
Implements: USER schema from gemini.md
Enforces: RULE-005 (rate limiting fields)
"""
import uuid
from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """Custom user with plan + usage tracking."""

    class Plan(models.TextChoices):
        FREE = 'free', 'Free'
        PRO = 'pro', 'Pro'

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    email = models.EmailField(unique=True)
    full_name = models.CharField(max_length=255, blank=True)
    plan = models.CharField(max_length=10, choices=Plan.choices, default=Plan.FREE)
    monthly_messages = models.IntegerField(default=0, help_text='Messages used this month')
    storage_used_bytes = models.BigIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    # Use email as the login field
    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['username', 'full_name']

    class Meta:
        db_table = 'users'
        verbose_name = 'User'
        verbose_name_plural = 'Users'

    def __str__(self):
        return self.email

    @property
    def storage_used_mb(self):
        return round(self.storage_used_bytes / (1024 * 1024), 2)

    def can_send_message(self):
        """Check if user is within monthly message limit (RULE-005)."""
        from django.conf import settings
        if self.plan == self.Plan.PRO:
            return True
        return self.monthly_messages < settings.DOCUCHAT['FREE_TIER_MONTHLY_MESSAGES']

    def can_upload(self, file_size_bytes):
        """Check if user has storage quota for this upload."""
        from django.conf import settings
        if self.plan == self.Plan.PRO:
            return True
        max_bytes = settings.DOCUCHAT['FREE_TIER_STORAGE_MB'] * 1024 * 1024
        return (self.storage_used_bytes + file_size_bytes) <= max_bytes
