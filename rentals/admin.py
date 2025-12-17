from django.contrib import admin

from .models import RentalListing, ListingPhoto, UserComment


class ListingPhotoInline(admin.TabularInline):
    model = ListingPhoto
    extra = 0
    fields = ("url", "uploaded_at")
    readonly_fields = ("uploaded_at",)


@admin.register(RentalListing)
class RentalListingAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "district",
        "price",
        "rooms",
        "status",
        "verified_owner",
        "created_at",
    )
    list_filter = ("status", "district", "verified_owner", "created_at")
    search_fields = ("title", "district", "metro", "contact", "email")
    actions = ("mark_accepted", "mark_declined", "mark_pending")
    readonly_fields = ("created_at",)
    inlines = [ListingPhotoInline]

    @admin.action(description="Mark as accepted")
    def mark_accepted(self, request, queryset):
        updated = queryset.update(status=RentalListing.STATUS_ACCEPTED)
        self.message_user(request, f"{updated} listing(s) accepted.")

    @admin.action(description="Mark as declined")
    def mark_declined(self, request, queryset):
        updated = queryset.update(status=RentalListing.STATUS_DECLINED)
        self.message_user(request, f"{updated} listing(s) declined.")

    @admin.action(description="Move back to pending")
    def mark_pending(self, request, queryset):
        updated = queryset.update(status=RentalListing.STATUS_PENDING)
        self.message_user(request, f"{updated} listing(s) set to pending.")


@admin.register(UserComment)
class UserCommentAdmin(admin.ModelAdmin):
    list_display = ("name_display", "message_preview", "created_at")
    search_fields = ("name", "message")
    list_filter = ("created_at",)
    readonly_fields = ("created_at",)

    def name_display(self, obj):
        return obj.name or "Anonymous"

    name_display.short_description = "Name"

    def message_preview(self, obj):
        return (obj.message or "")[:80]

    message_preview.short_description = "Comment"
