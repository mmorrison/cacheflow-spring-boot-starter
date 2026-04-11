# Discord Integration Setup Guide

This guide explains how to set up Discord integration for the RiftBound Content Platform.

## Prerequisites

- Discord Developer Account
- Discord Server where you want to add the bot
- Administrator permissions on the Discord server

## Step 1: Create Discord Application

1. Go to [Discord Developer Portal](https://discord.com/developers/applications)
2. Click "New Application"
3. Give your application a name (e.g., "RiftBound Bot")
4. Click "Create"

## Step 2: Configure Bot

1. In the left sidebar, click "Bot"
2. Click "Add Bot"
3. Confirm by clicking "Yes, do it!"
4. Under the bot's username, click "Reset Token" to get your bot token
5. **Important:** Copy and save this token securely - you won't be able to see it again

## Step 3: Enable Privileged Gateway Intents

1. Still in the Bot section, scroll down to "Privileged Gateway Intents"
2. Enable:
   - **Message Content Intent** (required for slash commands)
   - **Server Members Intent** (if you need user information)

## Step 4: Get Application Public Key

1. In the left sidebar, click "General Information"
2. Under "Application ID", copy your Application ID
3. Under "Public Key", copy your Public Key

## Step 5: Create Webhook

### Option A: Use Discord Webhooks (Recommended for notifications)

1. Go to your Discord server
2. Click the server name > "Server Settings"
3. Go to "Webhooks"
4. Click "Create Webhook"
5. Give it a name (e.g., "RiftBound Notifications")
6. Choose a channel to post to
7. Click "Copy Webhook URL"
8. Save the webhook URL

### Option B: Use Bot for Commands (Recommended for interactions)

1. Go back to Discord Developer Portal
2. In the left sidebar, click "OAuth2" > "URL Generator"
3. Select these scopes:
   - `bot`
   - `applications.commands`
4. Under "Bot Permissions", select:
   - `Send Messages`
   - `Read Message History`
   - `Embed Links`
   - `Add Reactions`
   - `Use Application Commands`
5. Copy the generated URL
6. Paste it in your browser and invite the bot to your server

## Step 6: Register Slash Commands

You need to register your slash commands with Discord. This can be done through the API or using a tool like Postman.

### Using curl (replace values):

```bash
curl -X POST \
  -H "Authorization: Bot YOUR_BOT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "content_status",
    "description": "Get current content submission statistics",
    "type": 1
  }' \
  https://discord.com/api/v10/applications/YOUR_APPLICATION_ID/commands

curl -X POST \
  -H "Authorization: Bot YOUR_BOT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "latest_submissions", 
    "description": "Get latest pending content submissions",
    "type": 1
  }' \
  https://discord.com/api/v10/applications/YOUR_APPLICATION_ID/commands
```

## Step 7: Configure Environment Variables

Add the following to your `.env` file:

```env
# Discord configuration
DISCORD_WEBHOOK_URL=https://discord.com/api/webhooks/YOUR_WEBHOOK_ID/YOUR_WEBHOOK_TOKEN
DISCORD_PUBLIC_KEY=YOUR_DISCORD_APPLICATION_PUBLIC_KEY
DISCORD_APPLICATION_ID=YOUR_DISCORD_APPLICATION_ID
```

## Step 8: Test the Integration

1. Start your FastAPI application
2. Go to your Discord server
3. Use the slash commands:
   - `/content_status` - Should show current statistics
   - `/latest_submissions` - Should show pending submissions

## Troubleshooting

### Common Issues

1. **"Invalid Discord signature" error**
   - Make sure your `DISCORD_PUBLIC_KEY` is correct
   - Check that you're using the correct signature format

2. **"Unknown command" error**
   - Make sure you've registered the commands correctly
   - Check that your bot has the `applications.commands` scope

3. **Webhook notifications not working**
   - Verify your `DISCORD_WEBHOOK_URL` is correct
   - Check that the webhook hasn't been deleted
   - Ensure the bot has permissions to post in the channel

### Testing Signature Verification

To test signature verification locally, you can temporarily set `DISCORD_PUBLIC_KEY` to an empty string in your `.env` file. This will skip signature verification in development mode.

## Security Notes

- **Never commit your Discord tokens or keys to version control**
- Use environment variables or a secure secret management system
- Rotate your bot token if you suspect it has been compromised
- Keep your Discord application's public key secure - it's used to verify that requests come from Discord

## Production Deployment

For production, you should:

1. Use proper error handling and logging
2. Implement rate limiting
3. Set up monitoring for Discord webhook failures
4. Consider using a queue system for Discord notifications
5. Test all scenarios including edge cases

## Support

If you encounter issues, check:
1. Discord API status at [Discord Status](https://status.discord.com/)
2. Discord Developer Documentation
3. Your application logs for detailed error information