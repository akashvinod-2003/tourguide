# Project Report: Virtual AI Tour Guide

## 1. Abstract
Virtual AI Tour Guide is a rule-based travel planning system that recommends destinations based on user budget, duration, and interest type. It also provides an estimated trip cost, a simple day-wise itinerary, and a keyword-based FAQ chatbot. The system is built without machine learning to keep the logic easy to explain and verify.

## 2. Objectives
- Collect user inputs with a clean form interface.
- Recommend destinations using simple rule-based logic.
- Filter destinations by user budget.
- Generate a day-by-day itinerary.
- Provide a basic chatbot for common questions.

## 3. Scope
This project focuses on a lightweight planning experience suitable for college submission. The data is managed in the Django admin and stored in SQLite. The UI is server-rendered and uses no JavaScript. The logic is deterministic and explainable.

## 4. Modules
1. User Form (Django Form + Template)
   - Captures budget, duration, and interest type.
2. Recommendation Engine (Django View)
   - Scores destinations by interest match, budget fit, and duration fit.
3. Budget Filter
   - Hides destinations whose cost exceeds the user's budget.
4. Itinerary Generator
   - Uses destination highlights to build a day-wise plan.
5. FAQ Chatbot (Django Form + View)
   - Matches keywords and shows predefined answers.
6. Admin Module
   - Add, edit, or deactivate destinations and hotel details.

## 5. System Design (Textual)
- Input: User budget, duration, interest.
- Processing: Rule-based scoring and filtering.
- Output: Top recommendations, estimated costs, and itinerary.

## 6. Algorithm (Rule-Based)
1. Calculate budget per day = total budget / number of days.
2. Filter destinations where (base cost per day + hotel price per night) <= budget per day.
3. Score destinations:
   - +4 if interest type matches.
   - +2 if within budget.
   - +0 to +3 based on how close ideal days are to user days.
4. Sort by score and show top results.
5. Build itinerary by rotating highlight spots for each day.

## 7. Result
The system displays 2-3 best destinations, shows an estimated total cost, and generates a day-wise plan. The chatbot answers simple travel questions such as safety and food.

## 8. Future Scope
- Real database with live hotel data.
- Maps integration for distance and route planning.
- User accounts and saved trips.
- ML-based personalization for advanced recommendations.
