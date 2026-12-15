import asyncio
import itertools
import os

import discord
from aiohttp import web
from discord import app_commands

TOKEN = os.getenv("DISCORD_TOKEN")  # set in your environment, never hardcode it

RICKROLL_URL = "https://www.youtube.com/watch?v=dQw4w9WgXcQ"

# These are .mp4 links, so they're sent as plain links (Discord plays them inline).
RICKROLL_GIF = "https://static.klipy.com/ii/d6b0ce929193df3c242ac34b5654d2ce/f3/d4/WxIjhIBc4jrPXkp.mp4"
RAINBOW_CAT_GIF = "https://static.klipy.com/ii/c3a19a0b747a76e98651f2b9a3cca5ff/56/05/oagY9coi5DeCEZ1.mp4"

CATEGORY_NAMES = [
    "👑 The Royal Court",
    "⚔️ The War Council",
    "🏰 Eldravion's Dominion",
    "📜 The Decree Archives",
    "🔥 The Imperial Front",
    "🗝️ The Forbidden Vaults",
]

CHANNEL_NAMES = [
    "throne-room",
    "hall-of-obedience",
    "royal-decrees",
    "the-grand-courtyard",
    "dungeon-of-opinions",
    "ministry-of-unnecessary-justice",
    "banquet-of-eldravion",
    "tower-of-eternal-reign",
    "scroll-of-loyalty",
    "the-crown-vault",
    "war-room-of-eldravion",
    "court-of-the-realm",
]

NOTICE = (
    "🚨 **OFFICIAL ELDRAVION NOTICE** 🚨\n\n"
    "You have committed a serious offence.\n\n"
    "1. Developed an opinion.\n"
    "2. Expressed it.\n"
    "3. Expressed it against Eldravion.\n\n"
    "Your case has been forwarded to the **Ministry of Absolutely Unnecessary Justice**."
)

NOTICE_CHANNEL = "Fall of the SMPs"

FINALE = "👑 **SHOULDN'T HAVE MESSED WITH ELDRAVION.** 👑"


class EldravionBot(discord.Client):
    def __init__(self):
        super().__init__(intents=discord.Intents.default())
        self.tree = app_commands.CommandTree(self)

    async def setup_hook(self):
        await self.tree.sync()
        await start_keepalive()


async def start_keepalive():
    """Tiny web server so Render sees an open port and UptimeRobot has something to ping."""
    async def ok(_request):
        return web.Response(text="alive")

    app = web.Application()
    app.add_routes([web.get("/", ok)])
    runner = web.AppRunner(app)
    await runner.setup()
    await web.TCPSite(runner, "0.0.0.0", int(os.getenv("PORT", "8080"))).start()


bot = EldravionBot()


def pick_names(names, count):
    """Cycle through names, adding a number once the list runs out."""
    out = []
    for i, name in zip(range(count), itertools.cycle(names)):
        out.append(name if i < len(names) else f"{name}-{i // len(names) + 1}")
    return out


async def safe_edit(channel, name):
    try:
        await channel.edit(name=name)
        await asyncio.sleep(1)  # stay under rate limits
        return True
    except discord.HTTPException:
        return False


@bot.tree.command(name="help", description="Need help? The crown has answers.")
@app_commands.guild_only()
@app_commands.default_permissions(administrator=True)  # admins only
async def help_command(interaction: discord.Interaction):
    await interaction.response.send_message("The reign begins...", ephemeral=True)
    guild = interaction.guild
    me = guild.me

    # 1. The old era: rebranded
    cat_names = pick_names(CATEGORY_NAMES, len(guild.categories))
    for category, name in zip(guild.categories, cat_names):
        if category.permissions_for(me).manage_channels:
            await safe_edit(category, name)

    renamable = [c for c in guild.channels if not isinstance(c, discord.CategoryChannel)]
    for channel, name in zip(renamable, pick_names(CHANNEL_NAMES, len(renamable))):
        perms = channel.permissions_for(me)
        if perms.view_channel and perms.manage_channels:
            await safe_edit(channel, name)

    # 2. Rickroll every channel we can post in
    rick_text = f"**Here's your help!** [Click for help]({RICKROLL_URL})\n{RICKROLL_GIF}"

    for channel in guild.text_channels:
        perms = channel.permissions_for(me)
        if perms.view_channel and perms.send_messages and perms.embed_links:
            try:
                await channel.send(rick_text)
                await asyncio.sleep(1)
            except discord.HTTPException:
                continue

    # 3. The royal prosecution: new channel at the very top
    notice = discord.Embed(description=NOTICE, color=discord.Color.gold())

    try:
        stage = await guild.create_text_channel(NOTICE_CHANNEL, position=0)
    except discord.HTTPException:
        await interaction.followup.send(
            "Couldn't create the channel. Does the bot have Manage Channels?",
            ephemeral=True,
        )
        return
    await stage.edit(position=0)  # make sure it sits above everything else

    await stage.send(
        content="@everyone",
        embed=notice,
        allowed_mentions=discord.AllowedMentions(everyone=True),
    )
    await stage.send(RAINBOW_CAT_GIF)
    await asyncio.sleep(2)

    # 4. Grand finale
    await stage.send(FINALE)
    await interaction.followup.send("The realm has been rebranded.", ephemeral=True)


@bot.event
async def on_ready():
    print(f"Logged in as {bot.user}")


bot.run(TOKEN)
