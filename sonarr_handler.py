from aiohttp import web

class SonarrHandler:
    def __init__(self, bot):
        self.bot = bot

    async def send_sonarr_alert(self, request):
        data = await request.json()

        if data.get('eventType') == 'Test':
            return web.Response(text='Test webhook received')
        elif data.get('eventType') == 'ManualInteractionRequired':
            await self.bot.send_sonarr_alert(data)
            return web.Response(text="Sonarr webhook received")
        else:
            return web.Response(text="Ignored")