import discord
import re
from import_handler import accept_request, reject_request

class ManualImportActionRow(discord.ui.ActionRow):
    def __init__(self, download_id, instance_name):
        super().__init__()
        self.download_id = download_id
        self.instance_name = instance_name

        self.add_item(DynamicRequestButton('Accept', download_id, 'accept', instance_name))
        self.add_item(DynamicRequestButton('Reject', download_id, 'reject', instance_name))

class ManualImportRequestView(discord.ui.LayoutView):
    def __init__(self, title=None, season=None, episode=None, download_title=None, download_id=None, instance_name=None, response: str = None):
        super().__init__(timeout=None)
        self.response = response
        self.title = title
        self.season = season
        self.episode = episode
        self.download_title = download_title
        self.download_id = download_id
        self.instance_name = instance_name

        action_row = ManualImportActionRow(download_id, instance_name)

        container = discord.ui.Container(accent_color=discord.Color.blurple() if response else discord.Color.red())
        container.add_item(discord.ui.TextDisplay('## Sonarr Alert - Manual Import Request'))
        container.add_item(discord.ui.Separator())
        container.add_item(discord.ui.TextDisplay(f'**Show Title:** {title}'))
        container.add_item(discord.ui.TextDisplay(f'Season {season} Episode {episode}'))
        container.add_item(discord.ui.TextDisplay(f'**Download Title:** {download_title}'))
        if response:
            container.add_item(discord.ui.TextDisplay(f'**Response:** {response}'))
        else:
            container.add_item(action_row)
        self.add_item(container)

class DynamicRequestButton(
    discord.ui.DynamicItem[discord.ui.Button],
    template=r'request_btn:(?P<download_id>[^:]+):(?P<action>accept|reject):(?P<instance_name>.+)'):
    def __init__(self, label, download_id, action, instance_name):
        super().__init__(discord.ui.Button(
            label=label,
            style=discord.ButtonStyle.primary if action == 'accept' else discord.ButtonStyle.danger,
            custom_id=f'request_btn:{download_id}:{action}:{instance_name}'
        ))
        self.label = label
        self.action = action
        self.download_id = download_id
        self.instance_name = instance_name

    async def change_view(self, interaction, response):
        components = interaction.message.components[0].children
        title = components[2].content.replace('**Show Title:** ', '')
        season = re.search(r'\d+',components[3].content).group()
        episode = re.search(r'\d+$',components[3].content).group()
        download_title = components[4].content.replace('**Download Title:** ', '')

        await interaction.edit_original_response(view=ManualImportRequestView(
            title=title,
            season=season,
            episode=episode,
            download_title=download_title,
            download_id=self.download_id,
            instance_name=self.instance_name,
            response=response
        ))

    @classmethod 
    async def from_custom_id(
        cls,
        interaction: discord.Interaction,
        item:
        discord.ui.Button,
        match: re.Match[str],
        /
    ):
        download_id = match['download_id']
        action = match['action']
        instance_name = match['instance_name']
        return cls(action.capitalize(), download_id, action, instance_name)

    async def callback(self, interaction: discord.Interaction):
        await interaction.response.defer()
        session = interaction.client.session
        if(self.action == 'accept'):
            request_succeeded = await accept_request(self.download_id, self.instance_name, session)
        elif(self.action == 'reject'):
            request_succeeded = await reject_request(self.download_id, self.instance_name, session)
        
        if request_succeeded:
            await self.change_view(interaction, response='Accepted import' if self.action=='accept' else 'Rejected import')
        else:
            await interaction.followup.send(f'{self.action.capitalize()} failed, check bot logs.', ephemeral=True)