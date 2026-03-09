import discord
from discord.ext import commands
from discord import app_commands
import json
import os
import asyncio
from flask import Flask
from threading import Thread

# Load configuration from environment variables or config.json
def load_config():
    config = {
        "token": os.getenv("DISCORD_TOKEN", "YOUR_BOT_TOKEN_HERE"),
        "rate": float(os.getenv("ROBUX_RATE", 4.5)),
        "min_robux": int(os.getenv("MIN_ROBUX", 500)),
        "ltc_address": os.getenv("LTC_ADDRESS", "YOUR_LTC_ADDRESS_HERE"),
        "staff_role_id": os.getenv("STAFF_ROLE_ID", ""), # Default to empty string
        "vouch_channel_id": os.getenv("VOUCH_CHANNEL_ID", ""), # Default to empty string
        "stock_channel_id": os.getenv("STOCK_CHANNEL_ID", ""), # Default to empty string
        "stock": int(os.getenv("STOCK", 0))
    }
    # If any essential config is still placeholder, try loading from config.json
    if "YOUR_BOT_TOKEN_HERE" in config.values() or "YOUR_LTC_ADDRESS_HERE" in config.values():
        try:
            with open("config.json", "r") as f:
                json_config = json.load(f)
            for key, value in json_config.items():
                # Only override if env var is placeholder or not set
                if not config[key] or "YOUR_" in str(config[key]):
                    config[key] = value
        except FileNotFoundError:
            print("config.json not found. Relying solely on environment variables.")
    return config

config = load_config()

# Flask web server to keep the bot alive on Render
app = Flask(__name__)

@app.route("/")
def home():
    return "Bot is running!"

def run_flask_app():
    port = int(os.environ.get("PORT", 10000))
    app.run(host="0.0.0.0", port=port)

class TicketView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="💰 Buy Robux", style=discord.ButtonStyle.green, custom_id="buy_robux")
    async def buy_robux(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self.create_ticket(interaction, "robux")

    @discord.ui.button(label="🎭 Limiteds Trading", style=discord.ButtonStyle.blurple, custom_id="limiteds_trading")
    async def limiteds_trading(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self.create_ticket(interaction, "limiteds")

    async def create_ticket(self, interaction: discord.Interaction, ticket_type):
        guild = interaction.guild
        category = discord.utils.get(guild.categories, name="Tickets")
        if not category:
            category = await guild.create_category("Tickets")

        overwrites = {
            guild.default_role: discord.PermissionOverwrite(read_messages=False),
            interaction.user: discord.PermissionOverwrite(read_messages=True, send_messages=True),
        }

        staff_role_id = config.get("staff_role_id")
        if staff_role_id and staff_role_id.isdigit():
            staff_role = guild.get_role(int(staff_role_id))
            if staff_role:
                overwrites[staff_role] = discord.PermissionOverwrite(read_messages=True, send_messages=True)
            else:
                # If staff_role_id is set but role not found, inform and proceed without specific staff role overwrite
                await interaction.followup.send("⚠️ Staff role ID configured but role not found. Administrators will still have access.", ephemeral=True)
        else:
            # If no staff_role_id is configured, inform that administrators will have access
            await interaction.followup.send("ℹ️ No specific staff role configured. Administrators will have access to tickets.", ephemeral=True)

        channel = await guild.create_text_channel(
            name=f"{ticket_type}-{interaction.user.name}",
            category=category,
            overwrites=overwrites
        )

        await interaction.response.send_message(f"Ticket created: {channel.mention}", ephemeral=True)

        if ticket_type == "robux":
            min_robux = config.get("min_robux", 500)
            ltc_address = config.get("ltc_address", "YOUR_LTC_ADDRESS_HERE")
            rate = config.get("rate", 4.5)

            embed = discord.Embed(title="💰 Buy Robux", description=f"Welcome {interaction.user.mention}! Please enter the amount of Robux you want to buy (Minimum: {min_robux}).", color=discord.Color.green())
            await channel.send(embed=embed)

            def check(m):
                return m.author == interaction.user and m.channel == channel and m.content.isdigit()

            try:
                msg = await bot.wait_for("message", check=check, timeout=300)
                amount = int(msg.content)
                if amount < min_robux:
                    await channel.send(f"❌ Minimum amount is {min_robux}. Please open a new ticket or wait for staff.")
                else:
                    price = (amount / 1000) * rate
                    calc_embed = discord.Embed(title="Price Calculation", color=discord.Color.gold())
                    calc_embed.add_field(name="Amount", value=f"{amount:,} Robux", inline=True)
                    calc_embed.add_field(name="Rate", value=f"${rate} per 1k", inline=True)
                    calc_embed.add_field(name="Total Price", value=f"${price:.2f} (LTC)", inline=False)
                    calc_embed.add_field(name="LTC Address", value=f"`{ltc_address}`", inline=False)
                    
                    view = discord.ui.View()
                    view.add_item(discord.ui.Button(label="I've Paid", style=discord.ButtonStyle.success, custom_id="paid_button"))
                    
                    await channel.send(embed=calc_embed, view=view)
            except asyncio.TimeoutError:
                await channel.send("Timed out. Please type the amount when you are ready.")

        elif ticket_type == "limiteds":
            embed = discord.Embed(title="🎭 Limiteds Trading", description=f"Welcome {interaction.user.mention}! Please provide your Roblox profile link and the items you are offering/looking for.", color=discord.Color.blurple())
            await channel.send(embed=embed)

class MarketBot(commands.Bot):
    def __init__(self):
        intents = discord.Intents.default()
        intents.message_content = True
        intents.members = True
        super().__init__(command_prefix="!", intents=intents)

    async def setup_hook(self):
        self.add_view(TicketView())
        await self.tree.sync()

bot = MarketBot()

@bot.event
async def on_ready():
    print(f"Logged in as {bot.user} (ID: {bot.user.id})")
    print("------")

@bot.command()
@commands.has_permissions(administrator=True)
async def setup(ctx):
    embed = discord.Embed(title="Sheron's Market", description="Click a button below to open a ticket!", color=discord.Color.blue())
    await ctx.send(embed=embed, view=TicketView())

# Helper function to check staff permissions
def is_staff(interaction: discord.Interaction) -> bool:
    staff_role_id = config.get("staff_role_id")
    if interaction.user.guild_permissions.administrator:
        return True
    if staff_role_id and staff_role_id.isdigit():
        return any(role.id == int(staff_role_id) for role in interaction.user.roles)
    return False

@bot.tree.command(name="setrate", description="Set the Robux rate (e.g., 4.5)")
@app_commands.describe(rate="The new rate per 1k Robux")
async def setrate(interaction: discord.Interaction, rate: float):
    if not is_staff(interaction):
        return await interaction.response.send_message("❌ You don't have permission to use this command.", ephemeral=True)
    
    config["rate"] = rate
    # Update config.json if it exists, otherwise rely on env vars
    if os.path.exists("config.json"):
        with open("config.json", "w") as f:
            json.dump(config, f, indent=4)
    else:
        os.environ["ROBUX_RATE"] = str(rate)
    
    await interaction.response.send_message(f"✅ Rate updated to **${rate}** per 1k Robux.")

@bot.tree.command(name="setstock", description="Update the current Robux stock")
@app_commands.describe(amount="The new stock amount")
async def setstock(interaction: discord.Interaction, amount: int):
    if not is_staff(interaction):
        return await interaction.response.send_message("❌ You don't have permission to use this command.", ephemeral=True)
    
    config["stock"] = amount
    # Update config.json if it exists, otherwise rely on env vars
    if os.path.exists("config.json"):
        with open("config.json", "w") as f:
            json.dump(config, f, indent=4)
    else:
        os.environ["STOCK"] = str(amount)
    
    stock_channel_id = config.get("stock_channel_id")
    stock_channel = None
    if stock_channel_id and stock_channel_id.isdigit():
        stock_channel = bot.get_channel(int(stock_channel_id))

    if stock_channel:
        embed = discord.Embed(title="📦 Current Stock", description=f"**{amount:,} Robux** available!", color=discord.Color.blue())
        await stock_channel.send(embed=embed)
    else:
        await interaction.response.send_message("⚠️ Stock channel not configured or found. Stock updated but not posted.", ephemeral=True)
    
    await interaction.response.send_message(f"✅ Stock updated to **{amount:,} Robux**.")

@bot.tree.command(name="vouch", description="Leave a vouch for a seller")
@app_commands.describe(seller="The person you bought from", amount="Amount of Robux/Items", comment="Your feedback")
async def vouch(interaction: discord.Interaction, seller: discord.Member, amount: str, comment: str):
    vouch_channel_id = config.get("vouch_channel_id")
    vouch_channel = None
    if vouch_channel_id and vouch_channel_id.isdigit():
        vouch_channel = bot.get_channel(int(vouch_channel_id))

    if not vouch_channel:
        return await interaction.response.send_message("❌ Vouch channel not configured.", ephemeral=True)
    
    embed = discord.Embed(title="✅ New Vouch!", color=discord.Color.green())
    embed.add_field(name="Seller", value=seller.mention, inline=True)
    embed.add_field(name="Buyer", value=interaction.user.mention, inline=True)
    embed.add_field(name="Amount", value=amount, inline=False)
    embed.add_field(name="Comment", value=comment, inline=False)
    embed.set_footer(text="Verified Transaction")
    
    await vouch_channel.send(embed=embed)
    await interaction.response.send_message(f"✅ Thank you for your vouch! It has been posted in {vouch_channel.mention}.")

@bot.tree.command(name="close", description="Close the current ticket")
async def close(interaction: discord.Interaction):
    if "robux-" in interaction.channel.name or "limiteds-" in interaction.channel.name:
        await interaction.response.send_message("Closing ticket in 5 seconds...")
        
        # Mention user and prompt for vouch
        user_name_parts = interaction.channel.name.split("-")
        user = None
        if len(user_name_parts) > 1:
            # Attempt to find user by name (case-insensitive) or by ID if available
            target_name = user_name_parts[1]
            for member in interaction.guild.members:
                if member.name.lower() == target_name.lower() or (member.discriminator == "0" and member.name.lower() == target_name.lower()): # For new Discord usernames
                    user = member
                    break
                elif str(member.id) == target_name: # If the name part was actually an ID
                    user = member
                    break

        if user:
            vouch_channel_id = config.get("vouch_channel_id")
            vouch_channel = None
            if vouch_channel_id and vouch_channel_id.isdigit():
                vouch_channel = bot.get_channel(int(vouch_channel_id))

            if vouch_channel:
                await interaction.channel.send(f"✅ Transaction complete! {user.mention}, please leave a vouch in {vouch_channel.mention} using `/vouch`!")
            else:
                await interaction.channel.send(f"✅ Transaction complete! {user.mention}, please leave a vouch in #vouches using `/vouch`!")
        else:
            await interaction.channel.send("✅ Transaction complete! Could not find the user to mention for vouch. Please leave a vouch in #vouches using `/vouch`!")
        
        await asyncio.sleep(5)
        await interaction.channel.delete()
    else:
        await interaction.response.send_message("❌ This command can only be used in ticket channels.", ephemeral=True)

if __name__ == "__main__":
    # Start Flask app in a separate thread
    flask_thread = Thread(target=run_flask_app)
    flask_thread.start()
    
    # Run Discord bot
    bot_token = config.get("token")
    if bot_token == "YOUR_BOT_TOKEN_HERE" or not bot_token:
        print("Error: Discord bot token not found. Please set DISCORD_TOKEN environment variable or update config.json.")
    else:
        bot.run(bot_token)
