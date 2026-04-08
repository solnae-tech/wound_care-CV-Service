"""
Wound Classification ML Service
Loads EfficientNet model and provides infection detection
"""
import torch
import torch.nn as nn
from torchvision import transforms
from torchvision.models import efficientnet_b0
from PIL import Image
import io
import requests
from pathlib import Path
from typing import Tuple, Dict
import logging

logger = logging.getLogger(__name__)


class WoundClassifier:
    """Wound infection classifier using EfficientNet"""
    
    def __init__(self, model_path: str = "best.pth"):
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        self.classes = ["Infected", "Non-Infected"]
        self.model_path = model_path
        self.model = None
        self.transform = None
        self._initialize()
        
    def _initialize(self):
        """Initialize model and transforms"""
        try:
            # Load model architecture
            self.model = efficientnet_b0(weights=None)
            
            # Modify classifier for binary classification
            in_features = self.model.classifier[1].in_features
            self.model.classifier = nn.Sequential(
                nn.Dropout(0.5),
                nn.Linear(in_features, 2)
            )
            
            # Load trained weights
            if Path(self.model_path).exists():
                self.model.load_state_dict(
                    torch.load(self.model_path, map_location=self.device)
                )
                logger.info(f"Model loaded from {self.model_path}")
            else:
                logger.warning(f"Model file not found: {self.model_path}")
                raise FileNotFoundError(f"Model file not found: {self.model_path}")
            
            self.model = self.model.to(self.device)
            self.model.eval()
            
            # Define image transforms
            self.transform = transforms.Compose([
                transforms.Resize((224, 224)),
                transforms.ToTensor(),
                transforms.Normalize([0.485, 0.456, 0.406],
                                   [0.229, 0.224, 0.225])
            ])
            
            logger.info(f"Wound classifier initialized on device: {self.device}")
            
        except Exception as e:
            logger.error(f"Failed to initialize wound classifier: {e}")
            raise
    
    def classify_from_url(self, image_url: str) -> Dict[str, any]:
        """
        Classify wound image from a URL (e.g. Supabase blob URL)

        Args:
            image_url: Public URL to the image

        Returns:
            Dict with prediction, confidence, and class probabilities
        """
        try:
            response = requests.get(image_url, timeout=10)
            response.raise_for_status()
            return self.classify_from_bytes(response.content)
        except Exception as e:
            logger.error(f"Error classifying image from URL: {e}")
            raise

    def classify_from_bytes(self, image_bytes: bytes) -> Dict[str, any]:
        """
        Classify wound image from bytes
        
        Args:
            image_bytes: Image data as bytes
            
        Returns:
            Dict with prediction, confidence, and class probabilities
        """
        try:
            # Load image from bytes
            image = Image.open(io.BytesIO(image_bytes)).convert("RGB")
            return self.classify_image(image)
            
        except Exception as e:
            logger.error(f"Error classifying image from bytes: {e}")
            raise
    
    def classify_from_path(self, image_path: str) -> Dict[str, any]:
        """
        Classify wound image from file path
        
        Args:
            image_path: Path to image file
            
        Returns:
            Dict with prediction, confidence, and class probabilities
        """
        try:
            image = Image.open(image_path).convert("RGB")
            return self.classify_image(image)
            
        except Exception as e:
            logger.error(f"Error classifying image from path: {e}")
            raise
    
    def classify_image(self, image: Image.Image) -> Dict[str, any]:
        """
        Classify wound image
        
        Args:
            image: PIL Image object
            
        Returns:
            Dict with prediction, confidence, and class probabilities
        """
        try:
            # Transform image
            image_tensor = self.transform(image).unsqueeze(0).to(self.device)
            
            # Prediction
            with torch.no_grad():
                output = self.model(image_tensor)
                probs = torch.softmax(output, dim=1)
                confidence, pred = torch.max(probs, 1)
            
            # Prepare result
            result = {
                "prediction": self.classes[pred.item()],
                "confidence": float(confidence.item()),
                "confidence_percent": float(confidence.item() * 100),
                "probabilities": {
                    "infected": float(probs[0][0].item()),
                    "non_infected": float(probs[0][1].item())
                },
                "is_infected": pred.item() == 0  # 0 = Infected
            }
            
            logger.info(f"Classification result: {result['prediction']} "
                       f"({result['confidence_percent']:.2f}%)")
            
            return result
            
        except Exception as e:
            logger.error(f"Error during classification: {e}")
            raise


# Global classifier instance
_classifier_instance = None


def get_classifier(model_path: str = "best.pth") -> WoundClassifier:
    """Get or create global classifier instance"""
    global _classifier_instance
    if _classifier_instance is None:
        _classifier_instance = WoundClassifier(model_path)
    return _classifier_instance
