import torch
from torch.utils.data import Dataset
import pandas as pd
import numpy as np

class UpsellDataset(Dataset):
    def __init__(self, pairs_df: pd.DataFrame, num_items: int):
        """
        pairs_df: DataFrame with columns ['anchor_id', 'target_id']
        """
        self.anchors = torch.tensor(pairs_df['anchor_id'].values, dtype=torch.long)
        self.targets = torch.tensor(pairs_df['target_id'].values, dtype=torch.long)
        self.num_items = num_items

    def __len__(self):
        return len(self.anchors)

    def __getitem__(self, idx):
        return self.anchors[idx], self.targets[idx]

class Vocabulary:
    """Helper to map Item Names to Integer IDs"""
    def __init__(self):
        self.item_to_idx = {}
        self.idx_to_item = {}

    def fit(self, item_names: list):
        # Add a special "UNK" (Unknown) token at 0
        unique_items = sorted(list(set(item_names)))
        self.item_to_idx = {name: i+1 for i, name in enumerate(unique_items)}
        self.item_to_idx["UNK"] = 0
        self.idx_to_item = {i: name for name, i in self.item_to_idx.items()}

    def transform(self, item_name):
        return self.item_to_idx.get(item_name, 0)
    
    def inverse_transform(self, idx):
        return self.idx_to_item.get(idx, "UNK")
        
    def __len__(self):
        return len(self.item_to_idx)