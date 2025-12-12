import torch
import torch.nn.functional as F
import os
import json
import logging
from ts.torch_handler.base_handler import BaseHandler

# We rely on the JIT model loaded in the previous step
# If not using JIT, import the class as before

logger = logging.getLogger(__name__)

class PreComputedRecSysHandler(BaseHandler):
    def __init__(self):
        super(PreComputedRecSysHandler, self).__init__()
        self.initialized = False
        self.vocab = {}
        self.idx_to_item = {}
        # OPTIMIZATION: The Lookup Table
        self.similarity_matrix = None 

    def initialize(self, context):
        """
        Loads model, then pre-calculates Top-3 recommendations for EVERY item.
        """
        properties = context.system_properties
        model_dir = properties.get("model_dir")
        self.device = torch.device("cpu")

        # 1. Load Vocab
        with open(os.path.join(model_dir, "vocab.json"), "r") as f:
            self.vocab = json.load(f)
            self.idx_to_item = {int(v): k for k, v in self.vocab.items()}

        # 2. Load JIT Model
        model_pt_path = os.path.join(model_dir, "recsys_model.pt")
        self.model = torch.jit.load(model_pt_path, map_location=self.device)
        self.model.eval()

        # 3. OPTIMIZATION: Pre-compute All-to-All Similarity
        logger.info("⚡ Pre-computing O(1) Similarity Matrix for all items...")
        
        num_items = len(self.vocab)
        # Create input tensor for ALL items: [0, 1, 2, ... N]
        all_items_tensor = torch.arange(num_items, dtype=torch.long).to(self.device)
        
        with torch.no_grad():
            # Run model on everything at once
            logits = self.model(all_items_tensor) # Shape: [num_items, num_items]
            
            # Apply Softmax and get Top-3 indices for everyone
            probs = F.softmax(logits, dim=1)
            _, self.top_indices = torch.topk(probs, k=3, dim=1)
            
            # We don't even need to store the model weights anymore, just the indices!
            # But we keep model ref just in case.
            
        logger.info(f"✅ Pre-computation complete. Matrix Size: {self.top_indices.shape}")
        self.initialized = True

    def preprocess(self, data):
        """Convert input item names to IDs."""
        preprocessed_data = []
        for row in data:
            input_data = row.get("data") or row.get("body")
            if isinstance(input_data, (bytes, bytearray)):
                input_data = json.loads(input_data.decode("utf-8"))
            
            item_name = input_data.get("item")
            item_idx = self.vocab.get(str(item_name), 0)
            preprocessed_data.append(item_idx)
        
        return torch.tensor(preprocessed_data, dtype=torch.long).to(self.device)

    def inference(self, input_tensor):
        """
        OPTIMIZATION: O(1) Lookup instead of Neural Forward Pass.
        input_tensor contains indices [5, 12, ...]
        We just slice the pre-computed matrix.
        """
        # Simply look up the row corresponding to the input item
        # self.top_indices shape: [num_items, 3]
        # output shape: [batch_size, 3]
        return self.top_indices[input_tensor]

    def postprocess(self, inference_output):
        """
        Input: Tensor of Top Indices [batch_size, 3]
        """
        response = []
        # inference_output is already the top indices, no torch.topk needed here!
        top_indices = inference_output
        
        for i in range(len(top_indices)):
            recommendations = []
            for idx in top_indices[i]:
                item_name = self.idx_to_item.get(idx.item(), "Unknown")
                recommendations.append(item_name)
            response.append({"recommendations": recommendations})
            
        return response