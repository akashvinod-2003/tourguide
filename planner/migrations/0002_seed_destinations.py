from django.db import migrations


def seed_destinations(apps, schema_editor):
    Destination = apps.get_model("planner", "Destination")
    if Destination.objects.exists():
        return

    seed_data = [
        {
            "name": "Goa",
            "interest_type": "beach",
            "base_cost_per_day": 1700,
            "ideal_days": 4,
            "pace": "balanced",
            "travel_mode": "Flight or train",
            "highlights": "Baga Beach, Old Goa churches, Fort Aguada, Panaji markets",
            "hotel_name": "Seabreeze Stay",
            "hotel_price_per_night": 1400,
            "hotel_rating": 4.2,
            "food_tips": "seafood thali and local bakeries",
            "safety_tips": "stay in well-lit areas at night and use prepaid cabs",
            "active": True,
        },
        {
            "name": "Pondicherry",
            "interest_type": "beach",
            "base_cost_per_day": 1500,
            "ideal_days": 3,
            "pace": "relaxed",
            "travel_mode": "Bus or train",
            "highlights": "Rock Beach, White Town, Aurobindo Ashram, French cafes",
            "hotel_name": "Azure Bay",
            "hotel_price_per_night": 1200,
            "hotel_rating": 4.0,
            "food_tips": "French bakery items and South Indian meals",
            "safety_tips": "carry water and use caps during daytime walks",
            "active": True,
        },
        {
            "name": "Manali",
            "interest_type": "hill",
            "base_cost_per_day": 1900,
            "ideal_days": 5,
            "pace": "relaxed",
            "travel_mode": "Bus or cab",
            "highlights": "Solang Valley, Hadimba Temple, Old Manali, River walks",
            "hotel_name": "Pine View Lodge",
            "hotel_price_per_night": 1600,
            "hotel_rating": 4.3,
            "food_tips": "hot momos and local trout",
            "safety_tips": "carry warm layers and check weather alerts",
            "active": True,
        },
        {
            "name": "Ooty",
            "interest_type": "hill",
            "base_cost_per_day": 1400,
            "ideal_days": 3,
            "pace": "balanced",
            "travel_mode": "Toy train or cab",
            "highlights": "Ooty Lake, Tea gardens, Botanical gardens, Doddabetta Peak",
            "hotel_name": "Tea Valley Inn",
            "hotel_price_per_night": 1200,
            "hotel_rating": 4.1,
            "food_tips": "local chocolates and filter coffee",
            "safety_tips": "plan early mornings to avoid fog",
            "active": True,
        },
        {
            "name": "Jaipur",
            "interest_type": "heritage",
            "base_cost_per_day": 1600,
            "ideal_days": 3,
            "pace": "fast",
            "travel_mode": "Train or bus",
            "highlights": "Amber Fort, City Palace, Hawa Mahal, Bapu Bazaar",
            "hotel_name": "Pink City Stay",
            "hotel_price_per_night": 1300,
            "hotel_rating": 4.1,
            "food_tips": "dal baati churma and kachori",
            "safety_tips": "avoid mid-day heat and keep hydration",
            "active": True,
        },
        {
            "name": "Hampi",
            "interest_type": "heritage",
            "base_cost_per_day": 1200,
            "ideal_days": 2,
            "pace": "fast",
            "travel_mode": "Train or bus",
            "highlights": "Virupaksha Temple, Stone Chariot, Vittala complex, Tungabhadra river",
            "hotel_name": "Temple View Rooms",
            "hotel_price_per_night": 900,
            "hotel_rating": 3.9,
            "food_tips": "thali meals and banana pancakes",
            "safety_tips": "carry sunscreen and plan temple visits early",
            "active": True,
        },
        {
            "name": "Rishikesh",
            "interest_type": "adventure",
            "base_cost_per_day": 1500,
            "ideal_days": 3,
            "pace": "balanced",
            "travel_mode": "Bus or train",
            "highlights": "Laxman Jhula, Ganga Aarti, River rafting, Cafes by the river",
            "hotel_name": "Riverlight Camp",
            "hotel_price_per_night": 1100,
            "hotel_rating": 4.0,
            "food_tips": "local cafes and light vegetarian meals",
            "safety_tips": "follow rafting safety rules and avoid late-night walks",
            "active": True,
        },
        {
            "name": "Mumbai",
            "interest_type": "city",
            "base_cost_per_day": 2200,
            "ideal_days": 4,
            "pace": "fast",
            "travel_mode": "Flight or train",
            "highlights": "Gateway of India, Marine Drive, Elephanta Caves, Colaba Causeway",
            "hotel_name": "Harbor View",
            "hotel_price_per_night": 2000,
            "hotel_rating": 4.2,
            "food_tips": "street vada pav and seafood meals",
            "safety_tips": "use official taxis and avoid crowded rush hours",
            "active": True,
        },
    ]

    for item in seed_data:
        Destination.objects.create(**item)


class Migration(migrations.Migration):
    dependencies = [
        ("planner", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(seed_destinations, migrations.RunPython.noop),
    ]
