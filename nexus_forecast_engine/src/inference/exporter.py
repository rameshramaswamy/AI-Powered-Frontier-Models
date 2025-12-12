import os
import onnxmltools
from onnxmltools.convert.common.data_types import FloatTensorType
import xgboost as xgb
import logging
from onnxruntime.quantization import quantize_dynamic, QuantType

logger = logging.getLogger(__name__)

class ModelExporter:
    def export_to_onnx(self, model: xgb.XGBRegressor, feature_count: int, output_path: str):
        """
        Converts trained XGBoost model to ONNX format.
        """
        try:
            # 1. Define Input Shape
            # The input is a Float Tensor of shape [None, feature_count]
            # None indicates variable batch size (we can predict 1 or 1000 items at once)
            initial_types = [('float_input', FloatTensorType([None, feature_count]))]

            # 2. Convert
            logger.info("Converting model to ONNX...")
            onnx_model = onnxmltools.convert_xgboost(model, initial_types=initial_types)
            base_path = output_path.replace(".onnx", "_float32.onnx")
            # 3. Ensure directory exists
            os.makedirs(os.path.dirname(base_path), exist_ok=True)

            # 4. Save
            onnxmltools.utils.save_model(onnx_model, base_path)
            logger.info(f"✅ Model successfully exported to: {base_path}")

            logger.info("⚡ Applying Dynamic Quantization (INT8)...")
            
            quantize_dynamic(
                model_input=base_path,
                model_output=output_path, # The final path we want to use
                weight_type=QuantType.QUInt8 # Unsigned 8-bit Integer
            )
            
            logger.info(f"✅ Quantized Model saved to: {output_path}")
            
            # Cleanup intermediate float32 file
            if os.path.exists(base_path):
                os.remove(base_path)

            
        except Exception as e:
            logger.error(f"❌ ONNX Export failed: {e}")
            raise e