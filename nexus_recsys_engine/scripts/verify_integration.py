import requests
import redis
import time

def run_test():
    print("--- 🔗 Verifying Integrated Pipeline ---")
    
    # 1. Setup
    api_url = "http://localhost:8000/recommend"
    r = redis.Redis(host='localhost', port=6379)
    
    print("🧹 Flushing Redis to force AI Inference...")
    r.flushall()

    # 2. Make Request
    payload = {"cart_items": ["Burger"], "location_id": "TEST"}
    print(f"📡 Requesting Recommendation for 'Burger'...")
    
    start = time.perf_counter()
    try:
        resp = requests.post(api_url, json=payload)
        end = time.perf_counter()
        
        latency = (end - start) * 1000
        
        if resp.status_code == 200:
            data = resp.json()
            print(f"✅ Response: {data}")
            print(f"⏱️  Latency: {latency:.2f} ms")
            
            if data['source'] == 'ai_inference':
                print("🎉 SUCCESS: Served by Neural Network!")
            elif data['source'] == 'fallback':
                print("⚠️ WARNING: Served by Fallback (Model Timeout or Error?)")
            else:
                print(f"🤔 Served by {data['source']}")
        else:
            print(f"❌ Error: {resp.text}")

    except Exception as e:
        print(f"❌ Connection Failed: {e}")

if __name__ == "__main__":
    run_test()