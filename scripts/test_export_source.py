import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile

from export_source import ROOT_FILES, SOURCE_DIRS, export_source


class ExportSourceTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        for directory in SOURCE_DIRS:
            (self.root / directory).mkdir(parents=True, exist_ok=True)
        for name in ROOT_FILES:
            self.write(name, 'example source')
        self.output = self.root / 'exports' / 'source.zip'

    def write(self, name: str, content: str) -> None:
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding='utf-8')

    def test_current_source_is_included_and_local_data_is_excluded(self) -> None:
        source_names = (
            'backend/app/tasks/new_family.py',
            'backend/tests/fixtures/example.json',
            'src/tasks/newScene.tsx',
            'docs/CODE_STYLE.md',
            'public/logo.png',
            'scripts/export_source.py',
        )
        private_names = (
            '.git/config',
            '.claude/notes.md',
            '.understand-anything/graph.json',
            '.env.production',
            'PROJECT_CONTEXT.md',
            'sirius_gate.db',
            'backend/.env',
            'backend/.venv/private.py',
            'backend/local_demo.db',
            'backend/app/.env.local',
            'backend/app/__pycache__/cached.py',
            'backend/app/local.sqlite3',
            'backend/app/local.db-wal',
            'backend/tests/.pytest_cache/cache.json',
            'src/node_modules/private.ts',
            'src/dist/bundle.ts',
            'docs/.private/notes.md',
            'docs/backups/notes.md',
            'docs/exports/notes.md',
        )
        for name in source_names:
            self.write(name, 'current uncommitted content')
        for name in private_names:
            self.write(name, 'private fixture')

        count = export_source(self.root, self.output)

        with ZipFile(self.output) as archive:
            names = set(archive.namelist())
            expected = {f'sirius-gate/{name}' for name in ROOT_FILES + source_names}
            self.assertEqual(names, expected)
            self.assertEqual(count, len(expected))
            self.assertIsNone(archive.testzip())
            self.assertEqual(
                archive.read('sirius-gate/backend/app/tasks/new_family.py'), b'current uncommitted content'
            )

    def test_symlink_cannot_add_an_external_file(self) -> None:
        self.write('private.py', 'private fixture')
        (self.root / 'backend/app/linked.py').symlink_to(self.root / 'private.py')

        with self.assertRaisesRegex(ValueError, 'Символьная ссылка'):
            export_source(self.root, self.output)
        self.assertFalse(self.output.exists())

    def test_symlink_directory_cannot_add_external_files(self) -> None:
        self.write('private/source.ts', 'private fixture')
        (self.root / 'src/linked').symlink_to(self.root / 'private', target_is_directory=True)

        with self.assertRaisesRegex(ValueError, 'Символьная ссылка'):
            export_source(self.root, self.output)
        self.assertFalse(self.output.exists())

    def test_existing_archive_is_preserved(self) -> None:
        self.write('exports/source.zip', 'previous archive')

        with self.assertRaises(FileExistsError):
            export_source(self.root, self.output)
        self.assertEqual(self.output.read_text(), 'previous archive')


if __name__ == '__main__':
    unittest.main()
