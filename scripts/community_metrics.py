"""Monthly public GitHub snapshot. Requires authenticated gh CLI, read access only."""
import datetime
import json
from pathlib import Path
import subprocess
import sys

REPO = 'misaeldasilva123ms96-commits/Central-IA-Studio'
ROOT = 'repos/' + REPO


def get(path, pages=False):
    cmd = ['gh', 'api', path]
    if pages:
        cmd += ['--paginate', '--slurp']
    data = json.loads(subprocess.check_output(cmd, timeout=120))
    return [row for page in data for row in page] if pages else data


def main():
    now = datetime.datetime.now(datetime.timezone.utc)
    meta = get(ROOT)
    issues = [r for r in get(ROOT+'/issues?state=all&per_page=100', True) if 'pull_request' not in r]
    people = get(ROOT+'/contributors?per_page=100', True)
    out = dict(utc=now.isoformat(timespec='seconds'), repo=REPO, default_branch=meta['default_branch'],
               stars=meta['stargazers_count'], forks=meta['forks_count'], watchers=meta['subscribers_count'],
               contributors_other_than_owner=sum(x['type']=='User' and x['login']!=meta['owner']['login'] for x in people),
               external_candidates=sum(x['type']=='User' and x['login'].lower() not in {meta['owner']['login'].lower(),'codex'} for x in people),
               issues_open=sum(x['state']=='open' for x in issues),
               issues_completed=sum(x.get('state_reason')=='completed' for x in issues),
               issues_closed_other=sum(x['state']=='closed' and x.get('state_reason')!='completed' for x in issues),
               discussions=len(get(ROOT+'/discussions?per_page=100', True)) if meta['has_discussions'] else None,
               hardware_reports=sum(any(t['name']=='hardware' for t in x['labels']) for x in issues),
               independent_references=None, releases={})
    for release in get(ROOT+'/releases?per_page=100', True):
        if release['draft']:
            continue
        items = get(ROOT+'/releases/'+str(release['id'])+'/assets?per_page=100', True)
        out['releases'][release['tag_name']] = dict(
            prerelease=release['prerelease'], downloads=sum(x['download_count'] for x in items),
            setup=sum(x['download_count'] for x in items if x['name'].startswith('CentralIAStudio-Setup-') and x['name'].endswith('.exe')))
    dest = Path(sys.argv[1]) if len(sys.argv)>1 else Path('docs/community')/(now.strftime('%Y-%m')+'.json')
    with dest.open('x', encoding='utf8') as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
        f.write('\n')


if __name__ == '__main__':
    main()
