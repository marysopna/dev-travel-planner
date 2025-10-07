import json
import random
from datetime import datetime
from typing import Dict, Any

from langchain_core.messages import SystemMessage, HumanMessage
from .data_models import (
    TravelPlannerState, TravelRequest, FlightOption, HotelOption,
    WeatherInfo, Attraction, DayPlan
)
from .utils import get_llm, extract_with_regex

# --- Node 1: Input Processing ---

def process_user_input(state: TravelPlannerState) -> TravelPlannerState:
    """
    Parse user input and extract travel requirements using LLM or regex fallback.
    """
    print("🔍 Processing user input...")
    user_request = state['user_request']

    try:
        llm = get_llm()
        if llm:
            print("🤖 Using LLM for intelligent extraction...")

            system_prompt = """You are a travel planning assistant. Extract travel information from user requests.
            Please extract the following information and return it in JSON format:
            {
                "origin": "departure city", "destination": "destination city", 
                "departure_date": "YYYY-MM-DD format", "return_date": "YYYY-MM-DD format",
                "travelers": number_of_travelers, "budget": budget_amount_in_dollars,
                "preferences": ["list", "of", "preferences"], "trip_type": "business|leisure|adventure|family"
            }
            If any information is missing, make reasonable assumptions based on context.
            For dates, if not specified, assume departure is 30 days from now and return is 7 days later.
            For budget, if not specified, assume $2000 per person.
            For preferences, infer from the context (e.g., museums, local cuisine, history, nature, nightlife, shopping, architecture).
            """

            messages = [
                SystemMessage(content=system_prompt),
                HumanMessage(content=f"User request: {user_request}")
            ]

            response = llm.invoke(messages)

            try:
                extracted_data = json.loads(response.content)
            except json.JSONDecodeError:
                import re
                json_match = re.search(r'```json\n(.*?)\n```', response.content, re.DOTALL)
                if json_match:
                    extracted_data = json.loads(json_match.group(1))
                else:
                    raise ValueError("Could not parse LLM response as JSON")
        else:
            print("📝 Using regex-based extraction (fallback)...")
            extracted_data = extract_with_regex(user_request)

        # Create TravelRequest object
        travel_request = TravelRequest(
            origin=extracted_data.get('origin', 'New York'),
            destination=extracted_data.get('destination', 'Paris'),
            departure_date=extracted_data.get('departure_date', '2024-06-15'),
            return_date=extracted_data.get('return_date', '2024-06-22'),
            travelers=extracted_data.get('travelers', 2),
            budget=float(extracted_data.get('budget', 2000.0)),
            preferences=extracted_data.get('preferences', ['museums', 'local cuisine', 'history']),
            trip_type=extracted_data.get('trip_type', 'leisure')
        )

        print(f"✅ Parsed request: {travel_request.destination}")

        updated_state = dict(state)
        updated_state.update({
            'travel_request': travel_request,
            'planning_stage': "flight_search",
            'completed_steps': state['completed_steps'] + ["input_processing"]
        })
        return TravelPlannerState(**updated_state)

    except Exception as e:
        # Fallback to sample data if everything fails
        print(f"❌ Error processing input: {e}")
        print("🔄 Falling back to sample data...")
        travel_request = TravelRequest(
            origin="New York", destination="Paris", departure_date="2024-06-15",
            return_date="2024-06-22", travelers=2, budget=3000.0,
            preferences=["museums", "local cuisine", "history"], trip_type="leisure"
        )
        updated_state = dict(state)
        updated_state.update({
            'travel_request': travel_request, 'planning_stage': "flight_search",
            'completed_steps': state['completed_steps'] + ["input_processing"],
            'errors': state['errors'] + [f"Input processing error (using fallback): {str(e)}"]
        })
        return TravelPlannerState(**updated_state)

# --- Node 2: Flight Search ---

def search_flights(state: TravelPlannerState) -> TravelPlannerState:
    """Search for available flights based on travel request."""
    print("✈️ Searching for flights...")
    if not state['travel_request']:
        return TravelPlannerState(**state, errors=state['errors'] + ["No request for flight search"])

    travel_req = state['travel_request']
    
    # Mock flight search
    mock_flights = [
        FlightOption("Air France", "08:00", "21:30", "7h 30m", 650.0, 0),
        FlightOption("Delta", "14:15", "04:45+1", "8h 30m", 580.0, 1),
        FlightOption("British Airways", "22:00", "11:15+1", "7h 15m", 720.0, 0)
    ]

    budget_per_person = travel_req.budget / travel_req.travelers / 2
    suitable_flights = [f for f in mock_flights if f.price <= budget_per_person]

    print(f"✅ Found {len(suitable_flights)} flights within budget.")

    updated_state = dict(state)
    updated_state.update({
        'flight_options': suitable_flights,
        'planning_stage': "hotel_search",
        'completed_steps': state['completed_steps'] + ["flight_search"]
    })
    return TravelPlannerState(**updated_state)

# --- Node 3: Hotel Search ---

def search_hotels(state: TravelPlannerState) -> TravelPlannerState:
    """Search for hotels based on destination and preferences."""
    print("🏨 Searching for hotels...")
    if not state['travel_request']:
        return TravelPlannerState(**state, errors=state['errors'] + ["No request for hotel search"])

    travel_req = state['travel_request']

    # Mock hotel search
    mock_hotels = [
        HotelOption("Hotel du Louvre", 4.5, 180.0, ["WiFi", "Breakfast", "Gym"], "1st Arrondissement", 0.5),
        HotelOption("Boutique Hotel Marais", 4.2, 120.0, ["WiFi", "Breakfast", "Bar"], "4th Arrondissement", 1.2),
        HotelOption("Budget Inn Montmartre", 3.8, 85.0, ["WiFi", "24h Reception"], "18th Arrondissement", 3.5)
    ]

    departure = datetime.strptime(travel_req.departure_date, "%Y-%m-%d")
    return_date = datetime.strptime(travel_req.return_date, "%Y-%m-%d")
    nights = (return_date - departure).days

    # Simple budget allocation for hotels
    remaining_budget = travel_req.budget - (state['selected_flight'].price * travel_req.travelers * 2 if state['selected_flight'] else 0)
    budget_per_night = (remaining_budget * 0.6) / nights
    
    suitable_hotels = [h for h in mock_hotels if h.price_per_night <= budget_per_night]

    print(f"✅ Found {len(suitable_hotels)} hotels within budget (${budget_per_night:.0f}/night).")

    updated_state = dict(state)
    updated_state.update({
        'hotel_options': suitable_hotels,
        'planning_stage': "weather_check",
        'completed_steps': state['completed_steps'] + ["hotel_search"]
    })
    return TravelPlannerState(**updated_state)

# --- Node 4: Weather Check ---

def check_weather(state: TravelPlannerState) -> TravelPlannerState:
    """Check weather conditions for the destination and dates."""
    print("🌤️ Checking weather conditions...")

    if not state['travel_request']:
        return TravelPlannerState(**state, errors=state['errors'] + ["No request for weather check"])

    # Mock weather data
    weather_conditions = [
        ("Sunny", "20-25°C", 10, ["Light clothing", "Sunglasses", "Sunscreen"]),
        ("Partly Cloudy", "18-23°C", 20, ["Layers", "Light jacket", "Comfortable shoes"]),
        ("Rainy", "15-20°C", 70, ["Umbrella", "Waterproof jacket", "Boots"])
    ]

    condition, temp_range, precip, recommendations = random.choice(weather_conditions)

    weather_info = WeatherInfo(
        temperature_range=temp_range, conditions=condition,
        precipitation_chance=precip, recommendations=recommendations
    )

    print(f"✅ Weather forecast: {weather_info.conditions}")

    updated_state = dict(state)
    updated_state.update({
        'weather_info': weather_info,
        'planning_stage': "attractions_search",
        'completed_steps': state['completed_steps'] + ["weather_check"]
    })
    return TravelPlannerState(**updated_state)

# --- Node 5: Find Attractions ---

def find_attractions(state: TravelPlannerState) -> TravelPlannerState:
    """Find attractions and activities based on user preferences."""
    print("🎭 Finding attractions and activities...")

    if not state['travel_request']:
        return TravelPlannerState(**state, errors=state['errors'] + ["No request for attractions search"])

    travel_req = state['travel_request']
    
    # Mock attractions database
    all_attractions = [
        Attraction("Louvre Museum", "museum", 4.6, "3-4 hours", 17.0, "World's largest art museum"),
        Attraction("Eiffel Tower", "landmark", 4.5, "2-3 hours", 25.0, "Iconic iron tower with city views"),
        Attraction("Notre-Dame Cathedral", "historic", 4.4, "1-2 hours", 0.0, "Gothic masterpiece cathedral"),
        Attraction("Montmartre District", "neighborhood", 4.3, "4-5 hours", 0.0, "Artistic hill with Sacré-Cœur"),
        Attraction("Seine River Cruise", "activity", 4.2, "1-2 hours", 15.0, "Scenic boat tour of Paris"),
        Attraction("Local Cooking Class", "experience", 4.7, "3-4 hours", 85.0, "Learn French cuisine"),
        Attraction("Versailles Palace", "historic", 4.8, "6-8 hours", 20.0, "Opulent royal palace and gardens"),
        Attraction("Latin Quarter Food Tour", "food", 4.5, "3 hours", 65.0, "Taste local specialties")
    ]

    # Filter attractions based on preferences and rating
    preferred_attractions = []
    for attraction in all_attractions:
        if any(pref in attraction.category or pref in attraction.description.lower() for pref in travel_req.preferences):
            preferred_attractions.append(attraction)
        elif attraction.category in ["landmark", "historic"] and attraction.rating >= 4.4:
            preferred_attractions.append(attraction)

    preferred_attractions.sort(key=lambda x: x.rating, reverse=True)
    top_attractions = preferred_attractions[:8]

    print(f"✅ Found {len(top_attractions)} top attractions.")

    updated_state = dict(state)
    updated_state.update({
        'attractions': top_attractions,
        'planning_stage': "select_options",
        'completed_steps': state['completed_steps'] + ["attractions_search"]
    })
    return TravelPlannerState(**updated_state)

# --- Node 6: Select Best Options ---

def select_best_options(state: TravelPlannerState) -> TravelPlannerState:
    """Select the best flight and hotel options based on criteria."""
    print("🎯 Selecting best options...")

    best_flight = None
    if state['flight_options']:
        scored_flights = []
        for flight in state['flight_options']:
            # Simple scoring: price weight + stops penalty
            score = flight.price + (flight.stops * 50)
            scored_flights.append((score, flight))
        best_flight = min(scored_flights, key=lambda x: x[0])[1]
        print(f"✅ Selected flight: {best_flight.airline}")

    best_hotel = None
    if state['hotel_options']:
        scored_hotels = []
        for hotel in state['hotel_options']:
            # Score: lower is better (price_per_night - rating * 10 - distance * 5)
            # The original logic needed to finish, this continues that logic for selection
            score = hotel.price_per_night - (hotel.rating * 10) + (hotel.distance_to_center * 5)
            scored_hotels.append((score, hotel))
            
        best_hotel = min(scored_hotels, key=lambda x: x[0])[1]
        print(f"✅ Selected hotel: {best_hotel.name}")
    
    # Create updated state
    updated_state = dict(state)
    updated_state.update({
        'selected_flight': best_flight,
        'selected_hotel': best_hotel,
        'planning_stage': "itinerary_builder",
        'completed_steps': state['completed_steps'] + ["select_options"]
    })
    return TravelPlannerState(**updated_state)

# The remaining nodes (itinerary_builder, budget_calculator, plan_presenter) 
# would follow the same pattern in this file.