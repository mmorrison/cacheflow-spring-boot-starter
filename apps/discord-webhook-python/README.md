# Discord Webhook Integration - Python/FastAPI Implementation

## Overview

This is a complete rewrite of the Discord webhook integration service, migrated from Java/Spring Boot to Python/FastAPI. This version provides better performance, easier maintenance, and improved developer experience while maintaining all the original functionality.

## What's New

### Architecture Changes
- **Framework**: Migrated from Spring Boot (Java) to FastAPI (Python)
- **Security**: Maintained HMAC-SHA256 signature validation with timing-safe comparison
- **Performance**: Improved async processing with Python's async/await
- **Validation**: Enhanced validation using Pydantic models
- **Testing**: Comprehensive test suite with pytest
- **Documentation**: Automatic API documentation with FastAPI

### Key Features
- **FastAPI Webhooks**: High-performance async webhook processing
- **Security**: Robust HMAC-SHA256 signature validation with replay attack prevention
- **Content Detection**: Intelligent content submission detection and classification
- **User Validation**: Risk-based user trust scoring
- **Caching**: In-memory caching for duplicate event prevention
- **Monitoring**: Health checks and service statistics
- **Testing**: 80%+ test coverage with unit and integration tests

## Quick Start

### Prerequisites
- Python 3.8 or higher
- pip or uv package manager

### Installation

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd apps/discord-webhook-python
   ```

2. **Create virtual environment**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   # or with uv:
   uv pip install -r requirements.txt
   ```

4. **Set up environment variables**
   ```bash
   cp .env.example .env
   # Edit .env with your Discord webhook secret
   ```

### Running the Service

**Development:**
```bash
# Run with auto-reload
python main.py

# Or with uvicorn directly
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

**Production:**
```bash
# Using gunicorn
gunicorn main:app -w 4 -k uvicorn.workers.UvicornWorker --bind 0.0.0.0:8000

# Using uvicorn
uvicorn main:app --host 0.0.0.0 --port 8000 --workers 4
```

### Testing

**Run all tests:**
```bash
pytest

# Run with coverage
pytest --cov=app --cov-report=html
```

**Run specific test categories:**
```bash
pytest -m unit          # Unit tests only
pytest -m integration  # Integration tests only
pytest -v              # Verbose output
```

## Configuration

### Environment Variables

| Variable | Description | Default | Required |
|----------|-------------|---------|----------|
| `DISCORD_WEBHOOK_SECRET` | Discord webhook signature secret | - | **Yes** |
| `DISCORD_SERVER_HOST` | Server host address | `0.0.0.0` | No |
| `DISCORD_SERVER_PORT` | Server port | `8000` | No |
| `DISCORD_DEBUG` | Debug mode | `False` | No |
| `DISCORD_LOG_LEVEL` | Logging level | `INFO` | No |
| `DISCORD_WEBHOOK_SIGNATURE_TOLERANCE` | Signature tolerance in seconds | `300` | No |
| `DISCORD_CONTENT_KEYWORDS` | Content detection keywords | `submit,content,article,video,guide` | No |

### Settings File

The application uses `pydantic-settings` for configuration management. Create a `.env` file based on `.env.example`:

```env
DISCORD_WEBHOOK_SECRET=your_actual_webhook_secret_here
DISCORD_SERVER_HOST=0.0.0.0
DISCORD_SERVER_PORT=8000
DISCORD_DEBUG=False
DISCORD_LOG_LEVEL=INFO
DISCORD_WEBHOOK_SIGNATURE_TOLERANCE=300
DISCORD_CONTENT_KEYWORDS=submit,content,article,video,guide,news,strategy
```

## API Documentation

### Automatic Documentation

FastAPI provides automatic API documentation:

- **Swagger UI**: `http://localhost:8000/docs`
- **ReDoc**: `http://localhost:8000/redoc`
- **OpenAPI Schema**: `http://localhost:8000/openapi.json`

### Endpoints

#### POST /api/webhooks/discord
**Description**: Receive and process Discord webhook events

**Headers**:
- `X-Signature-Ed25519`: Discord webhook signature
- `X-Signature-Timestamp`: Event timestamp

**Body**: Discord webhook event JSON

**Response**: 
```json
{
  "message": "Webhook received and processed successfully"
}
```

#### GET /api/webhooks/health
**Description**: Health check endpoint

**Response**:
```json
{
  "status": "healthy",
  "service": "discord-webhook-integration",
  "version": "1.0.0"
}
```

#### GET /api/webhooks/test
**Description**: Test endpoint with configuration information

**Response**:
```json
{
  "message": "Discord webhook integration test endpoint",
  "server_port": 8000,
  "content_keywords": ["submit", "content", "article", "video", "guide"],
  "signature_tolerance": 300
}
```

## Discord Setup

### 1. Create Discord Application

1. Go to [Discord Developer Portal](https://discord.com/developers/applications)
2. Create a new application
3. Create a bot user
4. Copy the bot token

### 2. Set Up Webhook

1. Get your server ID
2. Use Discord API to create a webhook:
   ```bash
   POST /channels/{channel.id}/webhooks
   ```
3. Configure the webhook URL:
   ```
   https://your-server.com/api/webhooks/discord
   ```

### 3. Configure Webhook

1. Set the webhook secret in your environment variables
2. Ensure the webhook can receive message events
3. Test the webhook connection

## Content Processing

### Content Detection

The service automatically detects content submissions based on:

1. **Keywords**: Searches for content-related keywords
   - Default: `submit`, `content`, `article`, `video`, `guide`
   - Customizable via environment variables

2. **URL Analysis**: Detects content type based on URLs
   - YouTube videos
   - Twitch streams
   - Blog articles
   - Documentation

3. **Confidence Scoring**: Each submission gets a confidence score (0.0-1.0)
   - Scores below 0.3 are rejected
   - URLs and attachments increase confidence
   - Trusted users get a confidence boost

### Content Types

Supported content types:
- **Article**: Blog posts, written content, documentation
- **Video**: YouTube videos, Twitch streams, recordings
- **Guide**: Tutorials, how-to guides, walkthroughs
- **Strategy**: Strategy guides, deck tech, meta analysis
- **News**: Announcements, updates, patch notes

### User Trust Scoring

Users are evaluated based on:
- Account age
- Username patterns
- Verification status
- Discriminator presence

Risk scores range from 0.0 (low risk) to 1.0 (high risk). Only trusted users can submit content.

## Security Features

### Signature Validation

- **HMAC-SHA256**: Secure signature validation
- **Timing-Safe Comparison**: Prevents timing attacks
- **Replay Attack Prevention**: Timestamp validation
- **Configurable Tolerance**: 5-minute default window

### Content Validation

- **User Trust Scoring**: Risk-based user validation
- **Keyword Detection**: Content classification
- **Confidence Thresholds**: Minimum confidence requirements
- **URL Validation**: Secure URL processing

### Rate Limiting

- **Event Caching**: Prevents duplicate processing
- **High-Frequency Detection**: Identifies spam channels
- **Configurable Limits**: Adjustable cache size and TTL

## Testing

### Unit Tests

Comprehensive unit tests cover:
- Security validation
- Content detection
- User validation
- Service logic
- Error handling

### Integration Tests

Integration tests verify:
- API endpoints
- Webhook processing
- Error responses
- Signature validation

### Running Tests

```bash
# All tests
pytest

# With coverage
pytest --cov=app --cov-report=html

# Specific test files
pytest tests/test_security.py
pytest tests/test_api.py
pytest tests/test_content_service.py
```

## Deployment

### Docker Deployment

```dockerfile
FROM python:3.11-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
```

### Production Considerations

1. **Environment Variables**: Set proper environment variables
2. **SSL/TLS**: Use HTTPS in production
3. **Logging**: Configure appropriate logging levels
4. **Monitoring**: Set up health check monitoring
5. **Scaling**: Use multiple workers for high traffic

### Environment-Specific Configurations

**Development (.env.development):**
```env
DISCORD_DEBUG=True
DISCORD_LOG_LEVEL=DEBUG
```

**Production (.env.production):**
```env
DISCORD_DEBUG=False
DISCORD_LOG_LEVEL=INFO
DISCORD_SERVER_PORT=80
```

## Migration from Java/Spring Boot

### Key Differences

1. **Framework**: FastAPI instead of Spring Boot
2. **Language**: Python instead of Java
3. **Validation**: Pydantic instead of Java Bean Validation
4. **Testing**: pytest instead of JUnit
5. **Configuration**: Environment variables instead of application.properties
6. **Documentation**: Auto-generated OpenAPI instead of Swagger annotations

### Benefits of Migration

- **Performance**: Better async performance
- **Developer Experience**: Faster development cycle
- **Testing**: Easier test writing and execution
- **Documentation**: Automatic API documentation
- **Maintenance**: Simpler codebase, easier to modify
- **Deployment**: Smaller deployment footprint

### Compatibility

The Python version maintains full compatibility with:
- Discord webhook format
- Signature validation
- Content processing logic
- User validation rules
- All existing Discord configurations

## Troubleshooting

### Common Issues

1. **Signature Validation Failures**
   - Check webhook secret configuration
   - Ensure timestamps are synchronized
   - Verify Discord webhook setup

2. **Content Not Being Processed**
   - Check content keywords
   - Verify user trust status
   - Review confidence scoring

3. **Deployment Issues**
   - Check environment variables
   - Verify port availability
   - Review logs for errors

### Debug Mode

Enable debug mode for detailed logging:
```env
DISCORD_DEBUG=True
DISCORD_LOG_LEVEL=DEBUG
```

### Logs

Check application logs for:
- Signature validation results
- Content processing decisions
- User validation outcomes
- Error details and stack traces

## Support

For issues and questions:
1. Check the troubleshooting section
2. Review the test files for usage examples
3. Check the automatic API documentation
4. Create an issue in the repository

## License

MIT License - see LICENSE file for details.

---

**Note**: This is the Python/FastAPI implementation. For the original Java/Spring Boot version, see the `../discord-webhook` directory.