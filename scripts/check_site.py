#!/usr/bin/env python3
"""Verify the deployable site, including project-path links and multilingual SEO."""
import argparse
import hashlib
import json
import re
from datetime import datetime, timedelta, timezone
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlencode, urlparse, unquote, parse_qs
import xml.etree.ElementTree as ET
from page_dates import LEDGER, fingerprint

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
# Search tools have called Sideby a free open-source app, so every home page says it is not one.
not_open_source = {
    'en': 'is not open source', 'ko': '오픈소스가 아닙니다', 'ja': 'オープンソースではありません', 'zh-Hant': '並非開放原始碼',
    'es-419': 'no es de código abierto', 'pt-BR': 'não tem código aberto', 'de': 'nicht Open Source',
    'fr': 'n’est pas open source', 'it': 'non è open source',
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
indexnow_key = (LEDGER.parent / 'indexnow-key.txt').read_text()
expected = {'404.html', '.nojekyll', 'sitemap.xml', 'robots.txt', f'{indexnow_key}.txt', 'assets/style.css', 'assets/site.js', 'assets/sideby-icon.png'}
expected.update(prefix + 'index.html' for prefix in prefixes.values())
for language in ['en', 'ko']:
    expected.update(f'assets/sideby-{stem}-{language}.png' for stem in ['gallery', 'editor', 'spaces'])
    expected.update(f'assets/sideby-{stem}-{language}.{ext}' for stem in ['switch'] for ext in ['png', 'mp4'])
policy_slugs = ['terms', 'refunds', 'privacy', 'support']
# Download, checkout and thank-you pages exist in every language but stay out of search and the sitemap.
utility_slugs = ['download', 'buy', 'thanks']
expected.add('assets/sideby-review-demo-ko.mp4')
expected.update(f'assets/sideby-og-{code.lower()}.png' for code in languages)
expected.update(prefix + slug + '/index.html' for prefix in prefixes.values() for slug in policy_slugs + utility_slugs)
# Guides, by language: indexed articles that each answer one search question.
guides = {code: ['save-window-layouts', 'switch-desktops-by-keyboard', 'switch-spaces-all-displays'] for code in ['en', 'ko', 'ja', 'zh-Hant', 'es-419', 'pt-BR', 'de', 'fr', 'it']}
guide_paths = [prefixes[code] + 'guides/' + slug + '/' for code in languages for slug in guides.get(code, [])]
expected.update(path + 'index.html' for path in guide_paths)
actual = {str(p.relative_to(root)) for p in root.rglob('*') if p.is_file()}
assert actual == expected, f'Unexpected deployment files: {actual ^ expected}'
assert not any(p.is_symlink() for p in root.rglob('*')), 'Symlinks are not deployable'
analytics_script = 'https://static.cloudflareinsights.com/beacon.min.js'
dmg = 'https://github.com/ethznn/sideby/releases/latest/download/Sideby.dmg'
product_checkout = 'https://checkout.dodopayments.com/buy/pdt_0NsE1BI1QjY6sK2EF51FN?quantity=1'
def checkout_link(language):
    # The link /buy/ opens before the browser adds a ref or discount code: no coupon box, the page
    # language as source and metadata, and that language's thank-you page after paying.
    query = urlencode({'metadata_source': 'site-' + language.lower(), 'metadata_lang': language,
                       'redirect_url': base + prefixes[language] + 'thanks/'})
    return f'{product_checkout}&singlePage=true&showDiscounts=false&{query}'
def check_resources(page):
    # Every same-site link and resource resolves to a deployed file, with fresh media versions.
    for tag, attrs in page.tags:
        for attribute in ['href', 'src', 'poster']:
            path = attrs.get(attribute)
            if not path: continue
            parsed = urlparse(path)
            if parsed.scheme == 'mailto':
                assert parsed.path == 'support@sidebymac.app', f'Unexpected mail link: {path}'
                continue
            if parsed.scheme:
                assert parsed.scheme == 'https'
                if parsed.netloc != parsed_base.netloc: continue
            elif path.startswith('#'):
                assert any(a.get('id') == parsed.fragment for _, a in page.tags), f'Broken anchor: {path}'
                continue
            assert parsed.path.startswith(parsed_base.path), f'Link escapes project site: {path}'
            target = root / unquote(parsed.path[len(parsed_base.path):])
            if parsed.path.endswith('/'): target = target / 'index.html'
            assert target.is_file(), f'Broken resource: {path}'
            if target.suffix in ['.png', '.gif', '.mp4']:
                version = hashlib.sha256(target.read_bytes()).hexdigest()[:12]
                assert parse_qs(parsed.query).get('v') == [version], f'Stale media URL: {path}'
            if parsed.fragment and target.suffix == '.html':
                assert any(a.get('id') == parsed.fragment for _, a in Page(target.read_text()).tags), f'Broken anchor: {path}'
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
    # The link preview is the 1200×630 image drawn for this language.
    og_asset = f'assets/sideby-og-{language.lower()}.png'
    og_hash = hashlib.sha256((root / og_asset).read_bytes()).hexdigest()[:12]
    og_image = base + f'{og_asset}?v={og_hash}'
    assert page.find('meta', property='og:image', content=og_image) and page.find('meta', name='twitter:image', content=og_image)
    assert (root / og_asset).read_bytes()[16:24] == (1200).to_bytes(4, 'big') + (630).to_bytes(4, 'big'), 'The preview image is 1200×630'
    assert page.find('meta', property='og:image:width', content='1200') and page.find('meta', property='og:image:height', content='630')
    assert page.find('meta', property='og:image:alt')[0]['content'] and page.find('meta', name='twitter:image:alt')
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
    # The publisher, screenshots and contact in the data are the ones the page shows.
    [publisher] = [item for item in data['@graph'] if item['@type'] == 'Organization']
    assert publisher['name'] == 'A GROVE' and publisher['name'] in ''.join(page.text)
    assert page.find('a', href='mailto:' + publisher['contactPoint']['email'])
    assert all(item['publisher'] == {'@id': publisher['@id']} for item in data['@graph'] if item['@type'] in ['WebSite', 'SoftwareApplication'])
    assert len(app['screenshot']) == 3 and all(page.find('img', src='/' + url.split('/', 3)[3]) for url in app['screenshot'] + [app['image']])
    assert all(item['name'] == 'Sideby' and item['alternateName'] == 'Sideby for Mac' for item in data['@graph'] if item['@type'] in ['WebSite', 'SoftwareApplication'])
    assert 'softwareVersion' not in app, 'The site is not rebuilt for each app release, so a version would go stale'
    assert len(page.find('meta', property='og:locale:alternate')) == len(languages) - 1
    assert app['offers']['price'] == '12.99' and app['offers']['priceCurrency'] == 'USD'
    # Buying goes through this language's /buy/ page; trying goes through its /download/ page.
    # Both carry an incoming ?ref= (site.js); crawlers are asked not to follow the buy link.
    assert app['offers']['url'] == product_checkout and app['downloadUrl'] == dmg
    [buy] = page.find('a', href=parsed_base.path + prefix + 'buy/')
    assert buy.get('rel') == 'nofollow' and 'data-carry' in buy
    downloads = page.find('a', href=parsed_base.path + prefix + 'download/')
    assert len(downloads) == 3 and all('data-carry' in link for link in downloads)
    updates = 'https://github.com/ethznn/sideby/releases'
    assert len([a for a in page.find('a') if a.get('href') == updates]) == 1, 'The footer links the release notes once'
    assert not [a for a in page.find('a') if a.get('href') != updates and urlparse(a.get('href', '')).netloc in ['checkout.dodopayments.com', 'github.com']], 'Home pages link to /buy/ and /download/'
    assert page.find('details', id='privacy')
    assert page.find('p', **{'class': 'availability'})
    assert app_simplified_chinese[language] in text, 'List Simplified Chinese among the app languages'
    visible = ''.join(page.text)
    assert all(name in visible for name in control_lists[language]), 'Name the control list macOS 27 shows'
    assert visible.count(control_lists[language][1]) >= 2, 'The setup step and the permissions answer name the macOS 27.3 list'
    # One answer that stands on its own says what Sideby is, what it needs, its price and where to get it.
    first = text.split('<div class="faq-list">')[1].split('</details>')[0]
    assert all(fact in first for fact in ['Sideby for Mac', 'A GROVE', 'Apple', 'macOS 14', 'US$12.99', 'sidebymac.app', not_open_source[language]]), 'The first question describes Sideby in full'
    # The purchase block says where the release was tested; only the supported-Macs answer says
    # it has not been run on Sonoma 14.
    assert visible.count('Sonoma 14') == 1, 'Only the supported-Macs answer mentions Sonoma 14'
    [availability] = [chunk for chunk in text.split('<p class="availability">')[1:2]]
    assert 'Sonoma' not in availability.split('</p>')[0] and '27.3' in availability.split('</p>')[0]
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
    assert len([item for item in page.find('details') if item.get('class') != 'languages']) == 15, 'Seven product FAQs, six purchase FAQs and two editor disclosures'
    assert page.find('section', id='purchase-questions')
    # Search results cut long titles: what the app does comes first, the name last.
    title = text.split('<title>')[1].split('</title>')[0]
    assert title.endswith('— Sideby') and 'Mac' in title and len(title) <= 65
    assert 50 < len(page.find('meta', name='description')[0]['content']) <= 160
    assert page.find('p', **{'class': 'buy-note'}), 'Say what the buy button opens'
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
    assert 'buymeacoffee' not in text, 'A paid app does not ask for donations'
    assert page.find('section', id='pricing')
    assert 'US$12.99' in text
    assert page.find('a', href='mailto:support@sidebymac.app')
    for slug in policy_slugs:
        assert page.find('a', href=parsed_base.path + prefix + slug + '/')
    for slug in guides.get(language, []):
        assert len(page.find('a', href=parsed_base.path + prefix + 'guides/' + slug + '/')) == 2, 'The questions and the footer link the guides in this language'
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
    check_resources(page)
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
        for guide in guides[language]:
            assert page.find('a', href=parsed_base.path + prefix + 'guides/' + guide + '/'), 'The footer links the guides in this language'
        if slug == 'support':
            visible = ''.join(page.text)
            assert all(name in visible for name in control_lists[language]), 'Installation help names the control list macOS 27 shows'
        assert not any('/releases' in a.get('href','') or urlparse(a.get('href','')).path.lower().endswith(('.dmg','.pkg','.zip')) for a in page.find('a'))
        print(f'PASS {language}/{slug}: readable policy, canonical, language switching, navigation and support')
# Download, checkout and thank-you pages: one per language, never indexed.
for language, prefix in prefixes.items():
    for slug in utility_slugs:
        text = (root / prefix / slug / 'index.html').read_text(); page = Page(text)
        visible = ''.join(page.text)
        assert page.find('html', lang=language)
        robots = 'noindex, nofollow' if slug == 'buy' else 'noindex'
        assert page.find('meta', name='robots', content=robots), f'{prefix}{slug}/ stays out of search'
        assert not page.find('link', rel='canonical') and not page.find('link', rel='alternate')
        scripts = [tag.get('src') for tag in page.find('script')]
        assert f'{parsed_base.path}assets/site.js?v={script_version}' in scripts and analytics_script in scripts, 'Count visits by path'
        assert page.find('main', **{'class': 'page wrap'}) and page.find('a', href='mailto:support@sidebymac.app')
        for destination in policy_slugs:
            assert page.find('a', href=parsed_base.path + prefix + destination + '/')
        assert '${' not in text and '/Users/' not in text and '127.0.0.1' not in text
        check_english_links(page, language)
        check_resources(page)
        if slug == 'download':
            # A Mac starts the download; anything else is offered the link to send to a Mac.
            assert len(page.find('h1')) == 1
            [button] = page.find('a', id='dmg', href=dmg)
            assert page.find('div', id='get') and 'hidden' in page.find('div', id='elsewhere')[0]
            [send] = page.find('button', id='send')
            assert send['data-url'] == base + prefix + 'download/' and send['data-subject']
            assert page.find('p', id='get-status')[0]['data-started']
            assert len(page.find('li')) >= 3, 'Three install steps'
            assert all(name in visible for name in control_lists[language]), 'Explain the macOS 27 lists before the warning appears'
            assert page.find('h2', id='try-title') and visible.count('⌥⇧Space') >= 2, 'Say what to try first after installing'
            assert 'Apple' in visible.split('macOS 27.3')[1][:140], 'Say the app is notarized beside the requirements'
            [buy] = page.find('a', href=parsed_base.path + prefix + 'buy/')
            assert buy.get('rel') == 'nofollow' and 'data-carry' in buy
            assert page.find('a', href=parsed_base.path + prefix + 'support/#installation')
        elif slug == 'buy':
            [checkout] = page.find('a', id='checkout')
            assert checkout['href'] == checkout_link(language) and checkout.get('rel') == 'nofollow'
            assert '&amp;singlePage=true&amp;showDiscounts=false&amp;metadata_source=' in text, 'Escape ampersands in the buy link'
            assert page.find('a', href=parsed_base.path + prefix), 'Offer a way back'
        else:
            # Dodo puts the buyer's email and license key in this address. The head drops them before
            # anything else runs, and no request from the page sends the address on.
            head = text.split('</head>')[0]
            assert '<meta name="referrer" content="no-referrer">' in head
            assert head.index('history.replaceState') < head.index('assets/site.js'), 'Clear the address before other scripts'
            assert analytics_script not in head
            assert len(page.find('h1')) == 2 and 'hidden' in page.find('div', id='unpaid')[0] and 'hidden' not in page.find('div', id='paid')[0]
            assert page.find('a', href=parsed_base.path + prefix + 'download/')
            assert page.find('a', href=parsed_base.path + prefix + 'support/#license')
            [retry] = page.find('a', href=parsed_base.path + prefix + 'buy/')
            assert retry.get('rel') == 'nofollow'
        print(f'PASS {language}/{slug}: noindex, analytics path, links and behaviour hooks')
# Guides: indexed, English-first, every source cited and every claim's source listed.
en_og = 'assets/sideby-og-en.png'
for language in languages:
    for slug in guides.get(language, []):
        path = prefixes[language] + 'guides/' + slug + '/'
        text = (root / path / 'index.html').read_text(); page = Page(text)
        visible = ''.join(page.text)
        assert page.find('html', lang=language) and len(page.find('h1')) == 1
        assert page.find('link', rel='canonical', href=base + path)
        translated = [code for code in languages if slug in guides.get(code, [])]
        expected_links = [(code, base + prefixes[code] + 'guides/' + slug + '/') for code in translated] + [('x-default', base + 'guides/' + slug + '/')]
        assert [(tag['hreflang'], tag['href']) for tag in page.find('link', rel='alternate')] == (expected_links if len(translated) > 1 else []), 'A guide lists its translations'
        assert not page.find('meta', name='robots') and 'noindex' not in text.lower()
        title = text.split('<title>')[1].split('</title>')[0]
        assert 'Mac' in title and 'Sideby' in title and len(title) <= 65
        description = page.find('meta', name='description')[0]['content']
        assert 50 < len(description) <= 160
        og_name = f'assets/sideby-og-{language.lower()}.png'
        og_image = base + og_name + '?v=' + hashlib.sha256((root / og_name).read_bytes()).hexdigest()[:12]
        assert page.find('meta', property='og:type', content='article') and page.find('meta', property='og:url', content=base + path)
        assert page.find('meta', property='og:image', content=og_image) and page.find('meta', name='twitter:image', content=og_image)
        assert [tag['src'] for tag in page.find('script') if urlparse(tag.get('src', '')).netloc] == [analytics_script]
        assert page.find('script', src=f'{parsed_base.path}assets/site.js?v={script_version}')
        assert page.find('meta', name='color-scheme', content='light')
        data = json.loads(page.json_text)
        [article] = [item for item in data['@graph'] if item['@type'] == 'Article']
        [faq] = [item for item in data['@graph'] if item['@type'] == 'FAQPage']
        assert article['inLanguage'] == language and article['mainEntityOfPage'] == base + path
        assert article['datePublished'] <= article['dateModified']
        assert article['publisher']['name'] == 'A GROVE' and article['publisher']['name'] in visible
        [trail] = [item['itemListElement'] for item in data['@graph'] if item['@type'] == 'BreadcrumbList']
        [eyebrow] = [chunk.split('</p>')[0] for chunk in text.split('<p class="eyebrow">')[1:]]
        assert f'href="{urlparse(trail[0]["item"]).path}"' in eyebrow and trail[0]['item'] == base + prefixes[language], 'The breadcrumb is visible above the heading'
        assert [item['position'] for item in trail] == [1, 2] and trail[1]['name'] == article['headline']
        questions = text.split('<section id="questions">')[1].split('</section>')[0]
        assert len(faq['mainEntity']) == questions.count('<h3>') >= 3, 'Structured questions match the visible ones'
        assert all('[^' not in item['acceptedAnswer']['text'] and '**' not in item['acceptedAnswer']['text'] for item in faq['mainEntity'])
        sources = [a for a in page.tags if a[0] == 'li' and a[1].get('id', '').startswith('source-')]
        assert sources, 'A guide lists its sources'
        for number in range(1, len(sources) + 1):
            assert page.find('a', href=f'#source-{number}'), f'Source {number} is cited in the text'
        assert '[^' not in visible and '**' not in visible, 'Guide markup is rendered'
        assert all(name in visible for name in control_lists[language]), 'Name the control list macOS 27 shows'
        assert all(phrase not in visible.lower() for phrase in ['both screens', 'both displays', 'three displays', 'three screens', 'only app'])
        # macOS may have other ways to switch every display at once, so a guide never calls one the only way.
        assert all(phrase not in visible.lower() for phrase in ['only built-in', '유일한', '唯一', 'única forma', 'einzige weg', 'seule solution', 'unica soluzione'])
        assert all(fact in visible for fact in ['Apple', 'macOS 14', 'US$12.99']), 'A guide says what Sideby needs and costs'
        downloads = page.find('a', href=parsed_base.path + prefixes[language] + 'download/')
        assert len(downloads) == 2 and all('data-carry' in link for link in downloads), 'Try the app through /download/'
        assert not [a for a in page.find('a') if urlparse(a.get('href', '')).netloc in ['checkout.dodopayments.com']
                    or a.get('href', '').endswith('.dmg')], 'Guides link to /download/, not to checkout or the DMG'
        assert page.find('a', href='mailto:support@sidebymac.app')
        for destination in policy_slugs:
            assert page.find('a', href=parsed_base.path + prefixes[language] + destination + '/')
        for other in guides[language]:
            links = page.find('a', href=parsed_base.path + prefixes[language] + 'guides/' + other + '/')
            assert len(links) == (1 if other == slug else 2), 'The article and the footer link the other guides in this language'
        assert '${' not in text and '/Users/' not in text and '127.0.0.1' not in text
        check_resources(page)
        print(f'PASS {path}: indexed guide, sources, structured questions, links')
for path in root.rglob('*.html'):
    text = path.read_text()
    # Not verified on a Mac: never say Screen Switching access is picked up after Touch ID.
    assert 'Touch ID' not in text, f'{path.relative_to(root)} mentions Touch ID'
    # Channel codes stay off the page: no sale banner and no code in any static link.
    assert 'discountCode' not in text and '9.74' not in text, f'{path.relative_to(root)} shows a discount'
sitemap = '{http://www.sitemaps.org/schemas/sitemap/0.9}'
entries = [(node.findtext(sitemap + 'loc'), node.findtext(sitemap + 'lastmod')) for node in ET.parse(root / 'sitemap.xml').getroot()]
urls = [url for url, _ in entries]
assert urls == [base + prefix for prefix in prefixes.values()] + [base + prefix + slug + '/' for prefix in prefixes.values() for slug in policy_slugs] + [base + path for path in guide_paths]
# Google only trusts lastmod while it matches reality: each date belongs to the content now on the page.
dates = json.loads(LEDGER.read_text())
assert list(dates) == ['/' + url[len(base):] for url in urls], 'site/lastmod.json lists the sitemap pages: run build_site.py --stamp'
for url, lastmod in entries:
    path = url[len(base):]
    date, content = dates['/' + path]
    assert fingerprint((root / path / 'index.html').read_text(), base) == content, f'/{path} changed without a new date: run build_site.py --stamp'
    assert lastmod == date, f'Rebuild the site: the sitemap has an old date for /{path}'
    assert datetime.strptime(date + '+0000', '%Y-%m-%dT%H:%M:%SZ%z') <= datetime.now(timezone.utc) + timedelta(minutes=5), f'/{path} is dated in the future'
assert re.fullmatch('[0-9a-f]{32}', indexnow_key) and (root / f'{indexnow_key}.txt').read_text() == indexnow_key, 'IndexNow reads the key from a file named after it'
assert (root / 'robots.txt').read_text().splitlines() == ['User-agent: *', 'Allow: /', '', f'Sitemap: {base}sitemap.xml']
assert Page((root / '404.html').read_text()).find('meta', name='robots', content='noindex')
for path in root.rglob('*'):
    if path.suffix in ['.html', '.xml', '.txt']:
        text = path.read_text()
        for code, locale in unpublished.items():
            assert code.lower() not in text.lower() and locale not in text, f'{path.relative_to(root)} names unpublished {code}'
print(f'PASS robots, sitemap and deployment allowlist: {len(actual)} public files; no app bundles or local production files')
