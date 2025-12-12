import torch
import torch.nn as nn
import torch.nn.functional as F

class Item2ItemNCF(nn.Module):
    def __init__(self, num_items: int, embedding_dim: int = 64):
        super(Item2ItemNCF, self).__init__()
        self.num_items = num_items
        
        # 1. Embedding Layer
        # Represents every menu item as a vector of numbers
        self.item_embeddings = nn.Embedding(num_items, embedding_dim)
        
        # 2. Dense Layers (The "Reasoning" Part)
        # We transform the embedding to predict likelihood of next item
        self.fc1 = nn.Linear(embedding_dim, 128)
        self.dropout = nn.Dropout(0.2)
        self.fc2 = nn.Linear(128, num_items) # Output layer: Score for every item in menu

    def forward(self, item_indices):
        # item_indices shape: [batch_size]
        
        # Look up embeddings
        x = self.item_embeddings(item_indices) # [batch_size, embedding_dim]
        
        # Pass through network
        x = F.relu(self.fc1(x))
        x = self.dropout(x)
        logits = self.fc2(x) # [batch_size, num_items]
        
        # Return raw logits (Softmax is applied during inference/loss)
        return logits