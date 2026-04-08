"""
Pydantic schemas for detection/classification messages
"""
from pydantic import BaseModel, Field


class IncomingClassificationJob(BaseModel):
    """Incoming message from queue for wound classification"""
    user_id: str = Field(..., description="User ID")
    job_id: str = Field(..., description="Job ID")
    wound_img: str = Field(..., description="Supabase URL to wound image")
    pain_level: int = Field(..., ge=0, le=10, description="Pain level (0-10)")
    description: str = Field(..., description="User description of wound")


class OutgoingChatMessage(BaseModel):
    """Outgoing message to chat_queue with classification result"""
    user_id: str = Field(..., description="User ID")
    job_id: str = Field(..., description="Job ID")
    wound_description: str = Field(..., description="Classification result (Infected/Non-Infected)")
    pain_level: int = Field(..., ge=0, le=10, description="Pain level (0-10)")
    description: str = Field(..., description="User description of wound")
    
    class Config:
        json_schema_extra = {
            "example": {
                "user_id": "user123",
                "job_id": "job456",
                "wound_description": "Infected",
                "pain_level": 7,
                "description": "Red and swollen wound on left arm"
            }
        }
