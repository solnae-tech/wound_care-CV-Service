"""
RabbitMQ Consumer - Listen for classification jobs
"""
import json
import logging
import asyncio
from app.messaging.connection import RabbitMQConnection
from app.messaging.handlers import ClassificationJobHandler
from app.schemas.detection import IncomingClassificationJob


logger = logging.getLogger(__name__)


class RabbitMQConsumer:
    """Consumes messages from RabbitMQ queues"""
    
    def __init__(
        self,
        connection: RabbitMQConnection,
        handler: ClassificationJobHandler,
        queue_name: str = "cv_job"
    ):
        self.connection = connection
        self.handler = handler
        self.queue_name = queue_name
        self.channel = None
    
    def setup(self):
        """Setup channel and declare queue"""
        if not self.connection.is_connected():
            self.channel = self.connection.connect()
        else:
            self.channel = self.connection.channel
        
        # Declare queue
        self.channel.queue_declare(queue=self.queue_name, durable=True)
        
        # Set QoS - process one message at a time
        self.channel.basic_qos(prefetch_count=1)
        
        logger.info(f"[CONSUMER] Ready - listening on '{self.queue_name}'")
    
    def _callback(self, ch, method, properties, body):
        """Callback function for incoming messages"""
        try:
            message_data = json.loads(body)
            job = IncomingClassificationJob(**message_data)

            logger.info(f"[JOB {job.job_id}] Received | user={job.user_id}")

            try:
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
                loop.run_until_complete(
                    self.handler.handle_classification_job(job)
                )
                loop.close()

                ch.basic_ack(delivery_tag=method.delivery_tag)
                logger.info(f"[JOB {job.job_id}] Acknowledged")

            except Exception as e:
                logger.error(f"[JOB {job.job_id}] Processing failed: {e}")
                ch.basic_nack(delivery_tag=method.delivery_tag, requeue=True)

        except Exception as e:
            logger.error(f"[PARSE ERROR] Failed to parse message: {e}")
            ch.basic_nack(delivery_tag=method.delivery_tag, requeue=False)
    
    def start_consuming(self):
        """Start consuming messages"""
        try:
            logger.info(f"Starting to consume from {self.queue_name}")
            
            self.channel.basic_consume(
                queue=self.queue_name,
                on_message_callback=self._callback,
                auto_ack=False  # Manual acknowledgment
            )
            
            logger.info("[CONSUMER] Waiting for jobs...")
            self.channel.start_consuming()
            
        except KeyboardInterrupt:
            logger.info("Consumer stopped by user")
            self.stop_consuming()
        except Exception as e:
            logger.error(f"Error while consuming: {e}")
            raise
    
    def stop_consuming(self):
        """Stop consuming messages"""
        try:
            if self.channel:
                self.channel.stop_consuming()
            logger.info("Stopped consuming messages")
        except Exception as e:
            logger.error(f"Error stopping consumer: {e}")
