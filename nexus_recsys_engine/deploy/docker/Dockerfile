FROM pytorch/torchserve:latest-cpu

# Switch to root to install dependencies if needed (optional)
# USER root
# RUN pip install pandas numpy
# USER model-server

# Copy the Model Archive (.mar) generated in the previous step
COPY nexus_recsys_engine/artifacts/model_store/recsys.mar /home/model-server/model_store/

# Copy configuration
COPY nexus_recsys_engine/deploy/config/config.properties /home/model-server/config.properties

# Start TorchServe with the model loaded
CMD ["torchserve", \
     "--start", \
     "--model-store", "/home/model-server/model_store", \
     "--models", "recsys=recsys.mar", \
     "--ts-config", "/home/model-server/config.properties"]