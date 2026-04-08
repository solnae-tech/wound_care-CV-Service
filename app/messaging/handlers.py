"""
Message Handler - Process wound classification jobs
"""
import logging
from typing import Optional
from app.schemas.detection import (
    IncomingClassificationJob,
    OutgoingChatMessage,
)
from app.services.wound_classifier import get_classifier
from app.messaging.publisher import RabbitMQPublisher

logger = logging.getLogger(__name__)


class ClassificationJobHandler:
    """Handles incoming wound classification jobs"""
    
    def __init__(self, publisher: RabbitMQPublisher):
        self.publisher = publisher
        self.classifier = None
    
    def initialize_classifier(self, model_path: str = "best.pth"):
        """Initialize the ML classifier"""
        try:
            self.classifier = get_classifier(model_path)
            logger.info("Classifier initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize classifier: {e}")
            raise
    
    async def handle_classification_job(
        self,
        job_data: IncomingClassificationJob
    ) -> Optional[OutgoingChatMessage]:
        """
        Process a classification job
        
        Args:
            job_data: Incoming classification job with image and metadata
            
        Returns:
            OutgoingChatMessage to be sent to chat_queue
        """
        try:
            if self.classifier is None:
                self.initialize_classifier()

            logger.info(f"[JOB {job_data.job_id}] Downloading image from Supabase...")
            # Classify the wound image from Supabase URL
            classification_result = self.classifier.classify_from_url(
                job_data.wound_img
            )

            wound_description = (
                f"{classification_result['prediction']} "
                f"(Confidence: {classification_result['confidence_percent']:.1f}%)"
            )

            logger.info(f"[JOB {job_data.job_id}] Classification result: {wound_description}")

            outgoing_message = OutgoingChatMessage(
                user_id=job_data.user_id,
                job_id=job_data.job_id,
                wound_description=wound_description,
                pain_level=job_data.pain_level,
                description=job_data.description
            )

            self.publisher.publish_to_chat_queue(outgoing_message)
            logger.info(f"[JOB {job_data.job_id}] Result published to chat_queue")

            return outgoing_message

        except Exception as e:
            logger.error(f"[JOB {job_data.job_id}] Error: {e}")
            self._send_error_message(job_data, str(e))
            raise
    
    def _send_error_message(self, job_data: IncomingClassificationJob, error: str):
        """Send error message to chat_queue"""
        try:
            error_message = OutgoingChatMessage(
                user_id=job_data.user_id,
                job_id=job_data.job_id,
                wound_description=f"Error: Classification failed - {error}",
                pain_level=job_data.pain_level,
                description=job_data.description
            )
            self.publisher.publish_to_chat_queue(error_message)
        except Exception as e:
            logger.error(f"Failed to send error message: {e}")
