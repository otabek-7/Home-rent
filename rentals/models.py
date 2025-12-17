from __future__ import annotations

import base64

from django.conf import settings
from django.db import models
from django.contrib.auth import get_user_model

User = get_user_model()


class RentalListing(models.Model):
    STATUS_PENDING = "pending"
    STATUS_ACCEPTED = "accepted"
    STATUS_DECLINED = "declined"

    STATUS_CHOICES = (
        (STATUS_PENDING, "Pending review"),
        (STATUS_ACCEPTED, "Accepted"),
        (STATUS_DECLINED, "Declined"),
    )

    title = models.CharField(max_length=200)
    district = models.CharField(max_length=100)
    metro = models.CharField(max_length=120, blank=True)
    location = models.CharField(max_length=255, blank=True)
    price = models.PositiveIntegerField()
    area = models.PositiveIntegerField()
    rooms = models.PositiveSmallIntegerField()
    verified_owner = models.BooleanField(default=False)
    photo_data = models.BinaryField(blank=True, null=True)
    photo_content_type = models.CharField(max_length=100, blank=True)
    photo_name = models.CharField(max_length=255, blank=True)
    photo_url = models.URLField(blank=True)
    description = models.TextField(blank=True)
    contact = models.CharField(max_length=160)
    email = models.EmailField(blank=True)
    status = models.CharField(
        max_length=20, choices=STATUS_CHOICES, default=STATUS_PENDING
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("-created_at",)

    def __str__(self) -> str:  # pragma: no cover - admin/debug helper
        return f"{self.title} ({self.district})"

    @property
    def main_image(self) -> str:
        placeholder = (
            "https://images.unsplash.com/photo-1505691938895-1758d7feb511"
            "?auto=format&fit=crop&w=900&q=80"
        )
        related_photo = self.photos.first()
        if related_photo:
            return related_photo.display_url
        if self.photo_data and self.photo_content_type:
            encoded = base64.b64encode(self.photo_data).decode()
            return f"data:{self.photo_content_type};base64,{encoded}"
        return self.photo_url or placeholder


class ListingPhoto(models.Model):
    listing = models.ForeignKey(
        RentalListing, on_delete=models.CASCADE, related_name="photos"
    )
    image_data = models.BinaryField(blank=True, null=True)
    image_content_type = models.CharField(max_length=100, blank=True)
    image_name = models.CharField(max_length=255, blank=True)
    url = models.URLField(blank=True)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("id",)

    def __str__(self) -> str:  # pragma: no cover - admin helper
        return f"Photo for {self.listing_id}"

    @property
    def display_url(self) -> str:
        if self.image_data and self.image_content_type:
            encoded = base64.b64encode(self.image_data).decode()
            return f"data:{self.image_content_type};base64,{encoded}"
        return self.url


class UserComment(models.Model):
    name = models.CharField(max_length=80, blank=True)
    message = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("-created_at",)

    def __str__(self) -> str:  # pragma: no cover - admin/debug helper
        return f"{self.name or 'Guest'}: {self.message[:30]}"


class Profile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="profile")
    avatar = models.ImageField(upload_to="avatars/", blank=True, null=True)

    def __str__(self) -> str:  # pragma: no cover
        return f"Profile of {self.user}"


class Wish(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="wishes")
    listing = models.ForeignKey(RentalListing, on_delete=models.CASCADE, related_name="wishes")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("user", "listing")
        ordering = ("-created_at",)

    def __str__(self) -> str:  # pragma: no cover
        return f"{self.user} -> {self.listing}"
