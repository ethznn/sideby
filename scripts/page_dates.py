"""Recognise when a page's own content changes, so the sitemap's dates can be trusted.

Google uses lastmod only while it "consistently" matches reality, and counts the main text,
structured data and links as changes, not the footer. site/lastmod.json keeps each page's
fingerprint and the time it last changed; build_site.py --stamp updates it.
"""
import hashlib
import json
from html.parser import HTMLParser
from pathlib import Path

LEDGER = Path(__file__).resolve().parents[1] / 'site/lastmod.json'

class Content(HTMLParser):
    def __init__(self, base_path):
        super().__init__(convert_charrefs=True)
        self.base_path = base_path; self.parts = []; self.main = False; self.reading = None
    def handle_starttag(self, tag, attrs):
        data = dict(attrs)
        if tag == 'main': self.main = True
        if tag == 'title' or (tag == 'script' and data.get('type') == 'application/ld+json'): self.reading = tag
        elif tag == 'script': self.reading = ''
        if tag == 'meta' and data.get('name') == 'description': self.parts.append(data['content'])
        if self.main:
            self.parts += [data[key].removeprefix(self.base_path) for key in ['href', 'src'] if data.get(key)]
    def handle_endtag(self, tag):
        if tag == 'main': self.main = False
        if tag in ['title', 'script']: self.reading = None
    def handle_data(self, text):
        if self.reading or (self.main and self.reading is None): self.parts.append(text)

def fingerprint(page, base):
    # Title, description, structured data, and the text, links and media of <main>. The header,
    # footer, styles and scripts are shared by every page, so a change there dates no page.
    content = Content('/' + base.split('/', 3)[3])
    content.feed(page.replace(base, '/'))
    return hashlib.sha256(' '.join(' '.join(content.parts).split()).encode()).hexdigest()[:12]

def write_ledger(entries):
    LEDGER.write_text('{\n' + ',\n'.join(f'  {json.dumps(path)}: {json.dumps(entry)}' for path, entry in entries.items()) + '\n}\n')
