from xml.etree import ElementTree


class XmlElementReader:

    def __init__(self, element: ElementTree.Element):
        self._element = element

    @classmethod
    def parse(cls, text: str) -> "XmlElementReader":
        return cls(ElementTree.fromstring(text))

    @property
    def tag(self) -> str:
        return self._element.tag

    def get_children_readers_on_tag(self, tag: str) -> list["XmlElementReader"]:
        return [XmlElementReader(child) for child in self._element.findall(tag)]

    def optional_text_on_tag(self, tag: str) -> str | None:
        text = self._element.findtext(tag)
        return (text.strip() or None) if text is not None else None

    def text_on_tag(self, tag: str) -> str:
        text = self.optional_text_on_tag(tag)
        if text is None:
            raise ValueError(f"missing {tag}.")
        return text
