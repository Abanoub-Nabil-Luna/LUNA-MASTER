import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from lok_capabilities import FormatConverter


class FormatConverterTests(unittest.TestCase):
    def test_refuses_to_overwrite_existing_output(self):
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / 'report.docx'
            target = Path(folder) / 'report.pdf'
            source.write_text('source', encoding='utf-8')
            target.write_bytes(b'keep-me')
            with patch('lok_capabilities.shutil.which', return_value='soffice'), patch('lok_capabilities.subprocess.run') as run:
                ok, message = FormatConverter.convert(source, 'pdf')
            self.assertFalse(ok)
            self.assertIn('لن أستبدله', message)
            self.assertEqual(target.read_bytes(), b'keep-me')
            run.assert_not_called()

    def test_conversion_publishes_generated_pdf(self):
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / 'report.docx'
            source.write_text('source', encoding='utf-8')
            def fake_run(args, **kwargs):
                output_dir = Path(args[args.index('--outdir') + 1])
                (output_dir / 'report.pdf').write_bytes(b'%PDF-test')
                return SimpleNamespace(returncode=0, stdout='ok', stderr='')
            with patch('lok_capabilities.shutil.which', return_value='soffice'), patch('lok_capabilities.subprocess.run', side_effect=fake_run):
                ok, message = FormatConverter.convert_to_pdf(source)
            self.assertTrue(ok)
            self.assertTrue((Path(folder) / 'report.pdf').is_file())
            self.assertEqual((Path(folder) / 'report.pdf').read_bytes(), b'%PDF-test')

    def test_conversion_supports_spreadsheet_target(self):
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / 'data.csv'
            source.write_text('name,value\na,1', encoding='utf-8')
            def fake_run(args, **kwargs):
                self.assertIn('xlsx', args[args.index('--convert-to') + 1])
                output_dir = Path(args[args.index('--outdir') + 1])
                (output_dir / 'data.xlsx').write_bytes(b'xlsx-test')
                return SimpleNamespace(returncode=0, stdout='ok', stderr='')
            with patch('lok_capabilities.shutil.which', return_value='soffice'), patch('lok_capabilities.subprocess.run', side_effect=fake_run):
                ok, message = FormatConverter.convert(source, 'xlsx')
            self.assertTrue(ok)
            self.assertEqual((Path(folder) / 'data.xlsx').read_bytes(), b'xlsx-test')

    def test_rejects_unsupported_target_format(self):
        ok, message = FormatConverter.convert('anything.docx', 'exe')
        self.assertFalse(ok)
        self.assertIn('غير مدعومة', message)

    def test_rejects_same_source_and_target_format(self):
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / 'already.pdf'
            source.write_bytes(b'%PDF')
            ok, message = FormatConverter.convert(source, '.PDF')
            self.assertFalse(ok)
            self.assertIn('بالفعل بصيغة PDF', message)

    def test_missing_source_is_reported(self):
        ok, message = FormatConverter.convert('/not/a/real/file.docx', 'pdf')
        self.assertFalse(ok)
        self.assertIn('غير موجود', message)

    def test_missing_libreoffice_is_reported(self):
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / 'report.docx'
            source.write_text('source', encoding='utf-8')
            with patch('lok_capabilities.shutil.which', return_value=None):
                ok, message = FormatConverter.convert(source, 'pdf')
            self.assertFalse(ok)
            self.assertIn('LibreOffice', message)

    def test_supported_formats_are_explicit_allowlist(self):
        self.assertEqual(set(FormatConverter.supported_formats()), {
            'pdf', 'docx', 'odt', 'rtf', 'txt', 'html', 'xlsx', 'ods', 'csv', 'pptx', 'odp'
        })


if __name__ == '__main__':
    unittest.main()
