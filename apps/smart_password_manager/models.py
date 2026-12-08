from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class SmartPassword(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='smart_passwords',
        blank=True,
        null=True,
    )
    description = models.CharField(max_length=255, verbose_name='description')
    length = models.PositiveSmallIntegerField(
        default=16,
        validators=[
            MinValueValidator(12, message='Password length must be at least 12 characters'),
            MaxValueValidator(100, message='Password length cannot exceed 100 characters'),
        ],
    )
    public_key = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', 'created_at'], name='smart_pass_user_created_idx'),
            models.Index(fields=['public_key'], name='smart_pass_public_key_idx'),
            models.Index(fields=['description'], name='smart_pass_descr_idx'),
        ]

    def __str__(self):
        return self.description
