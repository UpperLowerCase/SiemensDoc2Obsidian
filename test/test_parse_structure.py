import json
import unittest
from pathlib import Path
from unittest.mock import MagicMock

from src.model.source import parse_structure, Node


class TestParseStructure(unittest.TestCase):
    """Unit tests for the `parse_structure` function.

    Attributes:
        sample_js (str): Sample JavaScript content of a `scriptdata.js` file
            containing document info and a three-level node hierarchy.
    """

    def setUp(self):
        """Creates a realistic sample `scriptdata.js` content for the tests."""
        self.sample_js = """
        var g_documentInfoObject = new Object();
        var g_DefaultDocumentId = "100";
        g_documentInfoObject["100"] = {"Title": "Handbuch", "Version": "2.1"};

        var g_nodeDict = new Array();
        g_nodeDict[1] = {"TreeId": "root_1", "ContainerId": "c1", "Chapter": "0", "Title": "Start", "NodeType": "document", "Parent": "", "SubNodes": "ch_1|ch_2"};
        g_nodeDict[2] = {"TreeId": "ch_1", "DocumentId": "200", "ContainerId": "c2", "Chapter": "1", "Title": "Einleitung", "NodeType": "chapter", "Parent": "root_1", "SubNodes": "pg_1"};
        g_nodeDict[3] = {"TreeId": "pg_1", "ContainerId": "c3", "Chapter": "1.1", "Title": "Überblick", "NodeType": "page", "Parent": "ch_1", "SubNodes": ""};
        """

    def _create_mock_source(self, files: dict[str, str]) -> MagicMock:
        """Creates a mocked Source object from a mapping of file paths to contents.

        Args:
            files (dict[str, str]): A dictionary mapping relative file paths to
                their text contents.

        Returns:
            MagicMock: A configured mock object behaving like a `Source` instance.
        """
        """Hilfsmethode zum Erstellen eines gemockten Source-Objekts."""
        mock_src = MagicMock()
        mock_src.files = {path: object() for path in files}
        mock_src.read_text.side_effect = lambda path: files[path]
        return mock_src

    def test_parse_valid_structure_with_subpath(self):
        """Tests parsing a complete structure including a subdirectory base path."""
        src = self._create_mock_source({
            "docs/v1/js/scriptdata.js": self.sample_js,
            "docs/v1/index.html": "<html></html>",
        })

        base, info, nodes, root_id = parse_structure(src)

        # Base-Pfad & Metadaten prüfen
        self.assertEqual(base, "docs/v1/")
        self.assertEqual(info, {"Title": "Handbuch", "Version": "2.1"})
        self.assertEqual(root_id, "root_1")
        self.assertEqual(len(nodes), 3)

        # Root-Knoten (nutzt g_DefaultDocumentId, da DocumentId fehlt)
        root = nodes["root_1"]
        self.assertIsInstance(root, Node)
        self.assertEqual(root.doc_id, "100")
        self.assertEqual(root.title, "Start")
        self.assertEqual(root.ntype, "document")
        self.assertEqual(root.parent, "")
        self.assertEqual(root.children, ["ch_1", "ch_2"])
        self.assertEqual(root.relpath, Path())

        # Kind-Knoten (überschreibt doc_id explizit mit "200")
        ch1 = nodes["ch_1"]
        self.assertEqual(ch1.doc_id, "200")
        self.assertEqual(ch1.parent, "root_1")
        self.assertEqual(ch1.children, ["pg_1"])

        # Blatt-Knoten (leere SubNodes -> leere Liste)
        pg1 = nodes["pg_1"]
        self.assertEqual(pg1.children, [])

    def test_parse_root_level_scriptdata_case_insensitive(self):
        """Tests locating `scriptdata.js` at the root level using case-insensitive matching."""
        src = self._create_mock_source({
            "JS/ScriptData.JS": self.sample_js
        })

        base, _, _, root_id = parse_structure(src)

        self.assertEqual(base, "")
        self.assertEqual(root_id, "root_1")

    def test_selects_first_sorted_scriptdata_when_multiple_exist(self):
        """Tests that the alphabetically first `scriptdata.js` is selected when multiple exist."""
        js_b = 'g_nodeDict[1] = {"TreeId": "node_b", "NodeType": "document"};'
        js_a = 'g_nodeDict[1] = {"TreeId": "node_a", "NodeType": "document"};'

        src = self._create_mock_source({
            "b/js/scriptdata.js": js_b,
            "a/js/scriptdata.js": js_a,
        })

        base, _, _, root_id = parse_structure(src)

        self.assertEqual(base, "a/")
        self.assertEqual(root_id, "node_a")

    def test_missing_scriptdata_raises_index_error(self):
        """Tests that a missing `scriptdata.js` file raises an IndexError."""
        src = self._create_mock_source({"other/file.txt": "inhalt"})

        with self.assertRaises(IndexError):
            parse_structure(src)

    def test_no_root_node_raises_value_error(self):
        """Tests that a ValueError is raised when no root node can be found."""
        js_without_root = """
        g_nodeDict[1] = {"TreeId": "child_1", "NodeType": "page", "Parent": "missing_parent"};
        """
        src = self._create_mock_source({"js/scriptdata.js": js_without_root})

        with self.assertRaises(ValueError):
            parse_structure(src)

    def test_malformed_json_raises_json_decode_error(self):
        """Tests that malformed JSON inside `g_nodeDict` raises a JSONDecodeError."""
        broken_js = 'g_nodeDict[1] = {"TreeId": "broken", ungültiges_json};'
        src = self._create_mock_source({"js/scriptdata.js": broken_js})

        with self.assertRaises(json.JSONDecodeError):
            parse_structure(src)

    def test_missing_optional_document_info_returns_empty_dict(self):
        """Tests that missing optional document metadata returns an empty dictionary."""
        minimal_js = 'g_nodeDict[1] = {"TreeId": "only_root"};'
        src = self._create_mock_source({"js/scriptdata.js": minimal_js})

        _, info, nodes, root_id = parse_structure(src)

        self.assertEqual(info, {})
        self.assertEqual(root_id, "only_root")
        self.assertEqual(nodes["only_root"].doc_id, "")


if __name__ == "__main__":
    unittest.main()
