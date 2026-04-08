"""
Worker script to consume classification jobs from RabbitMQ
Run this as a separate process: python -m app.worker
"""
import os
import sys
import logging
import time
from pathlib import Path
from dotenv import load_dotenv

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

# Load environment variables from .env.dev if present
_env_file = Path(__file__).parent.parent / ".env.dev"
if _env_file.exists():
    load_dotenv(_env_file)

from app.messaging.connection import RabbitMQConnection
from app.messaging.publisher import RabbitMQPublisher
from app.messaging.consumer import RabbitMQConsumer
from app.messaging.handlers import ClassificationJobHandler

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[logging.StreamHandler()]
)

# Suppress noisy pika internals
for _noisy in (
    "pika.adapters",
    "pika.adapters.utils",
    "pika.adapters.utils.connection_workflow",
    "pika.adapters.utils.io_services_utils",
    "pika.adapters.blocking_connection",
    "pika.channel",
    "pika.connection",
):
    logging.getLogger(_noisy).setLevel(logging.WARNING)

logger = logging.getLogger(__name__)


def main():
    """Main worker function"""
    logger.info("Starting Classification Worker...")
    
    # Get configuration from environment
    rabbitmq_url = os.getenv("RABBITMQ_URL") or None
    rabbitmq_host = os.getenv("RABBITMQ_HOST", "localhost")
    rabbitmq_port = int(os.getenv("RABBITMQ_PORT", 5672))
    rabbitmq_user = os.getenv("RABBITMQ_USER", "guest")
    rabbitmq_pass = os.getenv("RABBITMQ_PASS", "guest")
    model_path = os.getenv("MODEL_PATH", "best.pth")
    classification_queue = os.getenv("CLASSIFICATION_QUEUE", "cv_job")
    retry_delay_seconds = int(os.getenv("WORKER_RETRY_DELAY_SECONDS", 5))
    
    if rabbitmq_url:
        logger.info("RabbitMQ URL configured")
    else:
        logger.info(f"RabbitMQ Host: {rabbitmq_host}:{rabbitmq_port}")
    logger.info(f"Model Path: {model_path}")
    logger.info(f"Listening on queue: {classification_queue}")
    logger.info(f"Retry delay: {retry_delay_seconds}s")
    
    while True:
        connection = None

        try:
            # Create RabbitMQ connection
            connection = RabbitMQConnection(
                url=rabbitmq_url,
                host=rabbitmq_host,
                port=rabbitmq_port,
                username=rabbitmq_user,
                password=rabbitmq_pass
            )

            # Create publisher for sending results to chat_queue
            publisher = RabbitMQPublisher(connection)
            publisher.setup()

            # Create job handler
            handler = ClassificationJobHandler(publisher)
            handler.initialize_classifier(model_path)

            # Create consumer
            consumer = RabbitMQConsumer(
                connection=connection,
                handler=handler,
                queue_name=classification_queue
            )

            # Setup and start consuming
            consumer.setup()
            consumer.start_consuming()

        except KeyboardInterrupt:
            logger.info("Worker stopped by user")
            break
        except Exception as e:
            logger.error(f"Worker error: {e}", exc_info=True)
            logger.info(
                "Retrying worker connection in %s seconds...",
                retry_delay_seconds,
            )
            time.sleep(retry_delay_seconds)
        finally:
            if connection is not None:
                connection.close()

    logger.info("Worker shutdown complete")


if __name__ == "__main__":
    main()
