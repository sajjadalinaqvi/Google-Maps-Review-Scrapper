#!/usr/bin/env python3
import requests

APIFY_TOKEN = " "

def search_actors(query="google maps"):
    """Search for actors in Apify store"""
    url = f"https://api.apify.com/v2/store?token={APIFY_TOKEN}&search={query}&limit=20"
    
    try:
        r = requests.get(url, timeout=30)
        if r.status_code == 200:
            data = r.json()
            actors = data.get("data", {}).get("items", [])
            
            print(f"Found {len(actors)} actors for '{query}':")
            for actor in actors:
                name = actor.get("name", "N/A")
                title = actor.get("title", "N/A")
                username = actor.get("username", "N/A")
                full_name = f"{username}/{name}"
                print(f"  - {full_name}: {title}")
            
            return actors
        else:
            print(f"Search failed: {r.status_code}")
            return []
    except Exception as e:
        print(f"Error searching: {e}")
        return []

# Search for Google Maps actors
actors = search_actors("google maps")

# Test the first few promising ones
if actors:
    print("\nTesting first few actors...")
    for i, actor in enumerate(actors[:3]):
        username = actor.get("username", "")
        name = actor.get("name", "")
        full_name = f"{username}/{name}"
        
        print(f"\nTesting {full_name}...")
        
        # Test if actor exists
        url = f"https://api.apify.com/v2/acts/{full_name}?token={APIFY_TOKEN}"
        try:
            r = requests.get(url, timeout=30)
            if r.status_code == 200:
                print(f"✓ {full_name} is accessible")
            else:
                print(f"✗ {full_name} not accessible ({r.status_code})")
        except Exception as e:
            print(f"✗ Error: {e}")
