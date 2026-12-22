"""Reject Pillow ImageMath in frozen desktop payloads pending a patched dependency."""
from pathlib import Path
import sys
from PyInstaller.archive.readers import CArchiveReader


def check(path):
    archive = CArchiveReader(str(path))
    names = list(archive.toc)
    pyz = [n for n in names if n.lower().endswith('.pyz')]
    if not pyz:
        raise ValueError('Arquivo Python ausente')
    for entry in pyz:
        names.extend(archive.open_embedded_archive(entry).toc)
    internal = path.parent/'_internal'
    if internal.is_dir():
        names.extend(p.relative_to(internal).as_posix() for p in internal.rglob('*'))
    for name in names:
        normalized = name.lower().replace('\\','/').replace('/', '.')
        if 'pil.imagemath' in normalized or '_imagingmath' in normalized:
            raise ValueError('Módulo bloqueado por CVE-2026-137940 em '+name)
    print(path.name, len(names), 'entries checked')


if __name__ == '__main__':
    check(Path(sys.argv[1]))
