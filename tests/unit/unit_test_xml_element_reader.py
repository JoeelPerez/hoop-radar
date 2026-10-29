import unittest
from xml.etree import ElementTree

from common.reader.xml_element_reader import XmlElementReader


class TestXmlElementReader(unittest.TestCase):

    def parse(self, xml):
        return XmlElementReader.parse(xml)

    def test_exposes_the_tag_of_the_root_element(self):
        self.assertEqual("results", self.parse("<results/>").tag)

    def test_children_returns_readers_in_document_order(self):
        root = self.parse("<results><game><id>1</id></game><game><id>2</id></game></results>")

        children = root.children_on_tag("game")

        self.assertEqual(["1", "2"], [child.text_on_tag("id") for child in children])
        self.assertTrue(all(isinstance(child, XmlElementReader) for child in children))

    def test_children_only_returns_direct_children_with_that_tag(self):
        root = self.parse("<results><game/><other><game/></other></results>")

        self.assertEqual(1, len(root.children_on_tag("game")))

    def test_children_is_empty_when_there_are_none(self):
        self.assertEqual([], self.parse("<results/>").children_on_tag("game"))

    def test_optional_text_returns_the_stripped_text(self):
        root = self.parse("<game><code>  RED \n</code></game>")

        self.assertEqual("RED", root.optional_text_on_tag("code"))

    def test_optional_text_is_none_when_the_element_is_missing(self):
        self.assertIsNone(self.parse("<game/>").optional_text_on_tag("code"))

    def test_optional_text_is_none_when_the_element_is_empty_or_blank(self):
        for xml in ("<game><code/></game>", "<game><code></code></game>", "<game><code>   </code></game>"):
            with self.subTest(xml=xml):
                self.assertIsNone(self.parse(xml).optional_text_on_tag("code"))

    def test_optional_text_keeps_the_first_element_when_repeated(self):
        root = self.parse("<game><code>A</code><code>B</code></game>")

        self.assertEqual("A", root.optional_text_on_tag("code"))

    def test_required_text_returns_the_stripped_text(self):
        self.assertEqual("RED", self.parse("<game><code> RED </code></game>").text_on_tag("code"))

    def test_required_text_fails_when_the_element_is_missing(self):
        with self.assertRaisesRegex(ValueError, "missing code"):
            self.parse("<game/>").text_on_tag("code")

    def test_required_text_fails_when_the_element_is_empty(self):
        with self.assertRaisesRegex(ValueError, "missing code"):
            self.parse("<game><code>  </code></game>").text_on_tag("code")

    def test_parse_fails_with_the_xml_library_error_on_invalid_xml(self):
        with self.assertRaises(ElementTree.ParseError):
            self.parse("not xml")

    def test_parses_a_document_with_an_xml_declaration(self):
        root = self.parse('<?xml version="1.0" encoding="UTF-8"?><results><game/></results>')

        self.assertEqual(1, len(root.children_on_tag("game")))


if __name__ == "__main__":
    unittest.main()
