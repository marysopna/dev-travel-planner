import re
import os
from datetime import datetime, timedelta
from langchain_openai import ChatOpenAI

# --- LLM and Authentication ---

def get_llm():
    """Get OpenAI LLM instance with API key from environment"""
    # Assuming the API key is set in the environment or directly here for the example
    api_key = os.environ.get("OPENAI_API_KEY", "<please enter your key>")
    if not api_key or api_key == "<please enter your key>":
        print("⚠️ Warning: OPENAI_API_KEY not found in environment variables")
        return None
    
    # Using a small, fast model is often best for structured data extraction
    return ChatOpenAI(model="gpt-4o-mini", temperature=0.1, api_key=api_key)

# --- Regex Extraction Fallback ---

def extract_with_regex(text: str) -> dict:
    """Fallback regex-based extraction for when LLM is not available"""
    # All your original regex extraction code goes here:
    
    # ... (Your detailed regex extraction logic for dates, budget, travelers, etc.) ...
    
    # Since the original code is long, here is the full logic from your block:
    extracted = {}

    # Extract dates (various formats)
    month_patterns = [
        r'(January|February|March|April|May|June|July|August|September|October|November|December)\s+(\d{1,2}),?\s+(\d{4})',
        r'(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\s+(\d{1,2}),?\s+(\d{4})'
    ]
    numeric_patterns = [
        r'(\d{4}-\d{2}-\d{2})', 
        r'(\d{1,2}/\d{1,2}/\d{4})',
        r'(\d{1,2}-\d{1,2}-\d{4})',
    ]

    dates = []
    for pattern in month_patterns:
        matches = re.findall(pattern, text, re.IGNORECASE)
        for match in matches:
            try:
                month_name, day, year = match
                month_map = {
                    'january': '01', 'jan': '01', 'february': '02', 'feb': '02',
                    'march': '03', 'mar': '03', 'april': '04', 'apr': '04',
                    'may': '05', 'june': '06', 'jun': '06', 'july': '07', 'jul': '07',
                    'august': '08', 'aug': '08', 'september': '09', 'sep': '09',
                    'october': '10', 'oct': '10', 'november': '11', 'nov': '11',
                    'december': '12', 'dec': '12'
                }
                month_num = month_map.get(month_name.lower(), '01')
                date_str = f"{year}-{month_num}-{day.zfill(2)}"
                dates.append(date_str)
            except:
                continue

    if not dates:
        for pattern in numeric_patterns:
            dates.extend(re.findall(pattern, text))

    budget_patterns = [
        r'\$(\d{1,3}(?:,\d{3})*)',
        r'budget.*?(\d{1,3}(?:,\d{3})*)',
        r'(\d{1,3}(?:,\d{3})*)\s*dollars?',
    ]
    budget = 2000.0
    for pattern in budget_patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            budget = float(match.group(1).replace(',', ''))
            break
    extracted['budget'] = budget

    traveler_patterns = [
        r'(\d+)\s+(?:people|person|traveler|passenger)',
        r'for\s+(\d+)',
        r'(\d+)\s+of\s+us'
    ]
    travelers = 1
    for pattern in traveler_patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            travelers = int(match.group(1))
            break
    extracted['travelers'] = travelers

    cities = re.findall(r'\b[A-Z][a-z]+(?:\s+[A-Z][a-z]+)*\b', text)
    if len(cities) >= 2:
        extracted['origin'] = cities[0]
        extracted['destination'] = cities[1]
    elif len(cities) == 1:
        extracted['destination'] = cities[0]
        extracted['origin'] = "New York"
    else:
        extracted['origin'] = "New York"
        extracted['destination'] = "Paris"

    if len(dates) >= 2:
        extracted['departure_date'] = dates[0]
        extracted['return_date'] = dates[1]
    else:
        today = datetime.now()
        extracted['departure_date'] = (today + timedelta(days=30)).strftime("%Y-%m-%d")
        extracted['return_date'] = (today + timedelta(days=37)).strftime("%Y-%m-%d")

    business_keywords = ['business', 'work', 'conference', 'meeting']
    leisure_keywords = ['vacation', 'holiday', 'leisure', 'fun', 'relax']
    family_keywords = ['family', 'kids', 'children']
    adventure_keywords = ['adventure', 'hiking', 'skiing', 'diving']

    text_lower = text.lower()
    if any(word in text_lower for word in business_keywords):
        extracted['trip_type'] = 'business'
    elif any(word in text_lower for word in family_keywords):
        extracted['trip_type'] = 'family'
    elif any(word in text_lower for word in adventure_keywords):
        extracted['trip_type'] = 'adventure'
    else:
        extracted['trip_type'] = 'leisure'

    preference_keywords = {
        'museums': ['museum', 'art', 'gallery', 'culture'],
        'local cuisine': ['food', 'restaurant', 'cuisine', 'dining', 'eat'],
        'history': ['history', 'historical', 'ancient', 'heritage'],
        'nature': ['nature', 'park', 'hiking', 'outdoor'],
        'nightlife': ['nightlife', 'bar', 'club', 'party'],
        'shopping': ['shopping', 'shop', 'market', 'boutique'],
        'architecture': ['architecture', 'building', 'cathedral', 'church']
    }
    preferences = []
    for pref, keywords in preference_keywords.items():
        if any(keyword in text_lower for keyword in keywords):
            preferences.append(pref)
    if not preferences:
        preferences = ['local cuisine', 'history', 'museums']

    extracted['preferences'] = preferences
    return extracted