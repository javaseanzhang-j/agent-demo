import tempfile
import unittest
from pathlib import Path

from enterprise_kb_agent.loaders import load_document, load_documents


class LoaderTests(unittest.TestCase):
    def test_load_markdown_document(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            doc_path = Path(temp_dir) / "policy.md"
            doc_path.write_text("# Policy\n\nUse approved systems.", encoding="utf-8")

            docs = load_document(doc_path)

        self.assertEqual(len(docs), 1)
        self.assertIn("approved systems", docs[0].page_content)
        self.assertEqual(docs[0].metadata["file_name"], "policy.md")

    def test_load_documents_skips_unsupported_files(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            (temp_path / "note.txt").write_text("hello", encoding="utf-8")
            (temp_path / "image.png").write_text("not a real image", encoding="utf-8")

            docs = load_documents(temp_path)

        self.assertEqual(len(docs), 1)
        self.assertEqual(docs[0].metadata["file_name"], "note.txt")


if __name__ == "__main__":
    unittest.main()
