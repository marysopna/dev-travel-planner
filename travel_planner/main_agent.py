#!/usr/bin/env python
# coding: utf-8

from langgraph.graph import StateGraph, START, END
from dotenv import load_dotenv
import os

load_dotenv()

from travel_planner.data_models import TravelPlannerState, create_initial_state
from travel_planner.planner_nodes import (
    process_user_input, search_flights, search_hotels, 
    check_weather, find_attractions, select_best_options
)

load_dotenv()

# --- 1. Define the LangGraph ---
workflow = StateGraph(TravelPlannerState)

# --- 2. Add Nodes ---
workflow.add_node("input_processing", process_user_input)
workflow.add_node("flight_search", search_flights)
workflow.add_node("hotel_search", search_hotels)
workflow.add_node("weather_check", check_weather)
workflow.add_node("attractions_search", find_attractions)
workflow.add_node("select_options", select_best_options)
# ... add remaining nodes ...

# --- 3. Set Edges (Flow) ---

# Start with Input Processing
workflow.set_entry_point("input_processing")

# Define the sequence
workflow.add_edge("input_processing", "flight_search")
workflow.add_edge("flight_search", "hotel_search")
workflow.add_edge("hotel_search", "weather_check")
workflow.add_edge("weather_check", "attractions_search")
workflow.add_edge("attractions_search", "select_options")

# Decision logic for branching/looping (not used here but essential for complex graphs)
# Example: If not flight_options, skip to hotel_search (conditional edge)
# workflow.add_conditional_edges(...)

# Finalize: The last node connects to END
# workflow.add_edge("plan_presenter", END)
workflow.add_edge("select_options", END) # Temporary end for demonstration

# Compile the graph
app = workflow.compile()


# --- 4. Run the Agent ---
print("--- 🌍 AI Travel Planner Agent Initialized ---")
user_input = "I want to travel from London to Tokyo from June 15, 2024 to June 25, 2024. I have a budget of $4000 for 2 people. I'm interested in temples, food, and gardens."

# Initialize state
initial_state = create_initial_state(user_input)

# Run the graph
final_state = None
for s in app.stream(initial_state):
    print(f"Current State: {list(s.keys())[0]}")
    final_state = s

print("\n--- ✅ Final Trip Planning Summary ---")
if final_state and final_state.get('select_options', {}).get('selected_flight'):
    flight = final_state['select_options']['selected_flight']
    hotel = final_state['select_options']['selected_hotel']
    weather = final_state['select_options']['weather_info']
    
    print(f"Flight: {flight.airline} (${flight.price} per person)")
    print(f"Hotel: {hotel.name} (${hotel.price_per_night}/night)")
    print(f"Weather: {weather.conditions}")
    print(f"Total Steps Completed: {len(final_state['select_options']['completed_steps'])}")
else:
    print("Planning failed or did not complete all steps.")