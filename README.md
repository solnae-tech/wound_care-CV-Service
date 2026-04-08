# Wound Care Backend - Classification Service

FastAPI backend service for wound infection classification using PyTorch/EfficientNet.

## Architecture

```
Backend Service (FastAPI)
    ↓
RabbitMQ (cv_job queue)
    ↓
Classification Worker
    ↓ (processes image)
    ↓
RabbitMQ (chat_queue)
    ↓
Chat Service (external)
```

## Features

- Wound infection classification using EfficientNet
- Asynchronous job processing with RabbitMQ
- Docker containerization
- Separate worker process for ML inference

## Project Structure

```
backend/
├── app/
│   ├── main.py                 # FastAPI entrypoint
│   ├── worker.py               # Classification worker
│   ├── messaging/
│   │   ├── connection.py       # RabbitMQ connection
│   │   ├── consumer.py         # Queue consumer
│   │   ├── publisher.py        # Message publisher
│   │   └── handlers.py         # Job handlers
│   ├── schemas/
│   │   └── detection.py        # Pydantic schemas
│   └── services/
│       └── wound_classifier.py # ML classification service
├── docker-compose.yml
├── Dockerfile
├── requirements.txt
└── best.pth                    # Trained model (add this file)
```

## Setup

### Prerequisites

- Python 3.10+
- Docker & Docker Compose
- Trained EfficientNet model (`best.pth`)

### Installation

1. **Clone and navigate to backend:**
```bash
cd backend
```

2. **Place your trained model:**
```bash
# Copy your trained model to the backend directory
cp /path/to/your/best.pth ./best.pth
```

3. **Install dependencies (local development):**
```bash
make install
# or
pip install -r requirements.txt
```

4. **Configure environment:**
```bash
cp .env.dev .env
# Edit .env if needed
```

## Running the Service

### Option 1: Docker Compose (Recommended)

Start all services (RabbitMQ, Backend, Worker):

```bash
docker-compose up -d
```

View logs:
```bash
make logs
# or
docker-compose logs -f
```

Stop services:
```bash
docker-compose down
```

### Option 2: Local Development

Start infrastructure (RabbitMQ):
```bash
docker-compose up -d rabbitmq
```

Run backend:
```bash
make dev
# or
python -m app.main
```

Run worker (in separate terminal):
```bash
make worker
# or
python -m app.worker
```

### Option 3: Render

Deploy the API and queue consumer as two separate Render services:

- `wound-care-api` as a `web` service
- `wound-care-worker` as a `worker` service

This repository includes `render.yaml` for that split deployment. The worker does not depend on incoming API traffic and will keep retrying its RabbitMQ connection if the broker is temporarily unavailable.

Important notes for Render:

- Do not rely on the web service for queue consumption.
- The web service can sleep on the free tier; the worker should be a separate Background Worker service.
- Set the same `RABBITMQ_URL` on both services when using a hosted broker such as CloudAMQP.
- `MODEL_PATH` should stay `/app/best.pth` unless you move the model file.

## Message Format

### Incoming Message (cv_job queue)

```json
{
  "user_id": "user123",
  "job_id": "job456",
  "wound_img": "<base64_encoded_image_or_bytes>",
  "pain_level": 7,
  "description": "Red and swollen wound on left arm"
}
```

### Outgoing Message (chat_queue)

```json
{
  "user_id": "user123",
  "job_id": "job456",
  "wound_description": "Infected (Confidence: 94.5%)",
  "pain_level": 7,
  "description": "Red and swollen wound on left arm"
}
```

## API Endpoints

- `GET /` - Root endpoint with service info
- `GET /health` - Health check endpoint
- FastAPI docs: `http://localhost:8000/docs`

## Testing the Service

### Send a test message to RabbitMQ:

```python
import pika
import json
import base64

# Read image
with open("test_wound.jpg", "rb") as f:
    image_bytes = f.read()
    image_b64 = base64.b64encode(image_bytes).decode()

# Create message
message = {
    "user_id": "test_user",
    "job_id": "test_job_001",
    "wound_img": image_b64,
    "pain_level": 5,
    "description": "Test wound image"
}

# Connect and send
connection = pika.BlockingConnection(
    pika.ConnectionParameters('localhost')
)
channel = connection.channel()
channel.queue_declare(queue='cv_job', durable=True)

channel.basic_publish(
    exchange='',
    routing_key='cv_job',
    body=json.dumps(message),
    properties=pika.BasicProperties(delivery_mode=2)
)

print("Message sent!")
connection.close()
```

## Monitoring

- **RabbitMQ Management UI:** http://localhost:15672 (guest/guest)
- **API Documentation:** http://localhost:8000/docs
- **Worker Logs:** `docker-compose logs -f worker`

## Configuration

Edit `.env` or environment variables in `docker-compose.yml`:

```env
# RabbitMQ (preferred for hosted brokers)
RABBITMQ_URL=amqps://username:password@host/vhost

# RabbitMQ (fallback for local/plain connections)
RABBITMQ_HOST=localhost
RABBITMQ_PORT=5672
RABBITMQ_USER=guest
RABBITMQ_PASS=guest

# Queues
CLASSIFICATION_QUEUE=cv_job
CHAT_QUEUE=chat_queue

# Model
MODEL_PATH=best.pth
```

## Development

### Clean up:
```bash
make clean
```

## Production Considerations

1. **Model Security:** Store model file securely (S3, volume mount)
2. **Environment Variables:** Use proper secrets management
3. **Scaling:** Run multiple worker instances for load
4. **Monitoring:** Add Prometheus/Grafana for metrics
5. **Logging:** Centralized logging (ELK stack)
6. **Error Handling:** Dead letter queues for failed jobs

## Troubleshooting

**Worker can't find model:**
- Ensure `best.pth` is in the correct location
- Check MODEL_PATH environment variable

**RabbitMQ connection failed:**
- Verify RabbitMQ is running: `docker-compose ps`
- Check credentials in `.env`

## License

MIT
