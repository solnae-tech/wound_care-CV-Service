"""
RabbitMQ Connection Manager
"""
import pika
import logging
from typing import Optional
from pika.adapters.blocking_connection import BlockingChannel
from pika.adapters.blocking_connection import BlockingConnection

logger = logging.getLogger(__name__)


class RabbitMQConnection:
    """RabbitMQ connection manager"""
    
    def __init__(
        self,
        url: Optional[str] = None,
        host: str = "localhost",
        port: int = 5672,
        username: str = "guest",
        password: str = "guest",
        virtual_host: str = "/"
    ):
        self.url = url
        self.host = host
        self.port = port
        self.username = username
        self.password = password
        self.virtual_host = virtual_host
        self.connection: Optional[BlockingConnection] = None
        self.channel: Optional[BlockingChannel] = None
    
    def connect(self) -> BlockingChannel:
        """Establish connection and return channel"""
        try:
            if self.url:
                parameters = pika.URLParameters(self.url)
                parameters.heartbeat = 600
                parameters.blocked_connection_timeout = 300

            else:
                credentials = pika.PlainCredentials(self.username, self.password)
                parameters = pika.ConnectionParameters(
                    host=self.host,
                    port=self.port,
                    virtual_host=self.virtual_host,
                    credentials=credentials,
                    heartbeat=600,
                    blocked_connection_timeout=300
                )
            
            self.connection = pika.BlockingConnection(parameters)
            self.channel = self.connection.channel()
            
            logger.info("Connected to RabbitMQ")
            return self.channel
            
        except Exception as e:
            logger.error(f"Failed to connect to RabbitMQ: {e}")
            raise

    def close(self):
        """Close connection"""
        try:
            if self.channel and not self.channel.is_closed:
                self.channel.close()
            if self.connection and not self.connection.is_closed:
                self.connection.close()
            logger.info("RabbitMQ connection closed")
        except Exception as e:
            logger.error(f"Error closing RabbitMQ connection: {e}")
    
    def is_connected(self) -> bool:
        """Check if connection is active"""
        return (
            self.connection is not None 
            and self.connection.is_open 
            and self.channel is not None 
            and self.channel.is_open
        )
