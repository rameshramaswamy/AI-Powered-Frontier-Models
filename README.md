**Nexus** is a self-hosted, privacy-centric, enterprise-grade AI platform designed specifically for high-volume Restaurant POS systems. It integrates **Demand Forecasting**, **Real-Time Upselling**, and **Generative AI Staff Assistance** into a unified, modular architecture.

Unlike cloud-wrapper solutions, Nexus runs entirely on your infrastructure (On-Premise or Private Cloud), ensuring data sovereignty, sub-millisecond latency, and zero dependency on external APIs like OpenAI.

---

## High-Level Architecture

The platform follows a **Hybrid Lambda Architecture**, combining Batch Processing (Forecasting) with Real-Time Inference (Upselling).

```mermaid
graph TD
    subgraph "Edge / Store"
        POS[POS Terminal]
    end

    subgraph "Nexus Data Fabric (Phase 1)"
        Kafka[Apache Kafka]
        Redis[Redis Cache]
        ClickHouse[ClickHouse Warehouse]
    end

    subgraph "Real-Time Bridge (Phase 3)"
        API[FastAPI Gateway]
        L1[L1 Memory Cache]
    end

    subgraph "AI Engines"
        RecSys[RecSys Engine (Phase 4)<br/>TorchServe]
        GenAI[Staff Copilot (Phase 5)<br/>vLLM + Qdrant]
        Forecast[Inventory Engine (Phase 2)<br/>ONNX / XGBoost]
    end

    subgraph "MLOps (Phase 6)"
        Airflow[Apache Airflow]
        Feast[Feast Feature Store]
        Evidently[Drift Detection]
        MLflow[Model Registry]
    end

    POS -->|Orders| API
    API -->|Async Event| Kafka
    Kafka --> ClickHouse

    POS -->|Get Upsell| API
    API -->|L1 Hit| POS
    API -->|L2 Hit| Redis
    API -->|Miss| RecSys

    POS -->|Chat Query| GenAI

    Airflow -->|Retrain| Forecast
    Forecast -->|Prep List| POS
```

---

## Modules Overview

The platform is divided into 6 strictly decoupled phases (modules).

| Module                  | Directory               | Purpose                                                                                          | Key Tech                               |
| :---------------------- | :---------------------- | :----------------------------------------------------------------------------------------------- | :------------------------------------- |
| **1. Data Fabric**      | `nexus_data_fabric`     | The central nervous system. Ingests POS events via Kafka and stores them in ClickHouse/Postgres. | Kafka, ClickHouse, Postgres, Pydantic  |
| **2. Forecast Engine**  | `nexus_forecast_engine` | Batch AI for Inventory Management. Predicts tomorrow's ingredient usage.                         | XGBoost, ONNX, Pandas, FPDF            |
| **3. Real-Time Bridge** | `nexus_realtime_bridge` | Low-latency API Gateway (< 5ms) connecting POS to AI. Handles Caching.                           | FastAPI, Redis, Nginx, Gunicorn        |
| **4. RecSys Engine**    | `nexus_recsys_engine`   | Deep Learning Upsell Engine. Suggests items based on cart contents.                              | PyTorch, TorchServe, INT8 Quantization |
| **5. GenAI Copilot**    | `nexus_genai_copilot`   | RAG-based Chatbot for SOPs and Staff Training.                                                   | vLLM, Llama-3, Qdrant, LangChain       |
| **6. MLOps Pipeline**   | `nexus_mlops_pipeline`  | Automation suite. Retrains models, checks data drift, and manages rollout.                       | Airflow, Feast, Evidently, Kubernetes  |

---

## Key Features & Optimizations

### **Performance**

- **O(1) Inference:** The RecSys engine pre-computes similarity matrices, reducing neural network lookup time to nanoseconds.
- **Nano-Caching:** Phase 3 implements L1 (Memory) + L2 (Redis) caching to serve "Hot Items" (e.g., Burgers) without network calls.
- **Binary Protocols:** Uses **MsgPack** and **LZ4 Compression** to reduce internal network bandwidth by 70%.
- **Quantization:** All models (Llama-3 and NCF) are quantized to **INT8/AWQ**, allowing them to run on consumer-grade hardware.

### **Resilience**

- **Circuit Breakers:** If the AI Engine is slow (>200ms), the API automatically falls back to static rules to prevent POS lag.
- **Automated Rollback:** MLOps pipeline watches Canary deployments. If Error Rate > 1%, it reverts changes automatically.
- **Drift Detection:** Evidently AI monitors data distributions weekly and triggers retraining if customer behavior changes.

### **Intelligence**

- **Context-Aware RAG:** The Copilot rewrites ambiguous follow-up questions ("What if _it_ is short?") before searching the Vector DB.
- **Hyperparameter Tuning:** Forecasting models auto-tune themselves using **Optuna** every week.

---

## Technology Stack

- **Languages:** Python 3.10+, Rust (internal libs), SQL.
- **Infrastructure:** Docker Compose, Kubernetes (Helm), Nginx.
- **Databases:**
  - _Transactional:_ PostgreSQL 15
  - _Analytical:_ ClickHouse
  - _Vector:_ Qdrant
  - _Cache:_ Redis 7
- **AI Frameworks:** PyTorch, XGBoost, vLLM, Sentence-Transformers.
- **Serving:** TorchServe (Netty), FastAPI (Uvicorn/Gunicorn), ONNX Runtime.
- **Ops:** Apache Airflow, MLflow, Prometheus, Grafana.

---

## Getting Started

### Prerequisites

- **Docker & Docker Compose** (v2.0+)
- **NVIDIA GPU** (Optional, but required for Phase 5 vLLM. CPU fallback available for other phases).
- **RAM:** Minimum 16GB (32GB recommended for full stack).

### 1. Installation

Each module is designed to be pluggable. You can run the Core (Phase 1 & 3) without the Heavy Compute (Phase 5).

```bash
# Clone the repository
git clone https://github.com/your-org/nexus-ai-platform.git
cd nexus-ai-platform

# Generate Project Structure (if starting from scratch using provided scripts)
python scripts/generate_scaffold_all.py
```

### 2. Launching the Data Foundation (Phase 1)

This must be running first.

```bash
cd nexus_data_fabric/deploy/docker
docker-compose up -d
# Wait 30s for Kafka/ClickHouse to initialize
```

### 3. Launching the Real-Time API & RecSys (Phase 3 & 4)

```bash
# Start the Inference Server
cd ../../../nexus_recsys_engine/deploy/docker
docker-compose up -d

# Start the Gateway & Cache
cd ../../../nexus_realtime_bridge/deploy/docker
docker-compose up -d
```

### 4. Launching the GenAI Copilot (Phase 5)

```bash
cd ../../../nexus_genai_copilot/deploy/docker
docker-compose up -d
```

---

## API Reference

### 1. Upsell Recommendation

**Endpoint:** `POST http://localhost:8080/recommend`  
**Latency:** < 10ms (Cache), < 200ms (AI)

```bash
curl -X POST http://localhost:8080/recommend \
  -H "Content-Type: application/json" \
  -d '{"cart_items": ["Double Burger"], "location_id": "NYC-01"}'
```

**Response:**

```json
{
  "upsell_item": "Craft Beer",
  "confidence": 0.92,
  "source": "ai_inference"
}
```

### 2. Staff Copilot (Streaming)

**Endpoint:** `POST http://localhost:5000/chat_stream`

```bash
curl -N -X POST http://localhost:5000/chat_stream \
  -H "Content-Type: application/json" \
  -d '{"query": "How do I void a transaction?"}'
```

### 3. Infrastructure Health

**Endpoint:** `GET http://localhost:8080/metrics`  
Exposes Prometheus metrics for Grafana.

---

## Monitoring & Maintenance

- **Airflow UI:** `http://localhost:8080` (Credentials: `admin`/`admin`). Used to monitor weekly retraining jobs.
- **Drift Reports:** Located in `nexus_mlops_pipeline/artifacts/reports/drift_report.html`.
- **Model Registry:** Accessed via MLflow UI (default port 5000).

---

## License

Proprietary Enterprise License. Unauthorized copying or distribution is strictly prohibited.
