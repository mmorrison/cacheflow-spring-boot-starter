# Discord Webhook Integration

## Overview
This Spring Boot application provides Discord webhook integration for the RiftBound content curation system. It receives webhook events from Discord and processes them for content submission and newsletter generation.

## Features
- Receives Discord webhook events (MESSAGE_CREATE, MESSAGE_UPDATE, MESSAGE_DELETE)
- Validates webhook signatures for security
- Processes content submissions from Discord channels
- Supports content curation for the "RiftBound Week in Review" newsletter
- Health check endpoint for monitoring

## Configuration

### Application Properties
```properties
# Discord Webhook Configuration
server.port=8080
discord.webhook.secret=${DISCORD_WEBHOOK_SECRET:your-webhook-secret-here}
discord.webhook.endpoint=/api/webhooks/discord
```

### Environment Variables
- `DISCORD_WEBHOOK_SECRET`: The secret key for validating Discord webhook signatures

## Endpoints

### Webhook Receiver
- **URL**: `POST /api/webhooks/discord`
- **Headers**: 
  - `X-Signature-Ed25519`: Discord webhook signature
  - `X-Signature-Timestamp`: Timestamp of the webhook event
- **Body**: Discord webhook event JSON

### Health Check
- **URL**: `GET /api/webhooks/health`
- **Response**: Service status

## Discord Setup

1. **Create Discord Bot**:
   - Go to Discord Developer Portal (https://discord.com/developers/applications)
   - Create a new application
   - Create a bot user
   - Copy the bot token

2. **Set Up Webhook**:
   - Get your server ID
   - Use the Discord API to create a webhook:
     ```
     POST /channels/{channel.id}/webhooks
     ```
   - Configure the webhook URL to point to your server:
     ```
     https://your-server.com/api/webhooks/discord
     ```

3. **Configure Webhook**:
   - Set the webhook secret in your environment variables
   - Ensure the webhook can receive message events
   - Test the webhook connection

## Content Submission

The webhook automatically detects content submissions based on message content:

### Supported Content Types
- Articles and blog posts
- Video content
- Strategy guides
- Deck tech guides
- News and announcements

### Content Detection Keywords
Messages containing the following keywords are flagged for curation:
- `submit`
- `content`
- `article`
- `video`
- `guide`

## Security Features

### Signature Validation
- Validates Discord webhook signatures using HMAC-SHA256
- Implements timing-safe comparison to prevent timing attacks
- Validates timestamps to prevent replay attacks

### Rate Limiting
- TODO: Implement rate limiting for webhook endpoints
- TODO: Add IP whitelisting for Discord servers

## Monitoring

### Logging
- All webhook events are logged at INFO level
- Errors are logged with full stack traces
- Security validations are logged with appropriate levels

### Health Checks
- `/api/webhooks/health` endpoint provides service status
- Actuator endpoints available at `/actuator`

## Testing

### Running Tests
```bash
mvn test
```

### Manual Testing
Use curl to test the webhook endpoint:
```bash
curl -X POST http://localhost:8080/api/webhooks/discord \
  -H "Content-Type: application/json" \
  -H "X-Signature-Ed25519: discord_test_signature" \
  -H "X-Signature-Timestamp: 1234567890" \
  -d '{
    "id": 12345,
    "type": "MESSAGE_CREATE",
    "channel_id": "123456789",
    "content": "Test content submission",
    "timestamp": "2026-04-04T18:00:00.000Z"
  }'
```

## Integration with Content Curation System

The webhook integration is designed to work with the RiftBound content curation system:

1. **Content Ingestion**: Webhook events are processed and validated
2. **Content Classification**: Messages are analyzed to determine content type
3. **Content Storage**: Valid content is stored for curation
4. **Newsletter Generation**: Curated content is used for the "RiftBound Week in Review"

## Deployment

### Docker Deployment
```dockerfile
FROM openjdk:17-jdk-slim
COPY target/discord-webhook-integration-1.0.0.jar app.jar
EXPOSE 8080
ENTRYPOINT ["java", "-jar", "/app.jar"]
```

### Environment Configuration for Production
- Set strong webhook secret
- Configure proper logging levels
- Enable monitoring and alerting
- Set up proper rate limiting

## Troubleshooting

### Common Issues

1. **Signature Validation Failures**
   - Check webhook secret configuration
   - Ensure timestamps are properly synchronized
   - Verify Discord webhook is configured correctly

2. **Missing Events**
   - Check Discord webhook permissions
   - Verify webhook is subscribed to correct events
   - Review server logs for errors

3. **Content Not Being Processed**
   - Check content detection keywords
   - Verify message format and structure
   - Review content processing logs

## Future Enhancements

- [ ] Implement Ed25519 signature validation (Discord's preferred method)
- [ ] Add database persistence for webhook events
- [ ] Implement rate limiting and DDoS protection
- [ ] Add webhook management UI
- [ ] Support for multiple Discord servers
- [ ] Advanced content analysis and categorization
- [ ] Integration with external content APIs