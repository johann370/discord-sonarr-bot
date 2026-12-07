import os
import json
import logging
logger = logging.getLogger(__name__)

INSTANCES = {
    'Sonarr':       ('SONARR_URL', 'SONARR_API_KEY'),
    'Sonarr-Anime': ('SONARR_ANIME_URL', 'SONARR_ANIME_API_KEY'),
}

async def read_response(resp):
    """Read a Sonarr response body, debug-log it and return it as text."""
    body = await resp.text()
    logger.debug('Sonarr API %s %s -> %s: %s', resp.method, resp.url, resp.status, body)
    return body

async def accept_request(download_id, instance_name, session):
    url, headers = setup_session_info(instance_name)
    get_params = {'downloadId': download_id}

    async with session.get(f'{url}/manualimport', headers=headers, params=get_params) as resp:
        body = await read_response(resp)
        if resp.status >= 400:
            logger.error('Sonarr API %s: %s', resp.status, body)
            return False
        import_data = json.loads(body)

    files = []
    for item in import_data:
        series = item.get('series') or {}
        episodes = item.get('episodes') or []
        if not series.get('id') or not episodes:
            logger.warning(f"Skipping {item.get('path')}: no matched series/episodes "
                           f"(rejections: {item.get('rejections')})")
            continue
        files.append({
            'path': item['path'],
            'folderName': item.get('folderName'),
            'seriesId': series['id'],
            'episodeIds': [ep['id'] for ep in episodes],
            'quality': item.get('quality'),
            'languages': item.get('languages'),
            'releaseGroup': item.get('releaseGroup'),
            'indexerFlags': item.get('indexerFlags', 0),
            'releaseType': item.get('releaseType', 'unknown'),
            'downloadId': item.get('downloadId') or download_id,
        })

    if not files:
        logger.warning(f'Nothing importable for download {download_id}')
        return False

    command = {'name': 'ManualImport', 'importMode': 'auto', 'files': files}
    async with session.post(f'{url}/command', headers=headers, json=command) as resp:
        body = await read_response(resp)
        if resp.status >= 400:
            logger.error('Sonarr API %s: %s', resp.status, body)
            return False
        logger.info(f'Queued manual import of {len(files)} file(s)')
        return True


async def reject_request(download_id, instance_name, session):
    url, headers = setup_session_info(instance_name)

    get_params = {'pageSize': 1000, 'includeUnknownSeriesItems': 'true'}
    async with session.get(f'{url}/queue', headers=headers, params=get_params) as resp:
        body = await read_response(resp)
        if resp.status >= 400:
            logger.error('Sonarr API %s: %s', resp.status, body)
            return False
        queue_data = json.loads(body)

    ids_to_delete = []
    for item in queue_data.get('records'):
        if item.get('downloadId') == download_id:
            ids_to_delete.append(item.get('id'))

    if not ids_to_delete:
        logger.warning(f'Found no queue items to delete for download {download_id}')
        return False

    del_params = {'blocklist': 'true'}
    async with session.delete(f'{url}/queue/bulk', headers=headers, params=del_params, json={'ids': ids_to_delete}) as resp:
        body = await read_response(resp)
        if resp.status >= 400:
            logger.error('Sonarr API %s: %s', resp.status, body)
            return False
        logger.info(f'Removed and blocklisted {len(ids_to_delete)} queue item(s)')
        return True

def setup_session_info(instance_name):
    url_var, key_var = INSTANCES[instance_name]
    base_url = os.environ[url_var].rstrip('/').removesuffix('/api/v3')
    url = f'{base_url}/api/v3'
    sonarr_api_key = os.environ[key_var]
    headers = {'X-Api-Key': sonarr_api_key}

    return (url, headers)