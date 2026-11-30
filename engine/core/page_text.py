"""Project a bounded HTML prefix to inert text for the online report."""
from html.parser import HTMLParser
import unicodedata


EXCLUDED = {'script', 'style', 'template', 'noscript', 'svg', 'iframe', 'form', 'textarea', 'object'}
SELECTED = {'title', 'h1', 'h2', 'h3', 'p'}


class PageTextParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.ignored = []
        self.tag = None
        self.text = ''
        self.title = ''
        self.blocks = []

    def handle_starttag(self, tag, _attrs):
        if tag in EXCLUDED:
            self.ignored.append(tag)
        elif not self.ignored and tag in SELECTED:
            self.tag, self.text = tag, ''

    def handle_data(self, data):
        if self.tag and not self.ignored:
            self.text += data[:360 - len(self.text)]

    def handle_endtag(self, tag):
        if self.ignored:
            if tag == self.ignored[-1]:
                self.ignored.pop()
            return
        if self.tag != tag:
            return
        text = ''.join(' ' if char.isspace() else char for char in self.text
                       if char.isspace() or unicodedata.category(char) not in ('Cc', 'Cf'))
        text = ' '.join(text.split())
        self.tag, self.text = None, ''
        if not text:
            return
        if tag == 'title':
            self.title = self.title or text[:140]
        elif len(self.blocks) < 6:
            kind = 'paragraph' if tag == 'p' else 'heading'
            self.blocks.append({'kind': kind, 'text': text[:300 if kind == 'paragraph' else 140]})


def project_page_text(text):
    parser = PageTextParser()
    parser.feed(text)
    blocks = [block for block in parser.blocks if block['kind'] != 'heading' or block['text'] != parser.title]
    if parser.title or blocks:
        return {'title': parser.title, 'blocks': blocks}
    return None
