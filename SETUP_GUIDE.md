# 🚀 Sheron's Market Bot Setup Guide

This guide will walk you through setting up your Discord bot for Sheron's Market, including Discord Developer Portal configuration and deployment on Render.com.

## 1. Discord Developer Portal Setup

1.  Go to the [Discord Developer Portal](https://discord.com/developers/applications).
2.  Click on **New Application** and give your bot a name (e.g., "Sheron's Market").
3.  Navigate to the **Bot** tab on the left sidebar:
    *   Click **Reset Token** and copy the generated token. **Keep this token secure and do not share it.** You will need it for the `DISCORD_TOKEN` environment variable.
    *   Scroll down to **Privileged Gateway Intents** and enable the following:
        *   `Presence Intent`
        *   `Server Members Intent`
        *   `Message Content Intent`
4.  Go to **OAuth2** -> **URL Generator** on the left sidebar:
    *   Under **Scopes**, select `bot` and `applications.commands`.
    *   Under **Bot Permissions**, select `Administrator`. (Alternatively, you can select specific permissions: `Manage Channels`, `Send Messages`, `Embed Links`, `Manage Messages`, `Read Message History`, `Mention Everyone`, `Read Message History`, `Add Reactions`).
    *   Copy the generated URL and paste it into your browser to invite the bot to your Discord server.

## 2. Get Your Discord IDs

To configure your bot, you'll need specific IDs from your Discord server. Enable **Developer Mode** in Discord (User Settings -> Advanced -> Developer Mode) to easily copy IDs.

1.  **Staff/Owner Role ID (Optional):** Right-click on your staff or owner role in your server's settings and select `Copy ID`. This will be your `STAFF_ROLE_ID`. **Note:** If this is not configured, anyone with Administrator permissions will be considered staff, and ticket channels will be accessible by administrators. If a `STAFF_ROLE_ID` is provided, only users with that role or Administrator permissions can use staff commands and access tickets.
2.  **Vouches Channel ID:** Right-click on your dedicated #vouches channel and select `Copy ID`. This will be your `VOUCH_CHANNEL_ID`.
3.  **Stock Channel ID:** Right-click on your dedicated #stock channel and select `Copy ID`. This will be your `STOCK_CHANNEL_ID`.

## 3. Project Files

Ensure you have the following files in your project directory:

*   `bot.py`: The main bot logic.
*   `requirements.txt`: Lists Python dependencies (`discord.py`, `Flask`).
*   `Procfile`: Specifies how Render should run your application (`web: python bot.py`).

## 4. Hosting on Render.com

This bot is designed to be hosted on [Render.com](https://render.com) as a **Web Service** to ensure it stays online 24/7.

1.  **Create a Render Account:** If you don't have one, create a free account on Render.com.
2.  **Upload to GitHub:** Create a private GitHub repository and upload all your project files (`bot.py`, `requirements.txt`, `Procfile`, `SETUP_GUIDE.md`, and `config.json` if you choose to use it for default values).
3.  **Create a New Web Service:** On your Render dashboard, click **New** -> **Web Service**.
4.  **Connect GitHub Repository:** Connect your GitHub account and select the repository you created for the bot.
5.  **Configure Build and Start Commands:**
    *   **Build Command:** `pip install -r requirements.txt`
    *   **Start Command:** `python bot.py` (Render will use the `Procfile` to determine the actual command, but this is a good default).
6.  **Environment Variables:** This is crucial for security and proper bot function. Add the following environment variables under the **Environment** section:
    *   `DISCORD_TOKEN`: Your bot token copied from the Discord Developer Portal.
    *   `LTC_ADDRESS`: Your Litecoin wallet address.
    *   `STAFF_ROLE_ID`: (Optional) The ID of your staff role. Leave empty if you want all administrators to be considered staff.
    *   `VOUCH_CHANNEL_ID`: The ID of your vouches channel.
    *   `STOCK_CHANNEL_ID`: The ID of your stock channel.
    *   `ROBUX_RATE`: (Optional) The rate per 1,000 Robux (e.g., `4.5`). Default is 4.5.
    *   `MIN_ROBUX`: (Optional) The minimum Robux amount for purchases (e.g., `500`). Default is 500.
    *   `PORT`: Set this to `10000` (Render's default for web services).
7.  **Deploy:** Click **Create Web Service**. Render will now build and deploy your bot.

## 5. Bot Commands

Here are the commands your bot supports:

*   `!setup`: (Admin only) Run this command in the channel where you want the "Open Ticket" message with buttons to appear.
*   `/setrate [rate]`: (Staff/Admin only) Changes the Robux rate (e.g., `/setrate 4.2`).
*   `/setstock [amount]`: (Staff/Admin only) Updates the current stock display (e.g., `/setstock 10000`).
*   `/vouch @seller [amount] [comment]`: (User) For customers to leave a vouch after a transaction (e.g., `/vouch @Sheron 5000 Robux - Fast and reliable service!`).
*   `/close`: (Staff/Admin only) Use this inside a ticket channel to close it and prompt the user for a vouch.

## 6. Important Notes

*   **Persistent Buttons:** The bot uses persistent views, so the "Buy Robux" and "Limiteds Trading" buttons will remain active even if the bot restarts.
*   **Error Handling:** The bot includes basic error handling for missing configuration IDs and invalid inputs.
*   **24/7 Uptime:** The integrated Flask web server ensures the bot remains active on Render's free tier.

If you encounter any issues, double-check your environment variables and Discord IDs. For further assistance, refer to the Render documentation or the `discord.py` documentation.
