# Virtual AI Tour Guide

Rule-based travel planner that recommends destinations, fits them to a user budget, and builds a day-wise itinerary. Built as a simple, easy-to-explain college mini project using Django with no machine learning and no JavaScript.

## Features
- User form for budget, duration, and interest type.
- Rule-based recommendation engine (no ML).
- Budget filter and estimated cost breakdown.
- Automatic day-wise itinerary builder.
- FAQ chatbot with keyword-based answers.
- Admin panel to manage destinations and details.

## Admin Usage
- Create locations in the `Destination` section.
- Use comma-separated highlights (example: "Beach walk, Fort visit, Local market").
- Set `active` to hide a location from recommendations.
- Initial sample destinations are loaded during the first migration.

## Tech Stack
- Python, Django
- HTML and CSS (server-rendered, no JavaScript)

## How It Works (Logic Summary)
- Budget check: daily cost must be less than or equal to user budget per day.
- Interest match: destinations matching the chosen interest get a higher score.
- Duration fit: destinations with ideal trip length close to the user duration score higher.
- Chatbot: keyword match returns predefined answers.

## How To Run
1. Install requirements: `pip install -r requirements.txt`
2. Run migrations: `python manage.py migrate`
3. Create an admin user: `python manage.py createsuperuser`
4. Start the server: `python manage.py runserver`
5. Open `http://127.0.0.1:8000/`
6. Open admin: `http://127.0.0.1:8000/admin/`

## Sample Inputs
- Budget: 12000 INR
- Duration: 4 days
- Interest: heritage

## Folder Structure
- `planner/` - Django app (views, forms, templates, static)
- `tourguide_project/` - Django project settings
- `manage.py` - Django entry point
- `PROJECT_REPORT.md` - Submission-style report
