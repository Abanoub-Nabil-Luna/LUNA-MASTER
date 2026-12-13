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
        import openpyxl

        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / 'data.csv'
            source.write_text('name,value\na,1', encoding='utf-8')
            with patch('lok_capabilities.shutil.which', return_value=None) as which:
                ok, message = FormatConverter.convert(source, 'xlsx')
            self.assertTrue(ok)
            self.assertIn('المسار الخفيف', message)
            which.assert_not_called()
            workbook = openpyxl.load_workbook(Path(folder) / 'data.xlsx')
            sheet = workbook.active
            self.assertEqual([cell.value for cell in sheet[1]], ['name', 'value'])
            self.assertEqual([cell.value for cell in sheet[2]], ['a', '1'])

    def test_spreadsheet_without_native_pair_falls_back_to_libreoffice(self):
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / 'data.csv'
            source.write_text('name,value\na,1', encoding='utf-8')
            def fake_run(args, **kwargs):
                self.assertIn('ods', args[args.index('--convert-to') + 1])
                output_dir = Path(args[args.index('--outdir') + 1])
                (output_dir / 'data.ods').write_bytes(b'ods-test')
                return SimpleNamespace(returncode=0, stdout='ok', stderr='')
            with patch('lok_capabilities.shutil.which', return_value='soffice'), patch('lok_capabilities.subprocess.run', side_effect=fake_run):
                ok, message = FormatConverter.convert(source, 'ods')
            self.assertTrue(ok)
            self.assertEqual((Path(folder) / 'data.ods').read_bytes(), b'ods-test')

    def test_native_txt_to_docx_conversion(self):
        import docx as docx_module

        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / 'notes.md'
            source.write_text('# عنوان\n\nسطر أول\n- نقطة قائمة', encoding='utf-8')
            with patch('lok_capabilities.shutil.which', return_value=None) as which:
                ok, message = FormatConverter.convert(source, 'docx')
            self.assertTrue(ok)
            which.assert_not_called()
            document = docx_module.Document(str(Path(folder) / 'notes.docx'))
            texts = [p.text for p in document.paragraphs]
            self.assertIn('عنوان', texts)
            self.assertIn('نقطة قائمة', texts)

    def test_native_docx_to_txt_roundtrip(self):
        import docx as docx_module

        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / 'memo.docx'
            doc = docx_module.Document(); doc.add_paragraph('نص تجريبي للتحويل'); doc.save(str(source))
            with patch('lok_capabilities.shutil.which', return_value=None) as which:
                ok, message = FormatConverter.convert(source, 'txt')
            self.assertTrue(ok)
            which.assert_not_called()
            self.assertIn('نص تجريبي للتحويل', (Path(folder) / 'memo.txt').read_text(encoding='utf-8'))

    def test_native_oversized_input_falls_back_to_libreoffice(self):
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / 'big.csv'
            source.write_text('name,value\n' + 'a,1\n' * 20_000, encoding='utf-8')
            def fake_run(args, **kwargs):
                output_dir = Path(args[args.index('--outdir') + 1])
                (output_dir / 'big.xlsx').write_bytes(b'xlsx-test')
                return SimpleNamespace(returncode=0, stdout='ok', stderr='')
            with patch('lok_capabilities.shutil.which', return_value='soffice'), patch('lok_capabilities.subprocess.run', side_effect=fake_run) as run:
                ok, message = FormatConverter.convert(source, 'xlsx')
            self.assertTrue(ok)
            run.assert_called_once()

    def test_native_conversion_refuses_to_overwrite(self):
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / 'memo.docx'
            import docx as docx_module
            doc = docx_module.Document(); doc.add_paragraph('نص'); doc.save(str(source))
            target = Path(folder) / 'memo.txt'
            target.write_text('keep-me', encoding='utf-8')
            with patch('lok_capabilities.shutil.which', return_value=None) as which:
                ok, message = FormatConverter.convert(source, 'txt')
            self.assertFalse(ok)
            self.assertIn('لن أستبدله', message)
            which.assert_not_called()
            self.assertEqual(target.read_text(encoding='utf-8'), 'keep-me')

    def test_native_markdown_to_pdf_with_arabic_shaping(self):
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / 'report.md'
            source.write_text('# تقرير\n\nسطر عربي تجريبي', encoding='utf-8')
            with patch('lok_capabilities.shutil.which', return_value=None) as which:
                ok, message = FormatConverter.convert(source, 'pdf')
            self.assertTrue(ok)
            which.assert_not_called()
            produced = Path(folder) / 'report.pdf'
            self.assertGreater(produced.stat().st_size, 0)
            import unicodedata
            from pypdf import PdfReader
            text = '\n'.join((page.extract_text() or '') for page in PdfReader(str(produced)).pages)
            normalized = unicodedata.normalize('NFKC', text.replace(' ', ''))
            self.assertTrue(set('تقرير') <= set(normalized))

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
