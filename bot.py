import discord
from discord import app_commands
from discord.ext import commands
import os
from dotenv import load_dotenv
from supabase import create_client, Client
from openai import OpenAI
import asyncio
from datetime import datetime
from typing import Optional, List, Dict

load_dotenv()

DISCORD_TOKEN = os.getenv('DISCORD_BOT_TOKEN')
GUILD_ID = int(os.getenv('GUILD_ID', 0))
SUPABASE_URL = os.getenv('SUPABASE_URL')
SUPABASE_KEY = os.getenv('SUPABASE_KEY')
OPENAI_API_KEY = os.getenv('OPENAI_API_KEY')
TICKET_LOGS_CHANNEL_ID = int(os.getenv('TICKET_LOGS_CHANNEL_ID', 0))
SUPPORT_ROLE_ID = int(os.getenv('SUPPORT_ROLE_ID', 0))

CATEGORY_IDS = {
    'Billing': int(os.getenv('BILLING_CATEGORY_ID', 0)),
    'Technical': int(os.getenv('TECHNICAL_CATEGORY_ID', 0)),
    'General': int(os.getenv('GENERAL_CATEGORY_ID', 0)),
    'Other': int(os.getenv('OTHER_CATEGORY_ID', 0))
}

UPI_ID = os.getenv('UPI_ID', 'example@upi')
PAYMENT_NAME = os.getenv('PAYMENT_NAME', 'Business Name')

intents = discord.Intents.default()
intents.message_content = True
intents.members = True
intents.guilds = True

bot = commands.Bot(command_prefix='!', intents=intents, help_command=None)

supabase = create_client(SUPABASE_URL, SUPABASE_KEY) if SUPABASE_URL and SUPABASE_KEY else None
openai_client = OpenAI(api_key=OPENAI_API_KEY) if OPENAI_API_KEY else None


class TicketCategoryView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)
    
    @discord.ui.button(label="💰 Billing", style=discord.ButtonStyle.green, custom_id="billing_ticket")
    async def billing_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        await create_ticket(interaction, "Billing")
    
    @discord.ui.button(label="🔧 Technical", style=discord.ButtonStyle.blurple, custom_id="technical_ticket")
    async def technical_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        await create_ticket(interaction, "Technical")
    
    @discord.ui.button(label="📋 General", style=discord.ButtonStyle.gray, custom_id="general_ticket")
    async def general_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        await create_ticket(interaction, "General")
    
    @discord.ui.button(label="❓ Other", style=discord.ButtonStyle.red, custom_id="other_ticket")
    async def other_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        await create_ticket(interaction, "Other")


async def get_or_create_user(discord_id: str, username: str) -> Optional[int]:
    if not supabase:
        return None
    
    try:
        result = supabase.table('users').select('*').eq('discord_id', discord_id).execute()
        
        if result.data:
            return result.data[0]['id']
        else:
            new_user = supabase.table('users').insert({
                'discord_id': discord_id,
                'username': username,
                'total_tickets': 0
            }).execute()
            return new_user.data[0]['id']
    except Exception as e:
        print(f"Error getting/creating user: {e}")
        return None


async def get_user_history(user_id: int) -> List[Dict]:
    if not supabase:
        return []
    
    try:
        tickets = supabase.table('tickets').select('id, category, opened_at, closed_at').eq('user_id', user_id).eq('status', 'closed').order('closed_at', desc=True).limit(3).execute()
        
        history = []
        for ticket in tickets.data:
            messages = supabase.table('messages').select('message, role').eq('ticket_id', ticket['id']).order('timestamp').limit(10).execute()
            history.append({
                'ticket_id': ticket['id'],
                'category': ticket['category'],
                'messages': messages.data
            })
        
        return history
    except Exception as e:
        print(f"Error getting user history: {e}")
        return []


async def generate_ai_response(user_message: str, history: List[Dict], current_context: List[Dict]) -> str:
    if not openai_client:
        return "AI service is currently unavailable. A support staff member will assist you shortly."
    
    try:
        system_prompt = "You are a helpful customer support AI assistant. Use the conversation history to provide contextual and personalized responses."
        
        messages = [{"role": "system", "content": system_prompt}]
        
        if history:
            history_summary = "Previous interactions with this user:\n"
            for h in history:
                history_summary += f"\nTicket Category: {h['category']}\n"
                for msg in h['messages'][:5]:
                    history_summary += f"{msg['role']}: {msg['message'][:100]}\n"
            messages.append({"role": "system", "content": history_summary})
        
        for msg in current_context[-5:]:
            messages.append({"role": msg['role'], "content": msg['message']})
        
        messages.append({"role": "user", "content": user_message})
        
        response = openai_client.chat.completions.create(
            model="gpt-4o-mini",
            messages=messages,
            max_tokens=500,
            temperature=0.7
        )
        
        return response.choices[0].message.content
    except Exception as e:
        print(f"AI error: {e}")
        return "I'm having trouble processing your request. A support staff member will help you soon."


async def get_ticket_by_channel(channel_id: int) -> Optional[Dict]:
    if not supabase:
        return None
    
    try:
        result = supabase.table('tickets').select('*').eq('channel_id', str(channel_id)).eq('status', 'open').execute()
        if result.data:
            return result.data[0]
        return None
    except Exception as e:
        print(f"Error getting ticket: {e}")
        return None


async def save_message(ticket_id: int, user_id: Optional[int], message: str, role: str):
    if not supabase:
        return
    
    try:
        supabase.table('messages').insert({
            'ticket_id': ticket_id,
            'user_id': user_id,
            'message': message,
            'role': role
        }).execute()
    except Exception as e:
        print(f"Error saving message: {e}")


async def create_ticket(interaction: discord.Interaction, category: str):
    await interaction.response.defer(ephemeral=True)
    
    if supabase:
        existing = supabase.table('tickets').select('id').eq('user_id', (await get_or_create_user(str(interaction.user.id), interaction.user.name))).eq('status', 'open').execute()
        if existing.data:
            await interaction.followup.send("You already have an active ticket!", ephemeral=True)
            return
    
    category_id = CATEGORY_IDS.get(category)
    if not category_id:
        await interaction.followup.send("Category channel not configured!", ephemeral=True)
        return
    
    category_channel = interaction.guild.get_channel(category_id)
    if not category_channel:
        await interaction.followup.send("Category channel not found!", ephemeral=True)
        return
    
    channel_name = f"ticket-{interaction.user.name}".lower().replace(" ", "-")
    
    overwrites = {
        interaction.guild.default_role: discord.PermissionOverwrite(read_messages=False),
        interaction.user: discord.PermissionOverwrite(read_messages=True, send_messages=True),
        interaction.guild.me: discord.PermissionOverwrite(read_messages=True, send_messages=True)
    }
    
    support_role = interaction.guild.get_role(SUPPORT_ROLE_ID)
    if support_role:
        overwrites[support_role] = discord.PermissionOverwrite(read_messages=True, send_messages=True)
    
    ticket_channel = await category_channel.create_text_channel(
        name=channel_name,
        overwrites=overwrites
    )
    
    user_id = await get_or_create_user(str(interaction.user.id), interaction.user.name)
    
    if supabase and user_id:
        ticket_result = supabase.table('tickets').insert({
            'user_id': user_id,
            'category': category,
            'priority': 'Medium',
            'channel_id': str(ticket_channel.id),
            'status': 'open'
        }).execute()
        
        ticket_id = ticket_result.data[0]['id']
        
        user_history = await get_user_history(user_id)
        
        embed = discord.Embed(
            title=f"🎫 Support Ticket - {category}",
            description="Thank you for contacting support! Our team will assist you shortly.",
            color=discord.Color.blue(),
            timestamp=datetime.utcnow()
        )
        embed.add_field(name="👤 User", value=interaction.user.mention, inline=True)
        embed.add_field(name="📂 Category", value=category, inline=True)
        embed.add_field(name="⚡ Priority", value="Medium", inline=True)
        embed.add_field(name="🎟️ Ticket ID", value=f"#{ticket_id}", inline=True)
        embed.set_thumbnail(url=interaction.user.display_avatar.url)
        
        if user_history:
            last_ticket = user_history[0]
            history_text = f"Last ticket was about **{last_ticket['category']}**. "
            if last_ticket['messages']:
                history_text += f"Previous issue: {last_ticket['messages'][0]['message'][:100]}..."
            embed.add_field(name="📚 History", value=history_text, inline=False)
        
        await ticket_channel.send(
            content=f"{interaction.user.mention} {support_role.mention if support_role else ''}",
            embed=embed
        )
        
        if user_history:
            ai_greeting = f"Welcome back! I see you previously had a question about {user_history[0]['category']}. How can I help you today?"
        else:
            ai_greeting = "Welcome! I'm here to help. Please describe your issue and I'll do my best to assist you."
        
        await ticket_channel.send(f"🤖 **AI Assistant**: {ai_greeting}")
        
        await interaction.followup.send(f"✅ Ticket created! {ticket_channel.mention}", ephemeral=True)
    else:
        await interaction.followup.send("Error creating ticket in database!", ephemeral=True)


@bot.event
async def on_ready():
    print(f'{bot.user} is now online!')
    bot.add_view(TicketCategoryView())
    try:
        synced = await bot.tree.sync(guild=discord.Object(id=GUILD_ID))
        print(f"Synced {len(synced)} command(s)")
    except Exception as e:
        print(f"Error syncing commands: {e}")


@bot.event
async def on_message(message):
    if message.author.bot:
        return
    
    await bot.process_commands(message)
    
    if isinstance(message.channel, discord.TextChannel) and message.channel.name.startswith('ticket-'):
        ticket = await get_ticket_by_channel(message.channel.id)
        
        if ticket and supabase:
            ticket_id = ticket['id']
            user_id = await get_or_create_user(str(message.author.id), message.author.name)
            
            support_role = message.guild.get_role(SUPPORT_ROLE_ID)
            is_staff = support_role in message.author.roles or message.author.guild_permissions.administrator
            
            message_role = 'staff' if is_staff else 'user'
            await save_message(ticket_id, user_id, message.content, message_role)
            
            if not is_staff:
                current_messages = supabase.table('messages').select('message, role').eq('ticket_id', ticket_id).order('timestamp').execute()
                
                user_history = await get_user_history(user_id)
                
                ai_response = await generate_ai_response(message.content, user_history, current_messages.data)
                
                await message.channel.send(f"🤖 **AI Assistant**: {ai_response}")
                
                await save_message(ticket_id, None, ai_response, 'ai')


@bot.tree.command(name="ticket", description="Open a support ticket", guild=discord.Object(id=GUILD_ID))
async def ticket(interaction: discord.Interaction):
    embed = discord.Embed(
        title="🎫 Create Support Ticket",
        description="Select a category for your support ticket:",
        color=discord.Color.gold()
    )
    embed.set_image(url="https://via.placeholder.com/800x200/4a90e2/ffffff?text=Support+Center")
    
    view = TicketCategoryView()
    await interaction.response.send_message(embed=embed, view=view, ephemeral=True)


@bot.tree.command(name="close", description="Close the current ticket", guild=discord.Object(id=GUILD_ID))
async def close_ticket(interaction: discord.Interaction):
    if not isinstance(interaction.channel, discord.TextChannel) or not interaction.channel.name.startswith('ticket-'):
        await interaction.response.send_message("This command can only be used in ticket channels!", ephemeral=True)
        return
    
    support_role = interaction.guild.get_role(SUPPORT_ROLE_ID)
    if support_role not in interaction.user.roles and not interaction.user.guild_permissions.administrator:
        await interaction.response.send_message("Only support staff can close tickets!", ephemeral=True)
        return
    
    await interaction.response.defer(ephemeral=True)
    
    ticket = await get_ticket_by_channel(interaction.channel.id)
    
    if not ticket:
        await interaction.followup.send("Ticket not found in database!", ephemeral=True)
        return
    
    ticket_id = ticket['id']
    
    if supabase:
        try:
            supabase.table('tickets').update({
                'status': 'closed',
                'closed_at': datetime.utcnow().isoformat()
            }).eq('id', ticket_id).execute()
            
            messages = supabase.table('messages').select('*').eq('ticket_id', ticket_id).order('timestamp').execute()
            
            transcript = f"**Ticket #{ticket_id} Transcript**\n\n"
            for msg in messages.data:
                transcript += f"[{msg['timestamp']}] {msg['role'].upper()}: {msg['message']}\n"
            
            logs_channel = interaction.guild.get_channel(TICKET_LOGS_CHANNEL_ID)
            if logs_channel:
                embed = discord.Embed(
                    title=f"🗂️ Ticket #{ticket_id} Closed",
                    description=f"Closed by {interaction.user.mention}",
                    color=discord.Color.red(),
                    timestamp=datetime.utcnow()
                )
                
                with open(f"ticket_{ticket_id}_transcript.txt", "w", encoding="utf-8") as f:
                    f.write(transcript)
                
                await logs_channel.send(embed=embed, file=discord.File(f"ticket_{ticket_id}_transcript.txt"))
                os.remove(f"ticket_{ticket_id}_transcript.txt")
            
            await interaction.followup.send("🔒 Closing ticket in 5 seconds...", ephemeral=True)
            await asyncio.sleep(5)
            await interaction.channel.delete()
        except Exception as e:
            await interaction.followup.send(f"Error closing ticket: {e}", ephemeral=True)


@bot.tree.command(name="summarize", description="Get AI summary of the ticket", guild=discord.Object(id=GUILD_ID))
async def summarize(interaction: discord.Interaction):
    if not isinstance(interaction.channel, discord.TextChannel) or not interaction.channel.name.startswith('ticket-'):
        await interaction.response.send_message("This command can only be used in ticket channels!", ephemeral=True)
        return
    
    support_role = interaction.guild.get_role(SUPPORT_ROLE_ID)
    if support_role not in interaction.user.roles and not interaction.user.guild_permissions.administrator:
        await interaction.response.send_message("Only support staff can use this command!", ephemeral=True)
        return
    
    await interaction.response.defer(ephemeral=True)
    
    ticket = await get_ticket_by_channel(interaction.channel.id)
    
    if not ticket or not supabase or not openai_client:
        await interaction.followup.send("Unable to generate summary!", ephemeral=True)
        return
    
    ticket_id = ticket['id']
    messages = supabase.table('messages').select('message, role').eq('ticket_id', ticket_id).order('timestamp').execute()
    
    conversation = "\n".join([f"{msg['role']}: {msg['message']}" for msg in messages.data])
    
    try:
        response = openai_client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": "Summarize this support ticket conversation concisely, highlighting the main issue, solutions attempted, and current status."},
                {"role": "user", "content": conversation}
            ],
            max_tokens=300
        )
        
        summary = response.choices[0].message.content
        
        embed = discord.Embed(
            title="📊 Ticket Summary",
            description=summary,
            color=discord.Color.purple()
        )
        
        await interaction.followup.send(embed=embed, ephemeral=True)
    except Exception as e:
        await interaction.followup.send(f"Error generating summary: {e}", ephemeral=True)


@bot.command(name="pay")
async def payment(ctx):
    embed = discord.Embed(
        title="💳 Payment Information",
        description="Use the UPI details below to make a payment:",
        color=discord.Color.green()
    )
    embed.add_field(name="UPI ID", value=f"`{UPI_ID}`", inline=False)
    embed.add_field(name="Name", value=PAYMENT_NAME, inline=False)
    embed.add_field(name="Instructions", value="1. Open your UPI app\n2. Enter the UPI ID\n3. Enter amount\n4. Complete payment", inline=False)
    embed.set_footer(text="After payment, please send screenshot to support")
    
    await ctx.send(embed=embed)


@bot.command(name="help")
async def help_command(ctx):
    embed = discord.Embed(
        title="🆘 Bot Help Menu",
        description="Here are all available commands:",
        color=discord.Color.blue()
    )
    embed.add_field(name="/ticket", value="Open a support ticket with category selection", inline=False)
    embed.add_field(name="/close", value="Close the current ticket (Support only)", inline=False)
    embed.add_field(name="/summarize", value="Get AI summary of ticket (Support only)", inline=False)
    embed.add_field(name="!pay", value="View payment/UPI information", inline=False)
    embed.add_field(name="!help", value="Show this help menu", inline=False)
    embed.set_footer(text="AI-Powered Support Bot with Long-Term Memory")
    
    await ctx.send(embed=embed)


if __name__ == "__main__":
    if not DISCORD_TOKEN:
        print("Error: DISCORD_BOT_TOKEN not found in environment!")
    else:
        bot.run(DISCORD_TOKEN)
