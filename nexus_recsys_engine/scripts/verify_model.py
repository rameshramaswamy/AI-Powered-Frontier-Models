import sys
import os
import torch
import json
import logging

# Add root to path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))

from nexus_recsys_engine.src.model.ncf_model import Item2ItemNCF

def verify():
    print("--- 🔬 Starting Model Verification ---")
    
    # 1. Load Vocab
    vocab_path = "nexus_recsys_engine/artifacts/model_store/vocab.json"
    if not os.path.exists(vocab_path):
        print("❌ Vocab not found. Run training first.")
        return

    with open(vocab_path, 'r') as f:
        item_to_idx = json.load(f)
        idx_to_item = {v: k for k, v in item_to_idx.items()}
    
    num_items = len(item_to_idx)
    print(f"✅ Loaded Vocabulary ({num_items} items)")

    # 2. Load Model
    model_path = "nexus_recsys_engine/artifacts/model_store/recsys_model.pth"
    model = Item2ItemNCF(num_items=num_items, embedding_dim=16)
    model.load_state_dict(torch.load(model_path))
    model.eval()
    print("✅ Loaded PyTorch Model")

    # 3. Simulate Inference: "I have a Burger, what do I want?"
    test_item = "Burger"
    test_idx = item_to_idx.get(test_item, 0)
    
    input_tensor = torch.tensor([test_idx], dtype=torch.long)
    
    with torch.no_grad():
        logits = model(input_tensor) # [1, num_items]
        probs = torch.softmax(logits, dim=1)
        
        # Get Top 3
        top_probs, top_indices = torch.topk(probs, 3)
        
    print(f"\n🧠 Recommendations for '{test_item}':")
    for prob, idx in zip(top_probs[0], top_indices[0]):
        name = idx_to_item.get(idx.item(), "Unknown")
        print(f"   -> {name} (Confidence: {prob.item():.4f})")

if __name__ == "__main__":
    verify()