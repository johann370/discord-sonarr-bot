import asyncio
import os
import discord
import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path
from dotenv import load_dotenv

from sonarr_bot import SonarrBot

LOG_DIR = Path(__file__).parent / 'logs'

def setup_logging():
    LOG_DIR.mkdir(exist_ok=True)

    file_formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(name)s - %(message)s - line %(lineno)s - function %(funcName)s')
    file_handler = RotatingFileHandler(LOG_DIR / 'sonarr_bot.log', maxBytes=5_000_000, backupCount=3)
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(file_formatter)

    stream_formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(name)s - %(message)s - line %(lineno)s')
    stream_console_handler = logging.StreamHandler()
    stream_console_handler.setLevel(logging.INFO)
    stream_console_handler.setFormatter(stream_formatter) 

    logging.basicConfig(
        level=logging.DEBUG,
        handlers=[stream_console_handler, file_handler],
        force=True
    )

    # Keep library debug chatter (gateway/HTTP traffic) out of the log file
    logging.getLogger('discord').setLevel(logging.INFO)
    logging.getLogger('aiohttp').setLevel(logging.INFO)

load_dotenv()
discord_bot_token = os.getenv("DISCORD_BOT_TOKEN")
intents = discord.Intents.default()
intents.message_content = True
sonarr_bot = SonarrBot(intents=intents)

async def main():
    setup_logging()
    logger = logging.getLogger(__name__)
    logger.info('Application started')

    async with sonarr_bot:
        await sonarr_bot.start(discord_bot_token)

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass