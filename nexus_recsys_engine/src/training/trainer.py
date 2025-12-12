import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import DataLoader
import pandas as pd
import json
import os
import logging

from nexus_recsys_engine.src.model.ncf_model import Item2ItemNCF
from nexus_recsys_engine.src.data.dataset import UpsellDataset, Vocabulary

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("RecSysTrainer")

def train_model():
    # 1. Setup Data (Synthetic for Proto)
    # In real world, query this from ClickHouse
    logger.info("🧠 Generating Synthetic Training Data...")
    data = {
        'anchor': ['Burger', 'Burger', 'Burger', 'Coffee', 'Coffee', 'Steak', 'Salad'],
        'target': ['Fries', 'Soda', 'Onion Rings', 'Cake', 'Cookie', 'Red Wine', 'Water']
    }
    df = pd.DataFrame(data)
    
    # 2. Build Vocabulary
    all_items = list(df['anchor']) + list(df['target'])
    vocab = Vocabulary()
    vocab.fit(all_items)
    
    # Save Vocab (Crucial for Inference)
    os.makedirs("nexus_recsys_engine/artifacts/model_store", exist_ok=True)
    with open("nexus_recsys_engine/artifacts/model_store/vocab.json", "w") as f:
        json.dump(vocab.item_to_idx, f)
        
    # 3. Convert to Indices
    df['anchor_id'] = df['anchor'].apply(vocab.transform)
    df['target_id'] = df['target'].apply(vocab.transform)
    
    dataset = UpsellDataset(df, num_items=len(vocab))
    dataloader = DataLoader(dataset, batch_size=2, shuffle=True)
    
    # 4. Initialize Model
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model = Item2ItemNCF(num_items=len(vocab), embedding_dim=16).to(device)
    
    criterion = nn.CrossEntropyLoss()
    optimizer = optim.Adam(model.parameters(), lr=0.01)
    
    # 5. Training Loop
    logger.info(f"🏋️ Starting Training on {device}...")
    model.train()
    epochs = 10
    
    for epoch in range(epochs):
        total_loss = 0
        for anchors, targets in dataloader:
            anchors, targets = anchors.to(device), targets.to(device)
            
            optimizer.zero_grad()
            logits = model(anchors)
            
            loss = criterion(logits, targets)
            loss.backward()
            optimizer.step()
            
            total_loss += loss.item()
            
        logger.info(f"Epoch {epoch+1}/{epochs} | Loss: {total_loss:.4f}")

    # --- OPTIMIZATION: JIT Compilation ---
    logger.info("⚡ Compiling model with TorchScript (JIT)...")
    model.eval()
    
    # 1. Create Dummy Input (required to trace the graph)
    dummy_input = torch.tensor([1, 2], dtype=torch.long).to(device)
    
    # 2. Trace the model
    # This converts Python code -> TorchScript IR (C++ compatible)
    traced_model = torch.jit.trace(model, dummy_input)
    
    # 6. Save Model
    save_path = "nexus_recsys_engine/artifacts/model_store/recsys_model.pth"
    torch.save(model.state_dict(), save_path)
    logger.info(f"✅ Model saved to {save_path}")

if __name__ == "__main__":
    train_model()