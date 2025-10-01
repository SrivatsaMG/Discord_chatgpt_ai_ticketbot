# Discord Ticket Bot Setup Guide

## Overview
Enhanced Discord Ticket Bot with AI long-term memory, ticket categories, and Supabase database integration.

## Features
- 🎫 Interactive ticket category selection (Billing, Technical, General, Other)
- 🤖 AI-powered responses with conversation history
- 💾 Long-term memory using Supabase database
- 📊 AI-generated ticket summaries for staff
- 💳 Payment system with UPI details
- 🔐 Role-based access control
- 📝 Automatic transcript logging

## Prerequisites
1. Discord Bot Token
2. Supabase Account (for database)
3. OpenAI API Key
4. Discord Server with proper setup

## Step 1: Discord Bot Setup

### Create Discord Application
1. Go to [Discord Developer Portal](https://discord.com/developers/applications)
2. Click "New Application" and name it
3. Go to "Bot" section and click "Add Bot"
4. Copy the **Bot Token** (you'll need this)
5. Enable these Privileged Gateway Intents:
   - Server Members Intent
   - Message Content Intent

### Set Bot Permissions
Required permissions:
- Manage Channels
- Read Messages/View Channels
- Send Messages
- Embed Links
- Attach Files
- Read Message History
- Use Slash Commands

### Invite Bot to Server
1. Go to OAuth2 → URL Generator
2. Select scopes: `bot`, `applications.commands`
3. Select permissions (listed above)
4. Copy the generated URL and open it to invite the bot

## Step 2: Discord Server Setup

### Create Category Channels
Create these parent category channels in your Discord server:
1. **billing-tickets** (for billing support)
2. **tech-tickets** (for technical support)
3. **general-tickets** (for general inquiries)
4. **other-tickets** (for miscellaneous tickets)

### Create Logs Channel
Create a text channel named `#ticket-logs` for ticket transcripts

### Create Support Role
Create a role named `@Support` for support staff

### Get IDs (Enable Developer Mode)
1. User Settings → Advanced → Enable Developer Mode
2. Right-click each category/channel/role and copy their IDs:
   - Server ID (right-click server name)
   - Each category ID
   - Ticket logs channel ID
   - Support role ID

## Step 3: Supabase Database Setup

### Create Supabase Project
1. Go to [Supabase](https://supabase.com)
2. Create new project
3. Copy your **Project URL** and **Anon Key**

### Run Database Setup
1. Go to Supabase Dashboard → SQL Editor
2. Copy contents of `database_setup.sql`
3. Paste and run the SQL script
4. Verify tables are created: `users`, `tickets`, `messages`

## Step 4: Configure Environment Variables

You'll need to set these secrets in Replit:

### Required Secrets
```
DISCORD_BOT_TOKEN=your_bot_token_here
GUILD_ID=your_server_id_here
SUPABASE_URL=your_supabase_url_here
SUPABASE_KEY=your_supabase_anon_key_here
OPENAI_API_KEY=your_openai_api_key_here
TICKET_LOGS_CHANNEL_ID=your_logs_channel_id_here
BILLING_CATEGORY_ID=your_billing_category_id_here
TECHNICAL_CATEGORY_ID=your_technical_category_id_here
GENERAL_CATEGORY_ID=your_general_category_id_here
OTHER_CATEGORY_ID=your_other_category_id_here
SUPPORT_ROLE_ID=your_support_role_id_here
UPI_ID=your_upi_id_here
PAYMENT_NAME=Your_Business_Name
```

## Step 5: Start the Bot

1. The bot will automatically start via the configured workflow
2. Check console for "Bot is now online!" message
3. Check for "Synced X command(s)" confirmation

## Usage Commands

### Slash Commands
- `/ticket` - Opens ticket category selection menu
- `/close` - Closes the current ticket (Support only)
- `/summarize` - Gets AI summary of ticket (Support only)

### Text Commands
- `!pay` - Shows payment/UPI information
- `!help` - Shows help menu with all commands

## How It Works

### 1. Opening a Ticket
- User runs `/ticket` command
- Bot shows interactive embed with category buttons
- User selects category (Billing, Technical, General, Other)
- Bot creates ticket channel in the appropriate category
- Bot retrieves user's past ticket history from database
- AI greets user with personalized message based on history

### 2. AI Conversation
- User messages in ticket channel
- Bot retrieves conversation history from database
- AI generates context-aware response using past interactions
- All messages saved to database for long-term memory
- Staff messages are also recorded for complete transcripts

### 3. Closing Tickets
- Support staff runs `/close` in ticket channel
- Bot updates database status to "closed"
- Bot generates and saves transcript to database
- Bot sends transcript to #ticket-logs channel
- Channel is deleted after 5 seconds

### 4. AI Summaries
- Support staff runs `/summarize` in ticket channel
- Bot retrieves all messages from database
- AI generates concise summary of the conversation
- Summary shows main issue, solutions, and current status

## Troubleshooting

### Bot won't start
- Check if DISCORD_BOT_TOKEN is set correctly
- Verify all required secrets are configured

### Commands not working
- Ensure GUILD_ID is correct
- Check if bot has proper permissions
- Verify slash commands are synced

### Tickets not creating
- Verify category channel IDs are correct
- Check bot has "Manage Channels" permission
- Ensure category channels exist

### Database errors
- Verify Supabase credentials are correct
- Check if database_setup.sql was run successfully
- Ensure tables exist in Supabase dashboard

### AI not responding
- Check OPENAI_API_KEY is valid
- Verify you have API credits/quota
- Check console logs for specific errors

## Security Notes

- Never commit `.env` file to version control
- Keep bot token and API keys secret
- Use Replit Secrets for environment variables
- Regularly rotate API keys
- Monitor bot usage and API costs

## Support

For issues or questions:
1. Check console logs for error messages
2. Verify all environment variables are set
3. Ensure Discord server setup is complete
4. Check Supabase dashboard for database status
