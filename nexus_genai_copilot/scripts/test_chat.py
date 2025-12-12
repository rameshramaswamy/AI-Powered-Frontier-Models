import requests
import sys

API_URL = "http://localhost:5000/chat"

def run_conversation():
    print("--- 💬 Testing Enterprise Context ---")
    
    # Start a session
    session_id = None
    
    # Turn 1
    q1 = "How do I open the register?"
    print(f"\n[Turn 1] User: {q1}")
    resp1 = requests.post(API_URL, json={"query": q1, "session_id": session_id}).json()
    print(f"🤖 Copilot: {resp1['answer'][:100]}...")
    session_id = resp1['session_id'] # Capture Session ID
    
    # Turn 2 (Ambiguous Follow-up)
    q2 = "What if the float is short?" # "Float" implies context of register
    print(f"\n[Turn 2] User: {q2}")
    resp2 = requests.post(API_URL, json={"query": q2, "session_id": session_id}).json()
    
    print(f"🤖 Copilot: {resp2['answer'][:100]}...")
    
    print("\n✅ Conversation Test Complete.")

if __name__ == "__main__":
    run_conversation()