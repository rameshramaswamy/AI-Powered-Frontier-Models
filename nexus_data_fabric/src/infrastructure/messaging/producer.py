from confluent_kafka import Producer
from src.core.config import settings
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class OrderProducer:
    def __init__(self):
        self.conf = {
            'bootstrap.servers': settings.KAFKA_BOOTSTRAP_SERVERS,
            'client.id': 'nexus-producer-01',
            # OPTIMIZATION 1: Enable LZ4 Compression for high throughput
            'compression.type': 'lz4',
            # OPTIMIZATION: Linger allows batching on producer side (wait 5ms to group msgs)
            'linger.ms': 5,
            'batch.size': 16384, 
        }
        self.producer = Producer(self.conf)

    def delivery_report(self, err, msg):
        if err is not None:
            logger.error(f'Message delivery failed: {err}')
        else:
            logger.info(f'Message delivered to {msg.topic()} [{msg.partition()}]')

    def send_order(self, order_json: str):
        try:
            # Produce asynchronously
            self.producer.produce(
                settings.KAFKA_TOPIC_ORDERS, 
                key=None, 
                value=order_json.encode('utf-8'), 
                callback=self.delivery_report
            )
            # Wait for any outstanding messages to be delivered and delivery report callbacks to be triggered.
            self.producer.flush()
        except Exception as e:
            logger.error(f"Failed to send order to Kafka: {e}")