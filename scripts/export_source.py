"""Собрать исходники для хакатона из текущих файлов, включая незакоммиченные."""

import argparse
import os
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

ROOT_FILES = (
    '.dockerignore',
    '.env.production.example',
    '.github/workflows/ci.yml',
    '.gitignore',
    '.ruff.toml',
    'Dockerfile.frontend',
    'README.md',
    'compose.yml',
    'index.html',
    'package.json',
    'package-lock.json',
    'tsconfig.json',
    'tsconfig.app.json',
    'tsconfig.node.json',
    'vite.config.ts',
    'backend/.dockerignore',
    'backend/.env.example',
    'backend/.gitignore',
    'backend/Dockerfile',
    'backend/README.md',
    'backend/alembic.ini',
    'backend/docker-entrypoint.sh',
    'backend/pyproject.toml',
    'deploy/Caddyfile',
)

# Перечисляем каталоги и форматы явно, чтобы не собирать всю рабочую папку.
SOURCE_DIRS = {
    'backend/app': {'.py'},
    'backend/alembic': {'.py', '.mako'},
    'backend/tests': {'.py', '.json'},
    'deploy': {'.sh'},
    'docs': {'.md', '.dot', '.svg', '.png'},
    'public': {'.png', '.jpg', '.jpeg', '.gif', '.svg', '.webp', '.ico', '.woff', '.woff2'},
    'scripts': {'.py'},
    'src': {'.ts', '.tsx', '.css', '.svg'},
}
SKIP_DIRS = {'__pycache__', 'node_modules', 'dist', 'build', 'backups', 'exports'}


def source_files(root: Path) -> list[Path]:
    paths = {Path(name) for name in ROOT_FILES}
    for directory, suffixes in SOURCE_DIRS.items():
        source_dir = root / directory
        if source_dir.is_symlink():
            raise ValueError(f'Символьная ссылка в исходниках: {directory}')
        if not source_dir.is_dir():
            raise ValueError(f'Нет каталога исходников: {directory}')
        for current, dirs, files in os.walk(source_dir, followlinks=False):
            dirs[:] = [name for name in dirs if not name.startswith('.') and name not in SKIP_DIRS]
            for name in dirs + files:
                path = Path(current) / name
                if path.is_symlink():
                    raise ValueError(f'Символьная ссылка в исходниках: {path.relative_to(root)}')
            for name in files:
                path = Path(current) / name
                if not name.startswith('.') and path.suffix in suffixes:
                    paths.add(path.relative_to(root))

    for relative in paths:
        path = root / relative
        if path.is_symlink() or any((root / parent).is_symlink() for parent in relative.parents):
            raise ValueError(f'Символьная ссылка в исходниках: {relative}')
        if not path.is_file():
            raise ValueError(f'Нет файла исходников: {relative}')
    return sorted(paths)


def export_source(root: Path, output: Path) -> int:
    paths = source_files(root)
    output.parent.mkdir(parents=True, exist_ok=True)
    # Не заменяем уже выданный архив по ошибке; для новой версии задайте другое имя.
    with ZipFile(output, 'x', compression=ZIP_DEFLATED) as archive:
        for relative in paths:
            archive.write(root / relative, Path('sirius-gate') / relative)
    return len(paths)


def main() -> None:
    root = Path(__file__).resolve().parent.parent
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=root / 'exports' / 'sirius-gate-source.zip')
    args = parser.parse_args()
    try:
        count = export_source(root, args.output)
    except (OSError, ValueError) as error:
        parser.exit(1, f'Не удалось собрать архив: {error}\n')
    print(f'Готово: {args.output} ({count} файлов)')


if __name__ == '__main__':
    main()
