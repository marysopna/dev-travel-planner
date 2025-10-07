from typing import List, Optional, TypedDict, Dict, Any
from dataclasses import dataclass, asdict

# --- Data Structures for Search Results and Components ---

@dataclass
class TravelRequest:
    """User's travel request details"""
    origin: str
    destination: str
    departure_date: str
    return_date: str
    travelers: int
    budget: float
    preferences: List[str] # ["museums", "local cuisine", "history", "nightlife"]
    trip_type: str  # business, leisure, adventure, family

@dataclass
class FlightOption:
    """Flight search result"""
    airline: str
    departure_time: str
    arrival_time: str
    duration: str
    price: float
    stops: int

@dataclass
class HotelOption:
    """Hotel search result"""
    name: str
    rating: float
    price_per_night: float
    amenities: List[str]
    location: str
    distance_to_center: float

@dataclass
class WeatherInfo:
    """Weather information"""
    temperature_range: str
    conditions: str
    precipitation_chance: int
    recommendations: List[str]

@dataclass
class Attraction:
    """Tourist attraction information"""
    name: str
    category: str
    rating: float
    estimated_time: str
    cost: float
    description: str

@dataclass
class DayPlan:
    """Daily itinerary"""
    day: int
    date: str
    activities: List[Dict[str, Any]]
    estimated_cost: float
    notes: str


# --- LangGraph State Definition ---

class TravelPlannerState(TypedDict):
    """
    Complete state for the travel planner agent.
    """
    # User input and preferences
    user_request: str
    travel_request: Optional[TravelRequest]

    # Search results
    flight_options: List[FlightOption]
    hotel_options: List[HotelOption]
    weather_info: Optional[WeatherInfo]
    attractions: List[Attraction]

    # Selected options
    selected_flight: Optional[FlightOption]
    selected_hotel: Optional[HotelOption]

    # Planning results
    itinerary: List[DayPlan]
    total_cost: float
    cost_breakdown: Dict[str, float]

    # Process control
    planning_stage: str
    errors: List[str]
    completed_steps: List[str]

    # Final output
    final_plan: str

def create_initial_state(user_request: str) -> TravelPlannerState:
    """Create initial state from user request"""
    return TravelPlannerState(
        user_request=user_request,
        travel_request=None,
        flight_options=[],
        hotel_options=[],
        weather_info=None,
        attractions=[],
        selected_flight=None,
        selected_hotel=None,
        itinerary=[],
        total_cost=0.0,
        cost_breakdown={},
        planning_stage="input_processing",
        errors=[],
        completed_steps=[],
        final_plan=""
    )