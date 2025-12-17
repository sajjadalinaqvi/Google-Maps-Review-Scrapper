#!/usr/bin/env python3
import requests
import json

APIFY_TOKEN = ""

# Try some well-known free actors
actors_to_try = [
    "apify/google-maps-scraper",
    "drobnikj/crawler-google-places", 
    "compass/crawler-google-places",
    "maxcopell/google-maps",
    "epctex/google-maps-scraper"
]

def test_actor_access(actor_name):
    """Test if we can access an actor"""
    url = f"https://api.apify.com/v2/acts/{actor_name}?token={APIFY_TOKEN}"
    try:
        r = requests.get(url, timeout=30)
        if r.status_code == 200:
            data = r.json().get("data", {})
            print(f"✓ {actor_name}")
            print(f"  Title: {data.get('title', 'N/A')}")
            print(f"  Public: {data.get('isPublic', False)}")
            return True
        elif r.status_code == 404:
            print(f"✗ {actor_name} - Not found")
        elif r.status_code == 403:
            print(f"✗ {actor_name} - Access denied")
        else:
            print(f"✗ {actor_name} - Status {r.status_code}")
        return False
    except Exception as e:
        print(f"✗ {actor_name} - Error: {e}")
        return False

print("Testing actor accessibility...")
working_actors = []

for actor in actors_to_try:
    if test_actor_access(actor):
        working_actors.append(actor)

if working_actors:
    print(f"\nWorking actors: {working_actors}")
else:
    print("\nNo working actors found. Let's try a simple web scraper approach instead.")
    
    # Create a simple direct scraper
    print("\nCreating a simple Google Maps URL parser...")
    
    test_url = "https://maps.app.goo.gl/..."
    
    # Try to resolve the shortened URL
    try:
        r = requests.head(test_url, allow_redirects=True, timeout=10)
        final_url = r.url
        print(f"Resolved URL: {final_url}")
        
        # Extract place ID if possible
        if "place/" in final_url:
            place_part = final_url.split("place/")[1].split("/")[0]
            print(f"Place identifier: {place_part}")
            
    except Exception as e:
        print(f"URL resolution failed: {e}")

print("\nRecommendation: Use a direct Google Places API approach instead of Apify.")
