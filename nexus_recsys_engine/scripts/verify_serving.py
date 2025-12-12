import requests
import time
import subprocess
import sys
import os

def run_test():
    print("--- 🚀 Testing TorchServe Deployment ---")
    
    url = "http://localhost:8080/predictions/recsys"
    
    # Define a test payload
    payload = {"item": "Burger"}
    
    print(f"📡 Sending Request to {url}...")
    print(f"📦 Payload: {payload}")
    
    try:
        # Note: TorchServe expects pure JSON in the body
        response = requests.post(url, json=payload)
        
        if response.status_code == 200:
            print("✅ Success! Response:")
            print(response.json())
        else:
            print(f"❌ Failed: {response.status_code}")
            print(response.text)
            
    except requests.exceptions.ConnectionError:
        print("❌ Connection Refused. Is TorchServe running?")
        print("Run: cd nexus_recsys_engine/deploy/docker && docker build -t recsys . && docker run -p 8080:8080 recsys")

if __name__ == "__main__":
    run_test()