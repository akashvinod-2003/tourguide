from django.db import models


class Destination(models.Model):
    INTEREST_CHOICES = [
        ("beach", "Beach"),
        ("hill", "Hill"),
        ("heritage", "Heritage"),
        ("adventure", "Adventure"),
        ("city", "City"),
    ]

    PACE_CHOICES = [
        ("relaxed", "Relaxed"),
        ("balanced", "Balanced"),
        ("fast", "Fast"),
    ]

    name = models.CharField(max_length=120)
    interest_type = models.CharField(max_length=20, choices=INTEREST_CHOICES)
    base_cost_per_day = models.PositiveIntegerField()
    ideal_days = models.PositiveIntegerField()
    pace = models.CharField(max_length=20, choices=PACE_CHOICES)
    travel_mode = models.CharField(max_length=80)
    highlights = models.TextField(help_text="Comma-separated list of highlights")
    hotel_name = models.CharField(max_length=120)
    hotel_price_per_night = models.PositiveIntegerField()
    hotel_rating = models.DecimalField(max_digits=3, decimal_places=1)
    food_tips = models.CharField(max_length=200)
    safety_tips = models.CharField(max_length=200)
    active = models.BooleanField(default=True)
    created_by = models.ForeignKey(
        "auth.User",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_packages",
    )

    class Meta:
        ordering = ["name"]
        verbose_name = "Package"
        verbose_name_plural = "Packages"

    def __str__(self) -> str:
        return self.name


class PackageDay(models.Model):
    destination = models.ForeignKey(
        Destination, on_delete=models.CASCADE, related_name="days"
    )
    day_number = models.PositiveIntegerField()
    title = models.CharField(max_length=120)
    description = models.TextField(blank=True)
    is_starred = models.BooleanField(default=False)

    class Meta:
        ordering = ["day_number"]
        unique_together = ("destination", "day_number")

    def __str__(self) -> str:
        return f"{self.destination.name} - Day {self.day_number}"


class Booking(models.Model):
    STATUS_CHOICES = [
        ("pending", "Pending (Offline Payment)"),
        ("confirmed", "Confirmed"),
        ("cancelled", "Cancelled"),
    ]

    user = models.ForeignKey("auth.User", on_delete=models.CASCADE, related_name="bookings")
    destination = models.ForeignKey(
        Destination, on_delete=models.CASCADE, related_name="bookings"
    )
    days = models.PositiveIntegerField()
    total_cost = models.PositiveIntegerField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="pending")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.destination.name} ({self.user.username})"


class ChatSession(models.Model):
    STATUS_CHOICES = [
        ("open", "Open"),
        ("closed", "Closed"),
    ]

    user = models.ForeignKey("auth.User", on_delete=models.CASCADE, related_name="chat_sessions")
    destination = models.ForeignKey(
        Destination, on_delete=models.CASCADE, related_name="chat_sessions"
    )
    assigned_staff = models.ForeignKey(
        "auth.User",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="assigned_chats",
    )
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="open")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at"]

    def __str__(self) -> str:
        return f"{self.user.username} - {self.destination.name}"


class ChatMessage(models.Model):
    ROLE_CHOICES = [
        ("user", "User"),
        ("staff", "Staff"),
    ]

    session = models.ForeignKey(ChatSession, on_delete=models.CASCADE, related_name="messages")
    sender = models.ForeignKey(
        "auth.User", on_delete=models.SET_NULL, null=True, blank=True, related_name="chat_messages"
    )
    sender_role = models.CharField(max_length=10, choices=ROLE_CHOICES)
    text = models.TextField(max_length=600)
    created_at = models.DateTimeField(auto_now_add=True)
    read_by_staff = models.BooleanField(default=False)
    read_by_user = models.BooleanField(default=False)

    class Meta:
        ordering = ["created_at"]

    def __str__(self) -> str:
        return f"{self.session_id} - {self.sender_role}"


class StaffPresence(models.Model):
    user = models.OneToOneField("auth.User", on_delete=models.CASCADE, related_name="presence")
    last_seen = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Staff Presence"
        verbose_name_plural = "Staff Presence"

    def __str__(self) -> str:
        return self.user.username
