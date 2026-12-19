"""Read-only GitHub discovery. Release metadata never authorizes execution."""
import re

import httpx
from fastapi import APIRouter
from typing import Literal

from .runtime import build_info

router = APIRouter()
REPO = 'misaeldasilva123ms96-commits/Central-IA-Studio'


def candidate(releases, current, experimental):
    choices = []
    for release in releases:
        tag = release.get('tag_name', '')
        match = re.fullmatch(r'v([0-9]{1,5}\.[0-9]{1,5}\.[0-9]{1,5})', tag)
        if not match or release.get('draft') or (release.get('prerelease') and not experimental):
            continue
        version = tuple(map(int, match[1].split('.')))
        if version <= tuple(map(int, current.split('.'))):
            continue
        name = f'CentralIAStudio-Setup-{match[1]}-x64.exe'
        for asset in release.get('assets', []):
            if asset.get('name') == name and asset.get('state') == 'uploaded':
                choices.append((version, dict(tag=tag, size=asset['size'],
                    notes=(release.get('body') or '')[:4000],
                    url=f'https://github.com/{REPO}/releases/tag/{tag}')))
    return max(choices, key=lambda item: item[0])[1] if choices else None


@router.post('/api/updates/check')
async def check(channel: Literal['stable', 'experimental'] = 'stable'):
    current = build_info()['version']
    try:
        async with httpx.AsyncClient(timeout=12, trust_env=True, follow_redirects=False) as client:
            response = await client.get(f'https://api.github.com/repos/{REPO}/releases?per_page=100')
            response.raise_for_status()
            releases = response.json()
    except (ValueError, httpx.HTTPError):
        raise ValueError('Consulta indisponível. Verifique a conexão e o acesso ao GitHub.') from None
    return {'current': current, 'update': candidate(releases, current, channel == 'experimental')}
