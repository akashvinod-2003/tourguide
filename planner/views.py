from __future__ import annotations

from datetime import timedelta
from typing import Dict, List, Optional

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required, user_passes_test
from django.db.models import Count, Q
from django.http import HttpRequest, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_GET, require_POST

from .forms import DestinationForm, PackageDayForm, PlannerForm, SignUpForm
from .models import (
    Booking,
    ChatMessage,
    ChatSession,
    Destination,
    PackageDay,
    StaffPresence,
)

ONLINE_WINDOW = timedelta(minutes=2)


def format_inr(value: float) -> str:
    return f"INR {value:,.0f}"


def split_highlights(text: str, fallback: str) -> List[str]:
    parts = [item.strip() for item in text.split(",")]
    items = [item for item in parts if item]
    return items if items else [fallback]


def serialize_destination(destination: Destination) -> Dict:
    highlights = split_highlights(destination.highlights, destination.name)
    return {
        "id": str(destination.pk),
        "name": destination.name,
        "type": destination.interest_type,
        "base_cost_per_day": destination.base_cost_per_day,
        "ideal_days": destination.ideal_days,
        "pace": destination.pace,
        "travel_mode": destination.travel_mode,
        "highlights": highlights,
        "hotel": {
            "name": destination.hotel_name,
            "price_per_night": destination.hotel_price_per_night,
            "rating": float(destination.hotel_rating),
        },
        "food_tips": destination.food_tips,
        "safety_tips": destination.safety_tips,
    }


def load_destinations() -> List[Dict]:
    return [
        serialize_destination(dest)
        for dest in Destination.objects.filter(active=True, created_by__isnull=False).order_by(
            "name"
        )
    ]


def score_destination(place: Dict, prefs: Dict) -> Dict:
    days = prefs.get("days") or place["ideal_days"]
    daily_cost = place["base_cost_per_day"] + place["hotel"]["price_per_night"]
    budget = prefs.get("budget")
    within_budget = True
    budget_per_day = None

    if budget:
        budget_per_day = budget / days
        within_budget = daily_cost <= budget_per_day

    score = 0
    if place["type"] == prefs["interest"]:
        score += 4
    if budget and within_budget:
        score += 2
    if prefs.get("days"):
        day_diff = abs(place["ideal_days"] - prefs["days"])
        score += max(0, 3 - day_diff)
    if place["pace"] == prefs["pace"]:
        score += 1

    return {
        "score": score,
        "within_budget": within_budget,
        "daily_cost": daily_cost,
        "budget_per_day": budget_per_day,
        "trip_days": days,
    }


def build_reasons(place: Dict, prefs: Dict) -> List[str]:
    reasons = []
    if place["type"] == prefs["interest"]:
        reasons.append("Matches your interest")
    if prefs.get("budget") and place["within_budget"]:
        reasons.append("Fits your budget per day")
    if prefs.get("days"):
        if abs(place["ideal_days"] - prefs["days"]) <= 1:
            reasons.append("Good for this duration")
    else:
        reasons.append(f"Suggested {place['ideal_days']} days")
    if place["pace"] == prefs["pace"]:
        reasons.append("Matches your pace")
    return reasons


def get_recommendations(prefs: Dict, destinations: List[Dict]) -> List[Dict]:
    scored = []
    for place in destinations:
        details = score_destination(place, prefs)
        scored.append({**place, **details})

    if prefs.get("budget"):
        within_budget = [place for place in scored if place["within_budget"]]
        list_to_use = within_budget if within_budget else scored
    else:
        list_to_use = scored

    ranked = sorted(list_to_use, key=lambda item: item["score"], reverse=True)[:3]

    for place in ranked:
        place["total_cost"] = place["daily_cost"] * place["trip_days"]
        place["total_cost_label"] = format_inr(place["total_cost"])
        place["reasons"] = build_reasons(place, prefs)
        place["daily_cost_label"] = format_inr(place["daily_cost"])
        place["hotel_rating_label"] = f"{place['hotel']['rating']:.1f}"

    return ranked


def build_itinerary(place: Dict, days: int, pace: str) -> List[Dict]:
    plans = []
    highlights = place["highlights"]
    day_templates = [
        "Arrival and check-in. Evening visit to {spot}.",
        "Morning at {spot}. Try {food}.",
        "Main attraction: {spot}. Sunset walk.",
        "Cultural stop at {spot}. Local shopping.",
        "Relaxed day at {spot}.",
    ]

    for idx in range(days):
        spot = highlights[idx % len(highlights)]
        template = day_templates[idx % len(day_templates)]
        if idx == days - 1:
            template = "Breakfast and departure."
        line = template.replace("{spot}", spot).replace("{food}", place["food_tips"])
        pace_note = ""
        if pace == "fast":
            pace_note = "Add an extra stop if time permits."
        elif pace == "relaxed":
            pace_note = "Keep evenings free."
        plans.append({"day": idx + 1, "line": line, "pace_note": pace_note})

    return plans


def select_package_days(package_days: List[PackageDay], requested_days: int) -> List[PackageDay]:
    if requested_days >= len(package_days):
        return list(package_days)
    starred = [day for day in package_days if day.is_starred]
    non_starred = [day for day in package_days if not day.is_starred]
    selected = starred[:requested_days]
    if len(selected) < requested_days:
        selected += non_starred[: requested_days - len(selected)]
    return sorted(selected, key=lambda day: day.day_number)


def build_package_itinerary(
    destination: Destination, place: Dict, days: int, pace: str
) -> List[Dict]:
    package_days = list(destination.days.order_by("day_number"))
    if not package_days:
        return build_itinerary(place, days, pace)

    selected_days = select_package_days(package_days, days)
    plans = []
    for idx, package_day in enumerate(selected_days, start=1):
        title = package_day.title.strip()
        description = package_day.description.strip()
        if description:
            line = f"{title}: {description}" if title else description
        else:
            line = title or f"Day {package_day.day_number} highlights."
        plans.append(
            {
                "day": idx,
                "line": line,
                "pace_note": "",
                "starred": package_day.is_starred,
            }
        )

    extra_days = days - len(selected_days)
    if extra_days > 0:
        for _ in range(extra_days):
            pace_note = ""
            if pace == "fast":
                pace_note = "Add an extra stop if time permits."
            elif pace == "relaxed":
                pace_note = "Keep evenings free."
            plans.append(
                {
                    "day": len(plans) + 1,
                    "line": "Open day for add-ons or rest.",
                    "pace_note": pace_note,
                    "starred": False,
                }
            )

    return plans


def build_itinerary_for_place(place: Dict, days: int, pace: str) -> List[Dict]:
    destination = Destination.objects.filter(pk=place["id"]).first()
    if not destination:
        return build_itinerary(place, days, pace)
    return build_package_itinerary(destination, place, days, pace)


def touch_staff_presence(user) -> None:
    StaffPresence.objects.update_or_create(user=user, defaults={"last_seen": timezone.now()})


def get_online_staff_ids() -> List[int]:
    threshold = timezone.now() - ONLINE_WINDOW
    return list(
        StaffPresence.objects.filter(
            last_seen__gte=threshold, user__is_staff=True, user__is_active=True
        ).values_list("user_id", flat=True)
    )


def get_staff_load_map(staff_ids: List[int]) -> Dict[int, int]:
    load = {staff_id: 0 for staff_id in staff_ids}
    if not staff_ids:
        return load
    counts = (
        ChatSession.objects.filter(assigned_staff_id__in=staff_ids, status="open")
        .values("assigned_staff_id")
        .annotate(count=Count("id"))
    )
    for row in counts:
        load[row["assigned_staff_id"]] = row["count"]
    return load


def assign_staff_to_session(session: ChatSession, online_staff_ids: Optional[List[int]] = None) -> None:
    if session.assigned_staff_id:
        return
    staff_ids = online_staff_ids if online_staff_ids is not None else get_online_staff_ids()
    if not staff_ids:
        return
    load = get_staff_load_map(staff_ids)
    chosen_id = min(load, key=lambda staff_id: (load[staff_id], staff_id))
    session.assigned_staff_id = chosen_id
    session.updated_at = timezone.now()
    session.save(update_fields=["assigned_staff", "updated_at"])


def assign_unassigned_sessions(online_staff_ids: List[int]) -> None:
    if not online_staff_ids:
        return
    load = get_staff_load_map(online_staff_ids)
    sessions = ChatSession.objects.filter(status="open", assigned_staff__isnull=True).order_by(
        "created_at"
    )
    for session in sessions:
        chosen_id = min(load, key=lambda staff_id: (load[staff_id], staff_id))
        session.assigned_staff_id = chosen_id
        session.updated_at = timezone.now()
        session.save(update_fields=["assigned_staff", "updated_at"])
        load[chosen_id] += 1


def serialize_message(message: ChatMessage, viewer=None) -> Dict:
    sender_name = ""
    if message.sender:
        sender_name = message.sender.get_full_name() or message.sender.username
    can_delete = False
    if viewer and message.sender_id == viewer.id:
        if viewer.is_staff and message.sender_role == "staff":
            can_delete = True
        if not viewer.is_staff and message.sender_role == "user":
            can_delete = True
    return {
        "id": message.id,
        "role": message.sender_role,
        "text": message.text,
        "timestamp": message.created_at.strftime("%I:%M %p"),
        "sender": sender_name,
        "can_delete": can_delete,
    }


def home(request: HttpRequest) -> HttpResponse:
    if request.user.is_authenticated:
        return redirect("staff_portal" if request.user.is_staff else "portal")
    return render(request, "planner/home.html")


def signup(request: HttpRequest) -> HttpResponse:
    if request.user.is_authenticated:
        return redirect("portal")
    form = SignUpForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        login(request, user)
        return redirect("portal")
    return render(request, "registration/signup.html", {"form": form})


@login_required
def portal(request: HttpRequest) -> HttpResponse:
    if request.user.is_staff:
        return redirect("staff_portal")
    destinations = load_destinations()
    prefs = request.session.get("last_prefs")
    plan_form = PlannerForm(initial=prefs) if prefs else PlannerForm()
    recommendations = []
    status = ""

    if request.method == "POST":
        form_type_values = request.POST.getlist("form_type")
        form_type = form_type_values[-1] if form_type_values else "plan"
        if form_type == "plan":
            plan_form = PlannerForm(request.POST)
            if plan_form.is_valid():
                prefs = plan_form.cleaned_data
                recommendations = get_recommendations(prefs, destinations)
                request.session["last_prefs"] = prefs
                if recommendations:
                    within_budget_exists = any(place["within_budget"] for place in recommendations)
                    if prefs.get("budget"):
                        status = (
                            f"Showing top {len(recommendations)} results within your budget."
                            if within_budget_exists
                            else "No perfect matches. Showing closest options above budget."
                        )
                    else:
                        status = f"Showing top {len(recommendations)} results by fit score."
                else:
                    if destinations:
                        status = "No recommendations found. Try a different interest or add a budget."
                    else:
                        status = "No packages available. Add packages in the staff portal."
        elif form_type == "clear":
            request.session.pop("last_prefs", None)
            plan_form = PlannerForm()

    bookings = (
        Booking.objects.filter(user=request.user)
        .select_related("destination")
        .order_by("-created_at")
    )
    chat_sessions = (
        ChatSession.objects.filter(user=request.user, status="open")
        .select_related("destination", "assigned_staff")
        .order_by("-updated_at")
    )

    context = {
        "plan_form": plan_form,
        "recommendations": recommendations,
        "status": status,
        "bookings": bookings,
        "chat_sessions": chat_sessions,
    }
    return render(request, "planner/portal.html", context)


@login_required
@require_POST
def book_package(request: HttpRequest, destination_id: int) -> HttpResponse:
    if request.user.is_staff:
        messages.error(request, "Staff accounts cannot create bookings from the user portal.")
        return redirect("portal")
    return redirect("payment_gateway", destination_id=destination_id)


@login_required
def payment_gateway(request: HttpRequest, destination_id: int) -> HttpResponse:
    if request.user.is_staff:
        messages.error(request, "Staff accounts cannot create bookings from the user portal.")
        return redirect("staff_portal")
    destination = get_object_or_404(Destination, pk=destination_id, active=True)
    prefs = request.session.get("last_prefs") or {}
    days = prefs.get("days") or destination.ideal_days
    daily_cost = destination.base_cost_per_day + destination.hotel_price_per_night
    total_cost = daily_cost * days

    payment_method = "upi"
    errors: List[str] = []

    if request.method == "POST":
        payment_method = (request.POST.get("payment_method") or "").strip()
        fake_processed = request.POST.get("fake_processed")
        if fake_processed != "1":
            errors.append("Payment simulation did not complete. Please try again.")

        if payment_method == "upi":
            upi_id = (request.POST.get("upi_id") or "").strip()
            if not upi_id or "@" not in upi_id:
                errors.append("Enter a valid UPI ID (example: user@bank).")
        elif payment_method == "card":
            card_number = "".join((request.POST.get("card_number") or "").split())
            card_name = (request.POST.get("card_name") or "").strip()
            expiry = (request.POST.get("expiry") or "").strip()
            cvv = (request.POST.get("cvv") or "").strip()
            if not card_name:
                errors.append("Enter the cardholder name.")
            if not card_number.isdigit() or len(card_number) < 12:
                errors.append("Enter a valid card number.")
            if not expiry or "/" not in expiry:
                errors.append("Enter card expiry in MM/YY format.")
            if not cvv.isdigit() or len(cvv) not in (3, 4):
                errors.append("Enter a valid CVV.")
        else:
            errors.append("Select a payment method.")

        if not errors:
            Booking.objects.create(
                user=request.user,
                destination=destination,
                days=days,
                total_cost=total_cost,
                status="confirmed",
            )
            messages.success(request, f"Payment successful for {destination.name}. Booking confirmed.")
            return redirect("portal")

    context = {
        "destination": destination,
        "days": days,
        "daily_cost_label": format_inr(daily_cost),
        "total_cost_label": format_inr(total_cost),
        "payment_method": payment_method,
        "errors": errors,
    }
    return render(request, "planner/payment_gateway.html", context)


@login_required
def package_detail(request: HttpRequest, destination_id: int) -> HttpResponse:
    if request.user.is_staff:
        messages.error(request, "Staff accounts manage packages in the staff portal.")
        return redirect("staff_portal")
    destination = get_object_or_404(
        Destination, pk=destination_id, active=True, created_by__isnull=False
    )
    place = serialize_destination(destination)
    prefs = request.session.get("last_prefs") or {}
    trip_days = prefs.get("days") or destination.ideal_days
    pace = prefs.get("pace") or destination.pace
    daily_cost = destination.base_cost_per_day + destination.hotel_price_per_night
    total_cost = daily_cost * trip_days
    budget = prefs.get("budget")
    within_budget = True
    budget_per_day = None
    if budget:
        budget_per_day = budget / trip_days
        within_budget = daily_cost <= budget_per_day

    context = {
        "destination": destination,
        "place": place,
        "trip_days": trip_days,
        "daily_cost_label": format_inr(daily_cost),
        "total_cost_label": format_inr(total_cost),
        "within_budget": within_budget,
        "budget_per_day_label": format_inr(budget_per_day) if budget_per_day else "",
        "itinerary": build_package_itinerary(destination, place, trip_days, pace),
    }
    return render(request, "planner/package_detail.html", context)


@login_required
@require_POST
def chat_start(request: HttpRequest) -> JsonResponse:
    if request.user.is_staff:
        return JsonResponse({"error": "Staff accounts use the staff portal."}, status=403)
    destination_id = request.POST.get("destination_id")
    if not destination_id:
        return JsonResponse({"error": "Destination is required."}, status=400)
    destination = get_object_or_404(Destination, pk=destination_id, active=True)
    session, created = ChatSession.objects.get_or_create(
        user=request.user,
        destination=destination,
        status="open",
        defaults={"assigned_staff": None},
    )
    online_staff_ids = get_online_staff_ids()
    assign_staff_to_session(session, online_staff_ids)
    assigned_name = None
    if session.assigned_staff:
        assigned_name = session.assigned_staff.get_full_name() or session.assigned_staff.username
    return JsonResponse(
        {
            "session_id": session.id,
            "assigned_staff": assigned_name,
            "created": created,
        }
    )


@login_required
@require_POST
def chat_start_page(request: HttpRequest, destination_id: int) -> HttpResponse:
    if request.user.is_staff:
        messages.error(request, "Staff accounts use the staff chat portal.")
        return redirect("staff_portal")
    destination = get_object_or_404(Destination, pk=destination_id, active=True)
    session, _ = ChatSession.objects.get_or_create(
        user=request.user,
        destination=destination,
        status="open",
        defaults={"assigned_staff": None},
    )
    online_staff_ids = get_online_staff_ids()
    assign_staff_to_session(session, online_staff_ids)
    return redirect("chat_session", session_id=session.id)


@login_required
def chat_session_page(request: HttpRequest, session_id: int) -> HttpResponse:
    if request.user.is_staff:
        messages.error(request, "Staff accounts use the staff chat portal.")
        return redirect("staff_chat")
    session = get_object_or_404(ChatSession, id=session_id, user=request.user, status="open")
    online_staff_ids = get_online_staff_ids()
    assign_staff_to_session(session, online_staff_ids)
    assigned_name = None
    if session.assigned_staff:
        assigned_name = session.assigned_staff.get_full_name() or session.assigned_staff.username
    context = {
        "session": session,
        "assigned_name": assigned_name,
    }
    return render(request, "planner/chat_session.html", context)


@login_required
@require_POST
def chat_send(request: HttpRequest) -> JsonResponse:
    if request.user.is_staff:
        return JsonResponse({"error": "Staff accounts use the staff portal."}, status=403)
    session_id = request.POST.get("session_id")
    text = (request.POST.get("message") or "").strip()
    if not session_id:
        return JsonResponse({"error": "Session is required."}, status=400)
    if not text:
        return JsonResponse({"error": "Message is required."}, status=400)
    session = get_object_or_404(ChatSession, id=session_id, user=request.user, status="open")
    online_staff_ids = get_online_staff_ids()
    assign_staff_to_session(session, online_staff_ids)
    ChatMessage.objects.create(
        session=session,
        sender=request.user,
        sender_role="user",
        text=text,
        read_by_user=True,
    )
    ChatSession.objects.filter(id=session.id).update(updated_at=timezone.now())
    assigned_name = None
    if session.assigned_staff:
        assigned_name = session.assigned_staff.get_full_name() or session.assigned_staff.username
    return JsonResponse({"success": True, "assigned_staff": assigned_name})


@login_required
@require_POST
def chat_delete(request: HttpRequest) -> JsonResponse:
    if request.user.is_staff:
        return JsonResponse({"error": "Staff accounts use the staff portal."}, status=403)
    session_id = request.POST.get("session_id")
    message_id = request.POST.get("message_id")
    if not session_id:
        return JsonResponse({"error": "Session is required."}, status=400)
    if not message_id:
        return JsonResponse({"error": "Message is required."}, status=400)
    session = get_object_or_404(ChatSession, id=session_id, user=request.user, status="open")
    message = get_object_or_404(
        ChatMessage,
        id=message_id,
        session=session,
        sender=request.user,
        sender_role="user",
    )
    message.delete()
    ChatSession.objects.filter(id=session.id).update(updated_at=timezone.now())
    return JsonResponse({"success": True})


@login_required
@require_GET
def chat_messages(request: HttpRequest) -> JsonResponse:
    if request.user.is_staff:
        return JsonResponse({"error": "Staff accounts use the staff portal."}, status=403)
    session_id = request.GET.get("session_id")
    if not session_id:
        return JsonResponse({"error": "Session is required."}, status=400)
    session = get_object_or_404(ChatSession, id=session_id, user=request.user)
    messages_qs = session.messages.select_related("sender")
    messages_qs.filter(sender_role="staff", read_by_user=False).update(read_by_user=True)
    assigned_name = None
    staff_online = False
    if session.assigned_staff:
        assigned_name = session.assigned_staff.get_full_name() or session.assigned_staff.username
        staff_online = StaffPresence.objects.filter(
            user=session.assigned_staff,
            last_seen__gte=timezone.now() - ONLINE_WINDOW,
        ).exists()
    return JsonResponse(
        {
            "session_id": session.id,
            "assigned_staff": assigned_name,
            "staff_online": staff_online,
            "messages": [serialize_message(message, request.user) for message in messages_qs],
        }
    )


@login_required
@user_passes_test(lambda user: user.is_staff)
def staff_portal(request: HttpRequest) -> HttpResponse:
    packages = (
        Destination.objects.filter(created_by__isnull=False)
        .select_related("created_by")
        .annotate(
            day_count=Count("days"),
            starred_count=Count("days", filter=Q(days__is_starred=True)),
        )
        .order_by("name")
    )
    pending_bookings = (
        Booking.objects.filter(status="pending")
        .select_related("user", "destination")
        .order_by("-created_at")
    )
    context = {"packages": packages, "pending_bookings": pending_bookings}
    return render(request, "planner/staff_portal.html", context)


@login_required
@user_passes_test(lambda user: user.is_staff)
def staff_chat(request: HttpRequest) -> HttpResponse:
    touch_staff_presence(request.user)
    online_staff_ids = get_online_staff_ids()
    assign_unassigned_sessions(online_staff_ids)
    sessions = (
        ChatSession.objects.filter(assigned_staff=request.user, status="open")
        .select_related("user", "destination")
        .annotate(
            unread_count=Count(
                "messages",
                filter=Q(messages__sender_role="user", messages__read_by_staff=False),
            )
        )
        .order_by("-updated_at")
    )
    context = {"sessions": sessions}
    return render(request, "planner/staff_chat.html", context)


@login_required
@user_passes_test(lambda user: user.is_staff)
def staff_chat_session(request: HttpRequest, session_id: int) -> HttpResponse:
    touch_staff_presence(request.user)
    session = get_object_or_404(
        ChatSession, id=session_id, assigned_staff=request.user, status="open"
    )
    context = {"session": session}
    return render(request, "planner/staff_chat_session.html", context)


@login_required
@user_passes_test(lambda user: user.is_staff)
def staff_package_create(request: HttpRequest) -> HttpResponse:
    form = DestinationForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        destination = form.save(commit=False)
        destination.created_by = request.user
        destination.save()
        messages.success(request, "Package created. Add day details next.")
        return redirect("staff_package_days", destination_id=destination.id)
    return render(request, "planner/staff_package_form.html", {"form": form})


@login_required
@user_passes_test(lambda user: user.is_staff)
def staff_package_edit(request: HttpRequest, destination_id: int) -> HttpResponse:
    destination = get_object_or_404(
        Destination, id=destination_id, created_by__isnull=False
    )
    form = DestinationForm(request.POST or None, instance=destination)
    if request.method == "POST" and form.is_valid():
        updated = form.save(commit=False)
        if updated.created_by_id is None:
            updated.created_by = request.user
        updated.save()
        messages.success(request, "Package updated.")
        return redirect("staff_portal")
    context = {"form": form, "destination": destination, "is_edit": True}
    return render(request, "planner/staff_package_form.html", context)


@login_required
@user_passes_test(lambda user: user.is_staff)
def staff_package_days(request: HttpRequest, destination_id: int) -> HttpResponse:
    destination = get_object_or_404(
        Destination, id=destination_id, created_by__isnull=False
    )
    form = PackageDayForm(request.POST or None, destination=destination)
    if request.method == "POST" and form.is_valid():
        day = form.save(commit=False)
        day.destination = destination
        day.save()
        messages.success(request, "Package day added.")
        return redirect("staff_package_days", destination_id=destination.id)
    days = destination.days.order_by("day_number")
    context = {"destination": destination, "days": days, "form": form}
    return render(request, "planner/staff_package_days.html", context)


@login_required
@user_passes_test(lambda user: user.is_staff)
def staff_package_day_edit(
    request: HttpRequest, destination_id: int, day_id: int
) -> HttpResponse:
    destination = get_object_or_404(
        Destination, id=destination_id, created_by__isnull=False
    )
    day = get_object_or_404(PackageDay, id=day_id, destination=destination)
    form = PackageDayForm(request.POST or None, instance=day, destination=destination)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Package day updated.")
        return redirect("staff_package_days", destination_id=destination.id)
    context = {"destination": destination, "day": day, "form": form}
    return render(request, "planner/staff_package_day_edit.html", context)


@login_required
@user_passes_test(lambda user: user.is_staff)
@require_POST
def staff_package_toggle_star(request: HttpRequest, destination_id: int, day_id: int) -> HttpResponse:
    destination = get_object_or_404(
        Destination, id=destination_id, created_by__isnull=False
    )
    day = get_object_or_404(PackageDay, id=day_id, destination=destination)
    day.is_starred = not day.is_starred
    day.save(update_fields=["is_starred"])
    return redirect("staff_package_days", destination_id=destination.id)


@login_required
@user_passes_test(lambda user: user.is_staff)
@require_POST
def staff_booking_update(request: HttpRequest, booking_id: int) -> HttpResponse:
    booking = get_object_or_404(Booking, id=booking_id)
    if booking.status != "pending":
        messages.info(request, "This booking is already updated.")
        return redirect("staff_portal")
    action = request.POST.get("action")
    if action == "confirm":
        booking.status = "confirmed"
        booking.save(update_fields=["status"])
        messages.success(request, "Booking confirmed.")
    elif action == "cancel":
        booking.status = "cancelled"
        booking.save(update_fields=["status"])
        messages.success(request, "Booking cancelled.")
    else:
        messages.error(request, "Invalid booking action.")
    return redirect("staff_portal")


@login_required
@user_passes_test(lambda user: user.is_staff)
@require_GET
def staff_sessions(request: HttpRequest) -> JsonResponse:
    touch_staff_presence(request.user)
    online_staff_ids = get_online_staff_ids()
    assign_unassigned_sessions(online_staff_ids)
    sessions = (
        ChatSession.objects.filter(assigned_staff=request.user, status="open")
        .select_related("user", "destination")
        .annotate(
            unread_count=Count(
                "messages",
                filter=Q(messages__sender_role="user", messages__read_by_staff=False),
            )
        )
        .order_by("-updated_at")
    )
    data = [
        {
            "id": session.id,
            "user": session.user.get_full_name() or session.user.username,
            "destination": session.destination.name,
            "unread": session.unread_count,
        }
        for session in sessions
    ]
    return JsonResponse({"sessions": data})


@login_required
@user_passes_test(lambda user: user.is_staff)
@require_GET
def staff_chat_messages(request: HttpRequest) -> JsonResponse:
    touch_staff_presence(request.user)
    session_id = request.GET.get("session_id")
    if not session_id:
        return JsonResponse({"error": "Session is required."}, status=400)
    session = get_object_or_404(ChatSession, id=session_id, assigned_staff=request.user)
    messages_qs = session.messages.select_related("sender")
    messages_qs.filter(sender_role="user", read_by_staff=False).update(read_by_staff=True)
    return JsonResponse(
        {
            "session_id": session.id,
            "user": session.user.get_full_name() or session.user.username,
            "destination": session.destination.name,
            "messages": [serialize_message(message, request.user) for message in messages_qs],
        }
    )


@login_required
@user_passes_test(lambda user: user.is_staff)
@require_POST
def staff_chat_delete(request: HttpRequest) -> JsonResponse:
    touch_staff_presence(request.user)
    session_id = request.POST.get("session_id")
    message_id = request.POST.get("message_id")
    if not session_id:
        return JsonResponse({"error": "Session is required."}, status=400)
    if not message_id:
        return JsonResponse({"error": "Message is required."}, status=400)
    session = get_object_or_404(
        ChatSession, id=session_id, assigned_staff=request.user, status="open"
    )
    message = get_object_or_404(
        ChatMessage,
        id=message_id,
        session=session,
        sender=request.user,
        sender_role="staff",
    )
    message.delete()
    ChatSession.objects.filter(id=session.id).update(updated_at=timezone.now())
    return JsonResponse({"success": True})


@login_required
@user_passes_test(lambda user: user.is_staff)
@require_POST
def staff_chat_send(request: HttpRequest) -> JsonResponse:
    touch_staff_presence(request.user)
    session_id = request.POST.get("session_id")
    text = (request.POST.get("message") or "").strip()
    if not session_id:
        return JsonResponse({"error": "Session is required."}, status=400)
    if not text:
        return JsonResponse({"error": "Message is required."}, status=400)
    session = get_object_or_404(ChatSession, id=session_id, assigned_staff=request.user, status="open")
    ChatMessage.objects.create(
        session=session,
        sender=request.user,
        sender_role="staff",
        text=text,
        read_by_staff=True,
    )
    ChatSession.objects.filter(id=session.id).update(updated_at=timezone.now())
    return JsonResponse({"success": True})
