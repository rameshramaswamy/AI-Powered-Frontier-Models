import sys
import os
import asyncio
import time
import requests
import redis

# Config
API_URL = "http://localhost:8080/recommend" # Hitting Nginx
REDIS_HOST = "localhost"
REDIS_PORT = 6379

def setup_data():
    """Populates Redis with dummy association rules."""
    print("--- 1. Seeding Redis with Rules ---")
    r = redis.Redis(host=REDIS_HOST, port=REDIS_PORT, decode_responses=True)
    try:
        # Rule: If buying Burger, suggest Fries
        r.set("rules:Burger", "Fries")
        # Rule: If buying Coffee, suggest Cake
        r.set("rules:Coffee", "Cheesecake")
        print("✅ Redis seeded with rules (Burger->Fries, Coffee->Cheesecake)")
    except Exception as e:
        print(f"❌ Redis Connection Failed: {e}")
        sys.exit(1)

def measure_latency():
    """sends a request and times it."""
    print("\n--- 2. Measuring API Latency ---")
    
    payload = {"cart_items": ["Burger"], "location_id": "NYC-01"}
    
    start = time.perf_counter()
    try:
        response = requests.post(API_URL, json=payload)
        end = time.perf_counter()
        
        latency_ms = (end - start) * 1000
        
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Response: {data}")
            print(f"⏱️  Latency: {latency_ms:.2f} ms")
            
            if latency_ms < 100:
                print("🎉 SUCCESS: Sub-100ms response achieved!")
            else:
                print("⚠️ WARNING: Latency > 100ms. Optimization needed.")
        else:
            print(f"❌ API Error: {response.status_code} - {response.text}")
            
    except Exception as e:
        print(f"❌ Request Failed: {e}")

if __name__ == "__main__":
    setup_data()
    measure_latency()