import json
import signal
import sys
import time
from confluent_kafka import Consumer, Producer, KafkaError, TopicPartition
from sqlalchemy.orm import Session
from sqlalchemy import create_engine
from tenacity import retry, stop_after_attempt, wait_exponential
from sqlalchemy.dialects.postgresql import insert as pg_insert 
from src.core.config import settings
from src.core.observability import (
    get_logger, start_metrics_server, 
    ORDER_PROCESSED_COUNT, ORDER_FAILED_COUNT, 
    DLQ_MESSAGES_COUNT, DB_INSERT_LATENCY
)
from src.infrastructure.storage.postgres_models import Base, OrderModel, OrderItemModel
from src.infrastructure.storage.clickhouse_db import ClickHouseManager

logger = get_logger("IngestWorker")

class ResilientIngestionWorker:
    def __init__(self):
        self.is_running = False
        
        # 1. Kafka Consumer Config (Optimized for Throughput)
        self.consumer_conf = {
            'bootstrap.servers': settings.KAFKA_BOOTSTRAP_SERVERS,
            'group.id': 'nexus-enterprise-group-v1',
            'auto.offset.reset': 'earliest',
            'enable.auto.commit': False, 
            # OPTIMIZATION: Fetch larger chunks of data from Kafka
            'fetch.min.bytes': 1024,
            'fetch.wait.max.ms': 100,
        }
        self.consumer = Consumer(self.consumer_conf)
        self.consumer.subscribe([settings.KAFKA_TOPIC_ORDERS])

        # 2. DLQ Producer (For failed messages)
        self.dlq_producer = Producer({'bootstrap.servers': settings.KAFKA_BOOTSTRAP_SERVERS})
        self.dlq_topic = f"{settings.KAFKA_TOPIC_ORDERS}.dlq"

        # 3. Connections
        self.pg_engine = create_engine(
            settings.pg_dsn, 
            pool_size=10, 
            max_overflow=20,
            pool_pre_ping=True # Auto-reconnect
        )
        # In production, use Alembic here. For prototype, we keep create_all
        Base.metadata.create_all(self.pg_engine) 
        
        self.ch_manager = ClickHouseManager()
        self.ch_manager.init_schema()

        # 4. Signal Handling (Graceful Shutdown for K8s)
        signal.signal(signal.SIGINT, self.shutdown)
        signal.signal(signal.SIGTERM, self.shutdown)

    def shutdown(self, signum, frame):
        logger.info("🛑 Received termination signal. Shutting down gracefully...")
        self.is_running = False

    def send_to_dlq(self, raw_msg, error_reason):
        """Sends failed messages to a separate topic for later analysis."""
        try:
            DLQ_MESSAGES_COUNT.inc()
            header = [('error', str(error_reason).encode('utf-8'))]
            self.dlq_producer.produce(self.dlq_topic, raw_msg, headers=header)
            self.dlq_producer.flush()
            logger.warning(f"⚠️ Message moved to DLQ: {error_reason}")
        except Exception as e:
            logger.critical(f"🔥 Failed to write to DLQ! Data loss risk. Error: {e}")

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
    def write_to_postgres(self, data):
        """Idempotent Write: If order exists, update it; otherwise insert."""
        with Session(self.pg_engine) as session:
            # 1. Prepare Order Insert Statement
            stmt = pg_insert(OrderModel).values(
                order_id=data['order_id'],
                location_id=data['location_id'],
                timestamp=data['timestamp'],
                total_amount=data['total_amount'],
                status="COMPLETED"
            )
            
            # 2. Define Conflict Strategy (Upsert)
            # If order_id exists, update total_amount and timestamp
            upsert_stmt = stmt.on_conflict_do_update(
                index_elements=['order_id'],
                set_={
                    'total_amount': stmt.excluded.total_amount,
                    'timestamp': stmt.excluded.timestamp
                }
            )
            
            session.execute(upsert_stmt)

            # 3. Handle Items (Strategy: Delete old items, re-insert new ones for simplicity)
            # Alternatively, we could do complex upserts on items, but deleting and re-adding is standard for POS revisions.
            session.query(OrderItemModel).filter(OrderItemModel.order_id == data['order_id']).delete()
            
            items_orm = [
                OrderItemModel(
                    order_id=data['order_id'], # Explicitly link foreign key
                    item_id=i['item_id'], name=i['name'], 
                    quantity=i['quantity'], unit_price=i['unit_price']
                ) for i in data['items']
            ]
            session.add_all(items_orm)
            
            session.commit()

    @DB_INSERT_LATENCY.time()
    def process_message(self, msg):
        raw_data = msg.value()
        try:
            data = json.loads(raw_data.decode('utf-8'))
            
            # Writes are idempotent, so re-processing this batch on crash is safe
            self.write_to_postgres(data)
            self.ch_manager.insert_order(data)
            
            # OPTIMIZATION 2: Batch Commit Strategy
            self.msg_count += 1
            if self.msg_count >= self.commit_batch_size:
                self.consumer.commit(asynchronous=True) # Async commit is faster
                self.msg_count = 0
                
            ORDER_PROCESSED_COUNT.inc()
            
        except json.JSONDecodeError:
            logger.error(f"❌ Malformed JSON.")
            self.send_to_dlq(raw_data, "JSON_DECODE_ERROR")
            # Must commit to move past bad message immediately
            self.consumer.commit(message=msg, asynchronous=False) 
            
        except Exception as e:
            logger.error(f"❌ Processing Error: {e}")
            ORDER_FAILED_COUNT.inc()
            self.send_to_dlq(raw_data, str(e))
            self.consumer.commit(message=msg, asynchronous=False)

    def start(self):
        logger.info("🚀 Enterprise Ingestion Worker Started (LZ4 + Batch Commit)")
        start_metrics_server()
        self.is_running = True
        
        try:
            while self.is_running:
                # OPTIMIZATION: Batch Poll (consume multiple messages if avail)
                msgs = self.consumer.consume(num_messages=10, timeout=1.0)
                
                if not msgs: continue
                
                for msg in msgs:
                    if msg.error():
                        logger.error(f"Kafka Error: {msg.error()}")
                        continue
                    self.process_message(msg)
                    
        finally:
            # Final commit before shutdown
            try:
                self.consumer.commit(asynchronous=False)
            except:
                pass
            self.consumer.close()
            logger.info("👋 Worker Shutdown Complete")
