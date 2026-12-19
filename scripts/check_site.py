#!/usr/bin/env python3
"""Verify the deployable site, including project-path links and multilingual SEO."""
import argparse
import hashlib
import json
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlparse, unquote, parse_qs
import xml.etree.ElementTree as ET

class Page(HTMLParser):
    def __init__(self, text):
        super().__init__(convert_charrefs=True)
        self.tags = []; self.text = []; self.json_text = ''; self.in_json = False
        self.feed(text)
    def handle_starttag(self, tag, attrs):
        data = dict(attrs); self.tags.append((tag, data))
        if tag == 'script' and data.get('type') == 'application/ld+json': self.in_json = True
    def handle_endtag(self, tag):
        if tag == 'script': self.in_json = False
    def handle_data(self, text):
        if self.in_json: self.json_text += text
        else: self.text.append(text)
    def find(self, tag, **attrs):
        return [data for name, data in self.tags if name == tag and all(data.get(k) == v for k, v in attrs.items())]

parser = argparse.ArgumentParser()
parser.add_argument('directory', nargs='?', type=Path, default=Path('.build/website/sideby'))
parser.add_argument('--base-url', default='https://sidebymac.app/')
args = parser.parse_args(); root = args.directory.resolve()
base = args.base_url.rstrip('/') + '/'; parsed_base = urlparse(base)
languages = ['en', 'ko', 'ja', 'zh-Hant', 'es-419', 'pt-BR', 'de', 'fr', 'it']
# Translated but not published yet: no page, link, alternate or sitemap entry may name them.
unpublished = {'zh-Hans': 'zh_CN'}
# Policies translated without a native legal review say the English text governs.
english_prevails = {'zh-Hans', 'de', 'fr', 'it'}
# Every page still lists the app's languages, Simplified Chinese included, in its own words.
app_simplified_chinese = {
    'en': 'Simplified Chinese', 'ko': '중국어 간체', 'ja': '簡体字中国語', 'zh-Hant': '簡體中文',
    'es-419': 'chino simplificado', 'pt-BR': 'chinês simplificado', 'zh-Hans': '简体中文',
    'de': 'vereinfachtes Chinesisch', 'fr': 'chinois simplifié', 'it': 'cinese semplificato',
}
# The control permission's list names on macOS 27.0–27.2 and 27.3 or later (docs/l10n/glossary.md
# in the app repository). Accessibility alone sends 27.3 users to the assistive-technology list.
control_lists = {
    'en': ('Device Control and Data Access', 'System & App Protection Override'),
    'ko': ('기기 제어 및 데이터 접근', '시스템 및 앱 보호 기능 오버라이드'),
    'ja': ('デバイスの制御とデータへのアクセス', 'システムとアプリの保護の上書き'),
    'zh-Hant': ('裝置控制和資料取用', '覆蓋系統與App防護'),
    'zh-Hans': ('设备控制和数据访问', '系统与App保护覆盖'),
    'es-419': ('Control de dispositivos y acceso a los datos', 'Anular protección del sistema y de las apps'),
    'pt-BR': ('Controle do Dispositivo e Acesso a Dados', 'Ignorar Proteção do Sistema e dos Apps'),
    'de': ('Gerätesteuerung und Datenzugriff', 'Umgehen von Schutzfunktionen für System und Apps'),
    'fr': ('Contrôle de l’appareil et accès aux données', 'Ignorer les protections du système et des apps'),
    'it': ('Controllo del dispositivo e accesso ai dati', 'Ignora protezioni di sistema e app'),
}
prefixes = {code: ('' if code == 'en' else code.lower() + '/') for code in languages}
expected = {'404.html', '.nojekyll', 'sitemap.xml', 'robots.txt','assets/style.css', 'assets/site.js', 'assets/sideby-icon.png'}
expected.update(prefix + 'index.html' for prefix in prefixes.values())
for language in ['en', 'ko']:
    expected.update(f'assets/sideby-{stem}-{language}.png' for stem in ['gallery', 'editor', 'spaces'])
    expected.update(f'assets/sideby-{stem}-{language}.{ext}' for stem in ['switch'] for ext in ['png', 'mp4'])
policy_slugs = ['terms', 'refunds', 'privacy', 'support']
expected.add('assets/sideby-review-demo-ko.mp4')
expected.update(prefix + slug + '/index.html' for prefix in prefixes.values() for slug in policy_slugs)
actual = {str(p.relative_to(root)) for p in root.rglob('*') if p.is_file()}
assert actual == expected, f'Unexpected deployment files: {actual ^ expected}'
assert not any(p.is_symlink() for p in root.rglob('*')), 'Symlinks are not deployable'
analytics_script = 'https://static.cloudflareinsights.com/beacon.min.js'
titles = []; descriptions = []
def check_language_links(page, language, suffix):
    # English pages send visitors to their language, so the English choice carries ?lang=en
    # to stay put even where the remembered choice cannot be stored.
    for code, prefix in prefixes.items():
        path = prefix + suffix
        assert page.find('link', rel='alternate', hreflang=code, href=base + path)
        href = parsed_base.path + path + ('?lang=en' if code == 'en' else '')
        [link] = page.find('a', lang=code, hreflang=code, href=href)
        assert link.get('aria-current') == ('page' if code == language else None)
    assert page.find('link', rel='alternate', hreflang='x-default', href=base + suffix)
    assert len(page.find('link', rel='alternate')) == len(languages) + 1, 'Only published languages are alternates'
    picker = [a for name, a in page.tags if name == 'a' and 'lang' in a]
    assert sorted(a['lang'] for a in picker) == sorted(languages), 'The picker lists exactly the published languages'
english_pages = {parsed_base.path} | {parsed_base.path + slug + '/' for slug in policy_slugs}
def check_english_links(page, language):
    # From a localized page, a link to an English page opts out, or that page sends the reader back.
    if language == 'en': return
    for link in page.find('a'):
        url = urlparse(link.get('href', ''))
        if not url.scheme and url.path in english_pages:
            assert parse_qs(url.query).get('lang') == ['en'], f'English link without ?lang=en: {link["href"]}'

for language, prefix in prefixes.items():
    relative = prefix + 'index.html'
    media_lang = 'ko' if language == 'ko' else 'en'
    text = (root / relative).read_text(); page = Page(text)
    canonical = base + prefix
    assert page.find('html', lang=language)
    assert len(page.find('h1')) == 1
    assert page.find('link', rel='canonical', href=canonical)
    check_language_links(page, language, '')
    check_english_links(page, language)
    description = page.find('meta', name='description')[0]['content']
    assert len(description) > 50; descriptions.append(description)
    assert page.find('meta', property='og:url', content=canonical)
    film_hash = hashlib.sha256((root / f'assets/sideby-switch-{media_lang}.png').read_bytes()).hexdigest()[:12]
    assert page.find('meta', property='og:image', content=base + f'assets/sideby-switch-{media_lang}.png?v={film_hash}')
    assert page.find('meta', name='twitter:card', content='summary_large_image')
    assert not page.find('meta', name='robots', content='noindex')
    assert 'noindex' not in text.lower()
    assert '${' not in text and '/Users/' not in text and '127.0.0.1' not in text
    assert [tag['src'] for tag in page.find('script') if urlparse(tag.get('src', '')).netloc] == [analytics_script], 'Cloudflare Web Analytics is the only third-party script'
    script_version = hashlib.sha256((root / 'assets/site.js').read_bytes()).hexdigest()[:12]
    assert page.find('script', src=f'{parsed_base.path}assets/site.js?v={script_version}'), 'Version the script URL so returning visitors receive playback updates'
    data = json.loads(page.json_text); app = next(item for item in data['@graph'] if item['@type'] == 'SoftwareApplication')
    assert app['name'] == 'Sideby' and app['inLanguage'] == languages
    assert next(item for item in data['@graph'] if item['@type'] == 'WebSite')['inLanguage'] == languages
    assert next(item for item in data['@graph'] if item['@type'] == 'WebPage')['inLanguage'] == language
    assert len(page.find('meta', property='og:locale:alternate')) == len(languages) - 1
    assert app['offers']['price'] == '12.99' and app['offers']['priceCurrency'] == 'USD'
    product_checkout = 'https://checkout.dodopayments.com/buy/pdt_0NsE1BI1QjY6sK2EF51FN?quantity=1'
    page_checkout = f'{product_checkout}&singlePage=true&showDiscounts=false&metadata_source=site-{language.lower()}'
    assert len(page.find('a', href=page_checkout)) == 1 and app['offers']['url'] == product_checkout
    assert '&amp;singlePage=true&amp;showDiscounts=false&amp;metadata_source=' in text, 'Escape ampersands in the buy link'
    assert page.find('a', href='https://github.com/ethznn/sideby/releases/latest/download/Sideby.dmg') and app['downloadUrl'] == 'https://github.com/ethznn/sideby/releases/latest/download/Sideby.dmg'
    assert page.find('details', id='privacy')
    assert page.find('p', **{'class': 'availability'})
    assert app_simplified_chinese[language] in text, 'List Simplified Chinese among the app languages'
    visible = ''.join(page.text)
    assert all(name in visible for name in control_lists[language]), 'Name the control list macOS 27 shows'
    assert visible.count(control_lists[language][1]) >= 2, 'The setup step and the permissions answer name the macOS 27.3 list'
    assert page.find('section', **{'class': 'hero'}), 'site.js sends English home visitors to their language by .hero'
    assert all(claim not in text.lower() for claim in ['free &amp; open source', 'free, open-source', '무료 오픈소스', 'mit license'])
    assert 'aggregateRating' not in app and 'review' not in app, 'Only publish actual reviews'
    assert len(page.find('a', href='#how')) >= 2
    assert not [tag for tag in page.find('link', rel='stylesheet') if urlparse(tag.get('href', '')).netloc], 'No external stylesheets or fonts'
    assert page.find('meta', name='color-scheme', content='light'), 'The site is light only'
    icon_version = hashlib.sha256((root / 'assets/sideby-icon.png').read_bytes()).hexdigest()[:12]
    assert page.find('link', rel='icon', href=f'{parsed_base.path}assets/sideby-icon.png?v={icon_version}')
    assert page.find('figure', id='stage') and page.find('script', id='stage-data'), 'The hero drawing needs its localized labels'
    stage = json.loads(text.split('id="stage-data">')[1].split('</script>')[0])
    assert len(stage['names']) == 3 and '{name}' in stage['live_multi'] and '{name}' in stage['live_single']
    for anchor in ['demo', 'ways', 'details', 'compare', 'questions']:
        assert page.find('section', id=anchor) and (anchor in ['ways', 'details'] or page.find('a', href='#' + anchor))
    assert len(page.find('tr')) == 5, 'The comparison has a header and four rows'
    assert len(page.find('details', **{'class': 'languages'})) == 1
    assert len([item for item in page.find('details') if item.get('class') != 'languages']) == 14, 'Six product FAQs, six purchase FAQs and two editor disclosures'
    assert page.find('section', id='purchase-questions')
    review_asset = 'assets/sideby-review-demo-ko.mp4'
    review_hash = hashlib.sha256((root / review_asset).read_bytes()).hexdigest()[:12]
    assert bool(page.find('a', href=f'{parsed_base.path}{review_asset}?v={review_hash}')) == (language == 'ko')
    assert page.find('details', **{'class': 'editor-overview'}), 'Offer the full editor as an optional view'
    assert page.find('section', id='edit')
    assert page.find('details', id='table-preview'), 'Offer the large Table screenshot with an explicit disclosure'
    assert page.find('a', href='#edit')
    [video] = page.find('video')
    version = hashlib.sha256((root / f'assets/sideby-switch-{media_lang}.mp4').read_bytes()).hexdigest()[:12]
    assert video['src'] == f'{parsed_base.path}assets/sideby-switch-{media_lang}.mp4?v={version}'
    assert video['id'] == 'film' and video.get('aria-label') and video['poster']
    assert video['width'] == '1536' and video['height'] == '680'
    assert all(attribute in video for attribute in ['controls', 'muted', 'playsinline'])
    assert video['preload'] == 'none' and 'autoplay' not in video
    for stem in ['gallery', 'editor', 'spaces']:
        version = hashlib.sha256((root / f'assets/sideby-{stem}-{media_lang}.png').read_bytes()).hexdigest()[:12]
        assert page.find('img', src=f'{parsed_base.path}assets/sideby-{stem}-{media_lang}.png?v={version}', width='2880', height='1800')
    assert page.find('a', href='https://buymeacoffee.com/ethznn')
    assert page.find('section', id='pricing')
    assert 'US$12.99' in text
    assert page.find('a', href='mailto:support@sidebymac.app')
    for slug in policy_slugs:
        assert page.find('a', href=parsed_base.path + prefix + slug + '/')
    gallery_caption = {
        'en': 'fictional connections and synthetic screens', 'ko': '가상 연결과 합성 화면',
        'ja': '架空の接続と合成画面', 'zh-Hant': '虛構的組合與合成畫面',
        'es-419': 'conexiones ficticias y pantallas simuladas', 'pt-BR': 'conexões fictícias e telas simuladas',
        'zh-Hans': '虚构的连接与合成画面', 'de': 'fiktiven Verbindungen und simulierten Bildschirmen',
        'fr': 'liaisons fictives et écrans simulés', 'it': 'collegamenti fittizi e schermate simulate',
    }[language]
    assert gallery_caption in text, 'Gallery caption must identify the sample content'
    style_version = hashlib.sha256((root / 'assets/style.css').read_bytes()).hexdigest()[:12]
    assert page.find('link', rel='stylesheet', href=f'{parsed_base.path}assets/style.css?v={style_version}')
    for tag, attrs in page.tags:
        if tag == 'img':
            assert attrs.get('width') and attrs.get('height')
            assert attrs.get('alt') or (attrs.get('alt') == '' and attrs.get('class') == 'brand-icon'), 'Only the logo beside the brand name is decorative'
            assert not attrs['src'].endswith('.gif'), 'Start with a poster so JavaScript can respect reduced motion'
        for attribute in ['href', 'src', 'poster']:
            path = attrs.get(attribute)
            if not path: continue
            parsed = urlparse(path)
            if parsed.scheme == 'mailto':
                assert parsed.path == 'support@sidebymac.app'
                continue
            if parsed.scheme:
                assert parsed.scheme == 'https'
                if parsed.netloc != parsed_base.netloc: continue
            elif path.startswith('#'):
                assert any(a.get('id') == parsed.fragment for _, a in page.tags), f'Broken anchor: {path}'
                continue
            assert parsed.path.startswith(parsed_base.path), f'Link escapes project site: {path}'
            local = unquote(parsed.path[len(parsed_base.path):])
            target = root / local
            if parsed.path.endswith('/'): target = target / 'index.html'
            assert target.is_file(), f'Broken resource: {path}'
            if target.suffix in ['.png', '.gif', '.mp4']:
                version = hashlib.sha256(target.read_bytes()).hexdigest()[:12]
                assert parse_qs(parsed.query).get('v') == [version], f'Stale media URL: {path}'
            if parsed.fragment and target.suffix == '.html':
                target_page = Page(target.read_text())
                assert any(a.get('id') == parsed.fragment for _, a in target_page.tags), f'Broken anchor: {path}'
    title = text.split('<title>')[1].split('</title>')[0]; titles.append(title)
    assert 'Mac' in title and 'Sideby' in title
    print(f'PASS {language}: canonical, language links, social metadata, JSON-LD, content, assets, project paths')
assert len(set(titles)) == len(set(descriptions)) == len(languages)
# Every legal page must remain reachable in every language, including on a custom project path.
for language, prefix in prefixes.items():
    for slug in policy_slugs:
        relative = prefix + slug + '/index.html'
        text = (root / relative).read_text(); page = Page(text)
        assert page.find('html', lang=language) and len(page.find('h1')) == 1
        assert page.find('link', rel='canonical', href=base + prefix + slug + '/')
        check_language_links(page, language, slug + '/')
        check_english_links(page, language)
        assert page.find('meta', name='description')
        assert page.find('aside', **{'class': 'policy-notice'})
        assert page.find('main', **{'class': 'policy wrap'}), 'site.js sends English policy visitors to their language by main.policy'
        if language in english_prevails:
            assert len(page.find('p', **{'class': 'policy-translation'})) == 1
            assert [a for a in page.find('a', href=parsed_base.path + slug + '/?lang=en', hreflang='en') if 'lang' not in a], 'Link the English text that governs'
        else:
            assert not page.find('p', **{'class': 'policy-translation'})
        assert page.find('a', href='mailto:support@sidebymac.app')
        assert not page.find('form')
        assert len(page.find('script')) == 2 and page.find('script', src=f'{parsed_base.path}assets/site.js?v={script_version}') and page.find('script', src=analytics_script)
        assert page.find('details', **{'class': 'languages'})
        assert '${' not in text and '/Users/' not in text
        for tag, attrs in page.tags:
            for attribute in ['href', 'src']:
                url = attrs.get(attribute)
                if not url: continue
                parsed = urlparse(url)
                if parsed.scheme == 'mailto':
                    assert parsed.path == 'support@sidebymac.app'
                    continue
                if parsed.scheme:
                    assert parsed.scheme == 'https'
                    if parsed.netloc != parsed_base.netloc: continue
                if url.startswith('#'):
                    assert any(a.get('id') == parsed.fragment for _, a in page.tags)
                    continue
                assert parsed.path.startswith(parsed_base.path), f'Policy link escapes site: {url}'
                target = root / unquote(parsed.path[len(parsed_base.path):])
                if parsed.path.endswith('/'): target /= 'index.html'
                assert target.is_file(), f'Broken policy link: {url}'
                if parsed.fragment:
                    assert any(a.get('id') == parsed.fragment for _, a in Page(target.read_text()).tags)
        for destination in policy_slugs:
            assert page.find('a', href=parsed_base.path + prefix + destination + '/')
        if slug == 'support':
            visible = ''.join(page.text)
            assert all(name in visible for name in control_lists[language]), 'Installation help names the control list macOS 27 shows'
        assert not any('/releases' in a.get('href','') or urlparse(a.get('href','')).path.lower().endswith(('.dmg','.pkg','.zip')) for a in page.find('a'))
        print(f'PASS {language}/{slug}: readable policy, canonical, language switching, navigation and support')
urls = [node.text for node in ET.parse(root / 'sitemap.xml').findall('.//{http://www.sitemaps.org/schemas/sitemap/0.9}loc')]
assert urls == [base + prefix for prefix in prefixes.values()] + [base + prefix + slug + '/' for prefix in prefixes.values() for slug in policy_slugs]
assert (root / 'robots.txt').read_text().splitlines() == ['User-agent: *', 'Allow: /', '', f'Sitemap: {base}sitemap.xml']
assert Page((root / '404.html').read_text()).find('meta', name='robots', content='noindex')
for path in root.rglob('*'):
    if path.suffix in ['.html', '.xml', '.txt']:
        text = path.read_text()
        for code, locale in unpublished.items():
            assert code.lower() not in text.lower() and locale not in text, f'{path.relative_to(root)} names unpublished {code}'
print(f'PASS robots, sitemap and deployment allowlist: {len(actual)} public files; no app bundles or local production files')
