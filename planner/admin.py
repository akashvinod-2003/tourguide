from django.contrib import admin

from .models import Booking, ChatMessage, ChatSession, Destination, PackageDay, StaffPresence


@admin.register(Destination)
class DestinationAdmin(admin.ModelAdmin):
    list_display = ("name", "interest_type", "ideal_days", "base_cost_per_day", "active", "created_by")
    list_filter = ("interest_type", "pace", "active")
    search_fields = ("name", "travel_mode", "highlights")
    ordering = ("name",)

    def save_model(self, request, obj, form, change):
        if not obj.created_by:
            obj.created_by = request.user
        super().save_model(request, obj, form, change)


@admin.register(PackageDay)
class PackageDayAdmin(admin.ModelAdmin):
    list_display = ("destination", "day_number", "title", "is_starred")
    list_filter = ("is_starred",)
    search_fields = ("destination__name", "title", "description")
    ordering = ("destination", "day_number")


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ("destination", "user", "days", "total_cost", "status", "created_at")
    list_filter = ("status",)
    search_fields = ("destination__name", "user__username")
    ordering = ("-created_at",)


@admin.register(ChatSession)
class ChatSessionAdmin(admin.ModelAdmin):
    list_display = ("destination", "user", "assigned_staff", "status", "updated_at")
    list_filter = ("status",)
    search_fields = ("destination__name", "user__username", "assigned_staff__username")
    ordering = ("-updated_at",)


@admin.register(ChatMessage)
class ChatMessageAdmin(admin.ModelAdmin):
    list_display = ("session", "sender_role", "sender", "created_at")
    list_filter = ("sender_role",)
    search_fields = ("session__destination__name", "sender__username", "text")
    ordering = ("-created_at",)


@admin.register(StaffPresence)
class StaffPresenceAdmin(admin.ModelAdmin):
    list_display = ("user", "last_seen")
    search_fields = ("user__username",)
