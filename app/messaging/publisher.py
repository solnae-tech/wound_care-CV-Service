"""
RabbitMQ Publisher - Send messages to chat_queue
"""
import pika
import logging
from app.messaging.connection import RabbitMQConnection
from app.schemas.detection import OutgoingChatMessage

logger = logging.getLogger(__name__)


class RabbitMQPublisher:
    """Publishes messages to RabbitMQ queues"""
    
    def __init__(self, connection: RabbitMQConnection):
        self.connection = connection
        self.channel = None
    
    def setup(self):
        """Setup channel and declare queues"""
        if not self.connection.is_connected():
            self.channel = self.connection.connect()
        else:
            self.channel = self.connection.channel
        
        # Declare chat_queue (passive=True avoids conflicts with existing queue args)
        self.channel.queue_declare(queue='chat_queue', passive=True)
        logger.info("Publisher setup complete - chat_queue declared")
    
    def publish_to_chat_queue(self, message: OutgoingChatMessage):
        """
        Publish classification result to chat_queue
        
        Args:
            message: OutgoingChatMessage with classification results
        """
        try:
            if not self.connection.is_connected():
                self.setup()
            
            # Convert message to JSON
            message_body = message.model_dump_json()
            
            # Publish message
            self.channel.basic_publish(
                exchange='',
                routing_key='chat_queue',
                body=message_body,
                properties=pika.BasicProperties(
                    delivery_mode=2,  # Make message persistent
                    content_type='application/json'
                )
            )
            
            logger.info(f"Published to chat_queue - Job ID: {message.job_id}, "
                       f"User ID: {message.user_id}, "
                       f"Result: {message.wound_description}")
            
        except Exception as e:
            logger.error(f"Failed to publish to chat_queue: {e}")
            raise
    
