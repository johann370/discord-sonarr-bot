# Discord Sonarr Bot

Bot that sends an alert to accept/reject manual import requests from Sonarr

## Details

The bot listens for manual import required webhooks from Sonarr. When it receives the webhook, it sends a message to the server the bot is installed in. The user accepts/rejects the request, then the bot sends the appropriate API call back to Sonarr.

## Install

### Discord

1. Create new application under developer portal
2. Install settings
   - Send Messages
   - View Channels
3. Turn on message content intent: Bot -> Privileged Gateway Intents -> Message Content Intent
4. Install bot to server
   - Create sonarr-alerts text channel

> [!WARNING]
> Only install bot on one server

### Deploy

Docker compose:

```yaml
services:
  discord-sonarr-bot:
    image: ghcr.io/johann370/discord-sonarr-bot:latest
    container_name: discord-sonarr-bot
    user: "${PUID}:${PGID}"
    environment:
      - DISCORD_BOT_TOKEN=${DISCORD_BOT_TOKEN}
      - SONARR_API_KEY=${SONARR_API_KEY}
      - SONARR_URL=${SONARR_URL}
      - SONARR_ANIME_API_KEY=${SONARR_ANIME_API_KEY} # Optional if using second sonarr instance for anime
      - SONARR_ANIME_URL=${SONARR_ANIME_URL} # Optional if using second sonarr instance for anime
    env_file: /path/to/.env # Optional if not using above variables
    ports:
      - "${WEBHOOK_PORT:-8080}:8080"
    volumes:
      - /path/to/logs:/app/logs
    restart: unless-stopped
```

### Configuration

Fill in environment variables in compose file, or create .env file and set the path under env_file.

> [!WARNING]
> Only use one of these options. environment block will overwrite env_file if both present.

> [!NOTE]
> Make sure specified user has access to the logs path

| Environment Variables | Explanation                                              |
| --------------------- | -------------------------------------------------------- |
| PUID                  | User id to run as                                        |
| PGID                  | Group id to run as                                       |
| DISCORD_BOT_TOKEN     | Discord Developer Portal -> Applications -> Bot -> Token |
| SONARR_API_KEY        | Sonarr -> Settings -> General -> API Key                 |
| SONARR_URL            | Base URL of Sonarr instance                              |
| SONARR_ANIME_API_KEY  | Sonarr -> Settings -> General -> API Key                 |
| SONARR_ANIME_URL      | Base URL of Sonarr Anime instance                        |
| WEBHOOK_PORT          | Port to map to bot's server port                         |

> [!NOTE]
> `PUID`, `PGID` and `WEBHOOK_PORT` are read by Compose itself, so put them in the `.env` next to your compose file, not in `env_file`.

### Sonarr

Sonarr -> Settings -> Connect -> **+** -> **Webhook**

- Notification Triggers: **On Manual Interaction Required**
- Method: **POST**
- Webhook URL: `http://<docker-host-ip>:<WEBHOOK_PORT>/sonarr/import`
  - If Sonarr is on the same Docker network: `http://discord-sonarr-bot:8080/sonarr/import`

> [!IMPORTANT]
> Set Sonarr -> Settings -> General -> **Instance Name** to exactly `Sonarr`
> (and `Sonarr-Anime` for the anime instance). The bot uses this to pick which Sonarr to call.
