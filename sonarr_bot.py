import discord
from sonarr_alert import ManualImportRequestView, DynamicRequestButton
from aiohttp import ClientSession, web
from sonarr_handler import SonarrHandler
import logging
logger = logging.getLogger(__name__)

class SonarrBot(discord.Client):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.sonarr_text_channel = None
        self.session = None
        self.app = None
        self.runner = None
        self.site = None


    async def setup_hook(self):
        logger.info('Starting discord bot')
        self.add_dynamic_items(DynamicRequestButton)
        self.session = ClientSession()
        logger.info('Starting client session')

        await self._start_server()

    async def on_ready(self):
        logger.info(f'We have logged in as {self.user}')
        self.sonarr_text_channel = discord.utils.find(lambda t: t.name == 'sonarr-alerts', self.guilds[0].text_channels)

    async def send_sonarr_alert(self, sonarr_payload):
        series = sonarr_payload.get('series') or {}
        episodes = sonarr_payload.get('episodes') or [{}]
        release = sonarr_payload.get('release') or {}
        alert = ManualImportRequestView(
            title=series.get('title', 'Unknown'),
            season=episodes[0].get('seasonNumber', 0),
            episode=episodes[0].get('episodeNumber', 0),
            download_title=release.get('releaseTitle', 'Unknown'),
            download_id=sonarr_payload.get('downloadId'),
            instance_name=sonarr_payload.get('instanceName'))
        if self.sonarr_text_channel:
            await self.sonarr_text_channel.send(view=alert)
        else:
            logger.error("Sonarr text channel not found.")

    async def _start_server(self):
        self.app = web.Application()
        handler = SonarrHandler(self)
        self.app.router.add_post('/sonarr/import', handler.send_sonarr_alert)
        self.runner = web.AppRunner(self.app)
        await self.runner.setup()
        self.site = web.TCPSite(self.runner, '0.0.0.0', 8080)
        await self.site.start()
        logger.info('Starting http server on port 8080')

    async def close(self):
        if self.runner:
            await self.runner.cleanup()
            logger.info('Stopping server')
        if self.session:
            await self.session.close()
            logger.info('Stopping session')
        await super().close()
        logger.info('Stopping discord bot')