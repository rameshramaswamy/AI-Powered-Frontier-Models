import os
import subprocess
import logging

logging.basicConfig(level=logging.INFO)

def archive():
    project_root = "nexus_recsys_engine"
    
    # Paths
    model_file = f"{project_root}/artifacts/model_store/recsys_model.pth"
    # We copy the model definition file to a temp spot or ref it directly if archiver allows
    # The --extra-files argument is comma separated
    source_model_def = f"{project_root}/src/model/ncf_model.py"
    vocab_file = f"{project_root}/artifacts/model_store/vocab.json"
    handler_file = f"{project_root}/src/serving/handler.py"
    export_path = f"{project_root}/artifacts/model_store"
    model_name = "recsys"
    
    # Validation
    if not os.path.exists(model_file):
        print(f"❌ Model file missing: {model_file}")
        return

    print("📦 Archiving Model for TorchServe...")
    
    # Command Construction
    # torch-model-archiver --model-name recsys --version 1.0 
    # --model-file ... --serialized-file ... --handler ... --extra-files ...
    
    cmd = [
        "torch-model-archiver",
        f"--model-name {model_name}",
        "--version 1.0",
        f"--serialized-file {model_file}",
        f"--handler {handler_file}",
        f"--extra-files {source_model_def},{vocab_file}",
        f"--export-path {export_path}",
        "--force"
    ]
    
    full_cmd = " ".join(cmd)
    
    try:
        subprocess.check_call(full_cmd, shell=True)
        print(f"✅ Model Archive created at: {export_path}/{model_name}.mar")
    except subprocess.CalledProcessError as e:
        print(f"❌ Archiving failed: {e}")

if __name__ == "__main__":
    archive()