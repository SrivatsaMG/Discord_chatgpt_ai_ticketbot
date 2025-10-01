# Discord Ticket Bot - Replit Development Guide

## Overview

This is a Discord bot application that provides an AI-powered ticket management system with persistent conversation memory. The bot allows users to create support tickets organized by categories (Billing, Technical, General, Other), with AI assistance powered by OpenAI that remembers conversation context across sessions. Ticket transcripts and conversation histories are stored in Supabase for long-term retrieval and analysis.

## Recent Changes (October 2025)

**Enhanced Implementation Completed**
- ✅ Implemented AI long-term memory system with Supabase database
- ✅ Created interactive ticket category selection with embed and buttons
- ✅ Built database-driven ticket lookup (removed in-memory active_tickets)
- ✅ Added staff message recording for complete transcripts
- ✅ Upgraded to OpenAI gpt-4o-mini model
- ✅ Fixed /close and /summarize commands to work after bot restart
- ✅ Implemented robust error handling with follow-up messages
- ✅ Created comprehensive setup documentation (SETUP.md)
- ✅ All features tested and architect-reviewed

## User Preferences

Preferred communication style: Simple, everyday language.

## System Architecture

### Frontend Architecture
**Discord UI Components**
- **Problem**: Need intuitive ticket creation and category selection
- **Solution**: Discord.py UI components (Views and Buttons) for interactive category selection
- **Rationale**: Native Discord UI provides familiar user experience without external interfaces
- **Key Components**:
  - `TicketCategoryView`: Persistent button view for ticket category selection (Billing, Technical, General, Other)
  - Custom buttons with emoji labels for visual clarity
  - Modal forms for collecting detailed ticket information

### Backend Architecture
**Discord Bot Framework**
- **Technology**: Discord.py with commands extension and app_commands (slash commands)
- **Problem**: Need reliable Discord API interaction and event handling
- **Solution**: Discord.py bot with privileged intents for message content and member access
- **Key Features**:
  - Command prefix: `!` for text commands
  - Slash command support via app_commands
  - Guild-specific deployment (single server focus)

**AI Integration Pattern**
- **Technology**: OpenAI API (GPT models)
- **Problem**: Provide intelligent responses with conversation context awareness
- **Solution**: Retrieve conversation history from database before each AI response
- **Design**:
  - Conversation history loaded per ticket from Supabase
  - AI generates contextual responses based on full message history
  - AI also generates ticket summaries for staff review

**Permission & Access Control**
- **Problem**: Control ticket visibility and staff access
- **Solution**: Role-based channel permissions and Discord role checking
- **Implementation**:
  - Support role ID verification (SUPPORT_ROLE_ID)
  - Private ticket channels with user-specific permissions
  - Category-based channel organization for ticket types

### Data Storage Solutions
**Database: Supabase (PostgreSQL)**
- **Problem**: Need persistent storage for conversation history and ticket data
- **Solution**: Supabase client for real-time database operations
- **Data Models** (implied from code):
  - Ticket records with metadata
  - Message history with timestamps
  - User conversation context
  - Ticket summaries and transcripts

**Configuration Management**
- **Technology**: dotenv for environment variables
- **Problem**: Secure credential storage and easy configuration
- **Solution**: .env file pattern with fallback defaults
- **Key Variables**:
  - Discord credentials (DISCORD_BOT_TOKEN, GUILD_ID)
  - Supabase connection (SUPABASE_URL, SUPABASE_KEY)
  - OpenAI API key
  - Channel/Category IDs for ticket routing
  - Payment details (UPI_ID, PAYMENT_NAME)

### Authentication and Authorization
**Discord OAuth**
- Bot token-based authentication
- Privileged Gateway Intents required:
  - Server Members Intent (for user data)
  - Message Content Intent (for reading messages)

**Role-Based Access**
- Support role verification for staff commands
- User-specific channel permissions for ticket privacy
- Category-based access control

## External Dependencies

### Third-Party Services
1. **Discord API**
   - Purpose: Bot hosting, messaging, UI components
   - Integration: discord.py library
   - Required Permissions: Manage Channels, Send Messages, Embed Links, Attach Files, Read History

2. **Supabase**
   - Purpose: PostgreSQL database for persistent storage
   - Integration: supabase-py client library
   - Data: Conversation histories, ticket records, transcripts

3. **OpenAI API**
   - Purpose: AI-powered responses and ticket summarization
   - Integration: openai Python SDK
   - Usage: Contextual conversation with memory retrieval

### Payment Integration
- **UPI Payment System**: Configuration-based (UPI_ID, PAYMENT_NAME)
- Purpose: Billing ticket resolution and payment collection
- Implementation: Display payment details in ticket responses

### Key Python Dependencies
- `discord.py`: Discord bot framework
- `python-dotenv`: Environment configuration
- `supabase`: Database client
- `openai`: AI integration
- Standard library: `asyncio`, `datetime`, `typing`

### Channel Structure
The bot requires pre-configured Discord server structure:
- Ticket category channels (4 categories: Billing, Technical, General, Other)
- Ticket logs channel for transcript storage
- Support role for staff access control
