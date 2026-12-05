import tempfile
import unittest
import zipfile
from pathlib import Path

from lok_capabilities import DocumentReader, FileSafetyInspector
from loky_office_package import (
    OfficePackageInspectionError,
    inspect_office_package,
)


def make_docx(path: Path, *, content_type=None, document_xml=None, extra=None):
    types = content_type or (
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"
    )
    parts = {
        "[Content_Types].xml": (
            '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            f'<Override PartName="/word/document.xml" ContentType="{types}"/>'
            "</Types>"
        ),
        "_rels/.rels": (
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>'
            "</Relationships>"
        ),
        "word/document.xml": document_xml or (
            '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
            "<w:body><w:p><w:r><w:t>hello</w:t></w:r></w:p></w:body></w:document>"
        ),
    }
    parts.update(extra or {})
    with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for name, value in parts.items():
            archive.writestr(name, value)


class OfficePackageInspectorTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)

    def tearDown(self):
        self.temp.cleanup()

    def test_valid_docx_is_accepted(self):
        path = self.root / "safe.docx"
        make_docx(path)
        report = inspect_office_package(path)
        self.assertTrue(report.valid)
        self.assertTrue(report.editable_by_basic_tools)
        self.assertEqual(report.format, "Word")
        self.assertEqual(report.read_only_reasons, ())

    def test_macro_enabled_and_signed_doc_is_classified_read_only(self):
        path = self.root / "signed.docm"
        make_docx(
            path,
            content_type="application/vnd.ms-word.document.macroEnabled.main+xml",
            extra={
                "word/vbaProject.bin": b"not executed",
                "_xmlsignatures/sig1.xml": "<Signature/>",
            },
        )
        report = inspect_office_package(path)
        self.assertFalse(report.editable_by_basic_tools)
        self.assertIn("macros", report.read_only_reasons)
        self.assertIn("signature", report.read_only_reasons)

    def test_tracked_changes_and_external_embeds_are_read_only(self):
        path = self.root / "review.docx"
        make_docx(
            path,
            document_xml=(
                '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
                "<w:body><w:p><w:ins><w:r><w:t>review</w:t></w:r></w:ins></w:p></w:body></w:document>"
            ),
            extra={
                "word/_rels/document.xml.rels": (
                    '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                    '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" '
                    'Target="https://example.invalid/image.png" TargetMode="External"/>'
                    "</Relationships>"
                )
            },
        )
        report = inspect_office_package(path)
        self.assertIn("tracked_changes", report.read_only_reasons)
        self.assertIn("external_content", report.read_only_reasons)

    def test_archive_path_traversal_is_rejected(self):
        path = self.root / "unsafe.docx"
        make_docx(path, extra={"../outside.txt": "no"})
        with self.assertRaises(OfficePackageInspectionError):
            inspect_office_package(path)

    def test_suspicious_compression_ratio_is_rejected(self):
        path = self.root / "compressed.docx"
        make_docx(path, extra={"word/large-part.xml": "x" * (3 * 1024 * 1024)})
        with self.assertRaises(OfficePackageInspectionError):
            inspect_office_package(path)

    def test_wrong_package_extension_is_rejected_before_parser_runs(self):
        path = self.root / "bad.docx"
        path.write_bytes(b"not an office zip")
        with self.assertRaises(OfficePackageInspectionError):
            DocumentReader.read(path, ocr_enabled=False)

    def test_file_safety_report_includes_office_preflight(self):
        path = self.root / "safe.docx"
        make_docx(path)
        report = FileSafetyInspector.inspect(path)
        self.assertTrue(report["office_package"]["valid"])
        self.assertTrue(report["office_package"]["editable_by_basic_tools"])


if __name__ == "__main__":
    unittest.main()
