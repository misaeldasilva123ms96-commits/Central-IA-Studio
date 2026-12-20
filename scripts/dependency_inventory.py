"""Inventory of the build environment. Native payloads are recorded by the packaging jobs."""
from importlib import metadata
import json
from pathlib import Path

root = Path(__file__).resolve().parents[1]
npm = json.loads((root/'frontend/package-lock.json').read_bytes())['packages']
packages = []
for name, item in npm.items():
    if name:
        packages.append(dict(source='npm', name=name.split('node_modules/')[-1],
            version=item['version'], license=item.get('license') or 'REVIEW',
            build=bool(item.get('dev')), integrity=item.get('integrity')))
for dist in metadata.distributions():
    info = dist.metadata
    license_id = info.get('License-Expression') or info.get('License') or ''
    if not license_id or len(license_id)>120 or '\n' in license_id:
        license_id = ' OR '.join(c.split(' :: ')[-1] for c in info.get_all('Classifier', [])
                                 if c.startswith('License :: OSI Approved :: ')) or 'REVIEW'
    packages.append(dict(source='PyPI', name=info['Name'], version=dist.version, license=license_id))
packages.sort(key=lambda p:(p['source'],p['name'].lower(),p['version']))
(root/'docs/dependencies.json').write_text(json.dumps(packages,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print(len(packages),[p['name'] for p in packages if p['license']=='REVIEW'])
