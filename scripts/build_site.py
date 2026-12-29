#!/usr/bin/env python3
"""Build the Sideby project site from explicit public inputs; no packages required."""
import argparse
import hashlib
import html
import json
import re
import shutil
import subprocess
from datetime import datetime, timezone
from functools import lru_cache
from pathlib import Path
from string import Template
from urllib.parse import urlencode, urlparse
from page_dates import LEDGER, fingerprint, write_ledger

ROOT = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser()
parser.add_argument('--output', type=Path, default=ROOT / '.build/website/sideby')
parser.add_argument('--base-url', default='https://sidebymac.app/')
parser.add_argument('--stamp', nargs='?', const='origin/main', metavar='REF',
                    help='date every page that differs from the live site (REF, by default origin/main) as changed now')
args = parser.parse_args()
base = args.base_url.rstrip('/') + '/'
parsed = urlparse(base)
if parsed.scheme != 'https' or not parsed.netloc or parsed.query or parsed.fragment:
    parser.error('--base-url must be an HTTPS site URL without a query or fragment')
output = args.output.resolve()
output.mkdir(parents=True, exist_ok=True)
assets = output / 'assets'
assets.mkdir(exist_ok=True)
template = Template((ROOT / 'site/template.html').read_text())
esc = html.escape
repo = 'https://github.com/ethznn/sideby'
checkout_url = 'https://checkout.dodopayments.com/buy/pdt_0NsE1BI1QjY6sK2EF51FN?quantity=1'
dmg_url = 'https://github.com/ethznn/sideby/releases/latest/download/Sideby.dmg'
def checkout_link(language):
    # One page with express pay and no coupon box. The source and language show which page started
    # each checkout, and Dodo sends the buyer to that language's thank-you page afterwards. The /buy/
    # page adds a channel's ref and discount code in the browser; this is the link without them.
    query = urlencode({'metadata_source': 'site-' + language.lower(), 'metadata_lang': language,
                       'redirect_url': base + locale_path(language) + 'thanks/'})
    return f'{checkout_url}&singlePage=true&showDiscounts=false&{query}'
script_version = hashlib.sha256((ROOT / 'site/site.js').read_bytes()).hexdigest()[:12]
style_version = hashlib.sha256((ROOT / 'site/style.css').read_bytes()).hexdigest()[:12]
screenshots = ['gallery', 'editor', 'spaces']
# Languages written without spaces join the two halves of a heading directly.
unspaced = {'ja', 'zh-Hant', 'zh-Hans'}
download_icon = ('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" '
                 'stroke-linejoin="round" aria-hidden="true"><path d="M12 4v12M6 11l6 6 6-6M5 20h14"/></svg>')
way_icons = [
    '<svg viewBox="0 0 150 70" fill="none" stroke="#141414" stroke-width="2" stroke-linejoin="round" aria-hidden="true"><rect x="4" y="22" width="38" height="24" rx="3" fill="#f5f5f7"/><rect x="48" y="12" width="62" height="34" rx="3" fill="#f5f5f7"/><rect x="116" y="4" width="28" height="42" rx="3" stroke-dasharray="4 4"/><path d="M14 60h122M126 55l10 5-10 5M24 55l-10 5 10 5" stroke-linecap="round"/></svg>',
    '<svg viewBox="0 0 150 70" fill="none" stroke="#141414" stroke-width="2" stroke-linejoin="round" aria-hidden="true"><rect x="4" y="4" width="142" height="54" rx="3" fill="#f5f5f7"/><rect x="12" y="12" width="66" height="38" rx="2" fill="#fff"/><rect x="84" y="12" width="54" height="22" rx="2" fill="#fff"/><rect x="84" y="38" width="54" height="12" rx="2" fill="#fbf0bd"/><path d="M60 66h30M84 63l6 3-6 3" stroke-linecap="round"/></svg>',
]
detail_icons = [
    '<rect x="2" y="6" width="20" height="12" rx="2"/><path d="M6 10h.01M10 10h.01M14 10h.01M18 10h.01M7 14h10"/>',
    '<path d="M12 3l9 5-9 5-9-5z"/><path d="M3 12.5l9 5 9-5M3 17l9 5 9-5"/>',
    '<rect x="3" y="4" width="18" height="16" rx="2"/><path d="M3 9h18M9 15l2 2 4-4"/>',
    '<path d="M12 3l7 3v5c0 4.5-3 8-7 10-4-2-7-5.5-7-10V6z"/><path d="M9 12l2 2 4-4"/>',
]
shortcut_keys = '<kbd>⌥</kbd><kbd>⇧</kbd><kbd>Space</kbd>'
# Download, checkout and thank-you pages: one per language, kept out of search and the sitemap.
utility_pages = ['download', 'buy', 'thanks']

@lru_cache(maxsize=None)
def media(name, extension):
    source = ROOT / 'docs' / ('videos' if extension == 'mp4' else 'images') / f'sideby-{name}.{extension}'
    version = hashlib.sha256(source.read_bytes()).hexdigest()[:12]
    shutil.copyfile(source, assets / source.name)
    return version

# Tags match the app's language tags. Paths stay lowercase for shareable URLs.
languages = {
    'en': ('English', 'en_US'),
    'ko': ('한국어', 'ko_KR'),
    'ja': ('日本語', 'ja_JP'),
    'zh-Hant': ('繁體中文', 'zh_TW'),
    'es-419': ('Español (Latinoamérica)', 'es_LA'),
    'pt-BR': ('Português (Brasil)', 'pt_BR'),
    'de': ('Deutsch', 'de_DE'),
    'fr': ('Français', 'fr_FR'),
    'it': ('Italiano', 'it_IT'),
}
# Translated in site/content and site/policies but not published yet. Moving an entry into
# `languages` here and in check_site.py builds its pages, links and redirect again.
unpublished = {
    'zh-Hans': ('简体中文', 'zh_CN'),
}

def locale_path(code):
    return '' if code == 'en' else code.lower() + '/'

def guides(code):
    # Guides answer one search question each. They are written in English first; a translation goes
    # in site/guides/<language>/ under the same name. Each one is indexed and listed in the sitemap.
    folder = ROOT / 'site/guides' / code
    return [(locale_path(code) + 'guides/' + source.stem + '/', json.loads(source.read_text()))
            for source in sorted(folder.glob('*.json'))] if folder.is_dir() else []

def guide_links(code, current=None):
    return ''.join(f'<a href="{parsed.path}{path}"' + (' aria-current="page"' if path == current else '') + f'>{esc(guide["link_label"])}</a>'
                   for path, guide in guides(code))

def guide_alternates(slug):
    # A guide lists its translations; x-default is the English original.
    codes = [code for code in languages if (ROOT / f'site/guides/{code}/{slug}.json').is_file()]
    links = [(code, locale_path(code)) for code in codes] + ([('x-default', '')] if len(codes) > 1 else [])
    return '\n'.join(f'<link rel="alternate" hreflang="{code}" href="{esc(base + prefix)}guides/{slug}/">'
                     for code, prefix in links if len(codes) > 1)

def alternates(suffix=''):
    return '\n'.join(
        f'<link rel="alternate" hreflang="{code}" href="{esc(base + prefix + suffix)}">'
        for code, prefix in [(code, locale_path(code)) for code in languages] + [('x-default', '')])

def language_picker(language, label, suffix=''):
    links = []
    for code, (name, _) in languages.items():
        href = parsed.path + locale_path(code) + suffix
        if code == 'en':
            # English pages follow the visitor's language; this keeps the choice without storage.
            href += '?lang=en'
        selected = ' aria-current="page"' if code == language else ''
        links.append(f'<a href="{esc(href)}" lang="{code}" hreflang="{code}"{selected}>{esc(name)}</a>')
    full_name = languages[language][0]
    short_name = full_name.split(' (')[0]
    globe = ('<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
             'stroke-width="1.6" aria-hidden="true"><circle cx="12" cy="12" r="9"/>'
             '<ellipse cx="12" cy="12" rx="4" ry="9"/><path d="M3 12h18"/></svg>')
    return (f'<details class="languages"><summary aria-label="{esc(label)} · {esc(full_name)}">{globe}<span>{esc(short_name)}</span></summary>'
            f'<div class="language-options">{"".join(links)}</div></details>')

publisher = {'@type': 'Organization', '@id': base + '#publisher', 'name': 'A GROVE'}
for language in languages:
    content = json.loads((ROOT / f'site/content/{language}.json').read_text())
    path = locale_path(language)
    media_lang = 'ko' if language == 'ko' else 'en'
    canonical = base + path
    values = {k: esc(v, quote=True) for k, v in content.items() if isinstance(v, str)}
    values.update(base_url=base, base_path=parsed.path, canonical=canonical, script_version=script_version, style_version=style_version,
                  home_path=parsed.path + path, repo_url=repo,
                  download_url=parsed.path + path + 'download/', buy_url=parsed.path + path + 'buy/',
                  docs_url='#how',
                  privacy_url=parsed.path + path + 'privacy/',
                  terms_url=parsed.path + path + 'terms/', refunds_url=parsed.path + path + 'refunds/',
                  support_url=parsed.path + path + 'support/',
                  media_lang=media_lang, og_locale=languages[language][1], alternates=alternates(),
                  og_alternates='\n'.join(f'<meta property="og:locale:alternate" content="{locale}">'
                                          for code, (_, locale) in languages.items() if code != language),
                  language_picker=language_picker(language, content['language_label']),
                  guide_links=guide_links(language))
    for stem in screenshots:
        values[f'{stem}_image_version'] = media(f'{stem}-{media_lang}', 'png')
    for extension in ['png', 'mp4']:
        values[f'switch_{extension}_version'] = media(f'switch-{media_lang}', extension)
    values['icon_version'] = media('icon', 'png')
    # The link preview: product name, one line and the gallery, drawn for each language.
    og_name = 'og-' + language.lower()
    values['og_image'] = f'{base}assets/sideby-{og_name}.png?v={media(og_name, "png")}'
    values['download_icon'] = download_icon
    values['review_demo_link'] = ''
    if 'review_demo_label' in content:
        version = media(f'review-demo-{language}', 'mp4')
        href = f'{parsed.path}assets/sideby-review-demo-{language}.mp4?v={version}'
        values['review_demo_link'] = f'<a href="{href}">{esc(content["review_demo_label"])} ↗</a>'
    joiner = '' if language in unspaced else ' '
    def heading(parts):
        return joiner.join(f'<span>{esc(part)}</span>' for part in parts)
    values['hero_title'] = heading([content['hero_1'], content['hero_2']])
    for key in ['film_title', 'ways_title', 'details_title', 'compare_title']:
        values[key] = heading(content[key])
    values['hero_fact_items'] = ''.join(f'<li>{esc(text)}</li>' for text in content['hero_facts'] + [content['requirements']])
    stage = content['stage']
    for key in ['setup_label', 'multi', 'single', 'workspaces_label', 'hint', 'wide']:
        values[f'stage_{key}'] = esc(stage[key], quote=True)
    values['stage_json'] = json.dumps({key: stage[key] for key in ['names', 'save', 'windows', 'live_multi', 'live_single']},
                                      ensure_ascii=False).replace('<', '\\u003c')
    values['way_items'] = ''.join(f'<div>{icon}<h3>{esc(title)}</h3><p>{esc(text)}</p></div>'
                                  for icon, (title, text) in zip(way_icons, content['ways'], strict=True))
    detail_items = []
    for index, (icon, (title, text)) in enumerate(zip(detail_icons, content['details'], strict=True)):
        keys = f'<div class="keys">{shortcut_keys}<span class="keynote">{esc(content["shortcut_note"])}</span></div>' if index == 0 else ''
        detail_items.append('<li><span class="ic"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" '
                            f'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{icon}</svg></span>'
                            f'<div><h3>{esc(title)}</h3><p>{esc(text)}</p>{keys}</div></li>')
    values['detail_items'] = ''.join(detail_items)
    values['compare_feature'], values['compare_macos'], values['compare_sideby'] = (esc(text) for text in content['compare_head'])
    values['compare_row_items'] = ''.join(
        f'<tr><td>{esc(feature)}</td><td class="os" data-l="macOS">{esc(macos)}</td><td class="sb" data-l="Sideby">{esc(sideby)}</td></tr>'
        for feature, macos, sideby in content['compare_rows'])
    values['pricing_fact_items'] = ''.join(f'<div><dt>{esc(title)}</dt><dd>{esc(text)}</dd></div>' for title, text in content['pricing_facts'])
    values['step_items'] = ''.join(f'<li><h3>{esc(title)}</h3><p>{esc(text)}</p></li>' for title, text in content['steps'])
    def answer(text):
        # An answer is one paragraph or a list of paragraphs.
        return ''.join(f'<p>{esc(paragraph)}</p>' for paragraph in ([text] if isinstance(text, str) else text))
    faq_items = []
    for index, (title, text) in enumerate(content['faqs']):
        attributes = ' id="privacy"' if index == len(content['faqs']) - 1 else ''
        faq_items.append(f'<details{attributes}><summary>{esc(title)}</summary>{answer(text)}</details>')
    values['faq_items'] = ''.join(faq_items)
    values['purchase_faq_items'] = ''.join(
        f'<details><summary>{esc(title)}</summary>{answer(text)}</details>'
        for title, text in content['purchase_faqs'])
    # Only what the page shows. No version (the site is not rebuilt for each app release), no ratings.
    graph = {'@context': 'https://schema.org', '@graph': [
        {**publisher, 'address': {'@type': 'PostalAddress', 'addressCountry': 'KR'},
         'contactPoint': {'@type': 'ContactPoint', 'contactType': 'customer support', 'email': 'support@sidebymac.app'}},
        {'@type': 'WebSite', '@id': base + '#website', 'name': 'Sideby', 'alternateName': 'Sideby for Mac', 'url': base, 'inLanguage': list(languages),
         'publisher': {'@id': publisher['@id']}},
        {'@type': 'WebPage', '@id': canonical, 'url': canonical, 'name': content['title'],
         'description': content['description'], 'inLanguage': language, 'isPartOf': {'@id': base + '#website'},
         'about': {'@id': base + '#app'}},
        {'@type': 'SoftwareApplication', '@id': base + '#app', 'name': 'Sideby', 'alternateName': 'Sideby for Mac',
         'url': base, 'description': content['description'], 'operatingSystem': 'macOS 14 or later',
         'applicationCategory': 'UtilitiesApplication', 'processorRequirements': 'Apple silicon',
         'downloadUrl': dmg_url, 'publisher': {'@id': publisher['@id']},
         'image': f'{base}assets/sideby-icon.png?v={values["icon_version"]}',
         'screenshot': [f'{base}assets/sideby-{stem}-{media_lang}.png?v={values[f"{stem}_image_version"]}' for stem in screenshots],
         'inLanguage': list(languages),
         'offers': {'@type': 'Offer', 'price': '12.99', 'priceCurrency': 'USD', 'url': checkout_url}}
    ]}
    values['structured_data'] = json.dumps(graph, ensure_ascii=False).replace('<', '\\u003c')
    target = output / path
    target.mkdir(parents=True, exist_ok=True)
    (target / 'index.html').write_text(template.substitute(values))
policy_template = Template((ROOT / 'site/policy.html').read_text())
def translation_note(policies, slug):
    # Some translated policies say up front that the English text governs. The link opts out of
    # language detection so the English page does not send the reader back here.
    if 'translation_note' not in policies:
        return ''
    return (f'<p class="policy-translation">{esc(policies["translation_note"])} '
            f'<a href="{parsed.path}{slug}/?lang=en" hreflang="en">{esc(policies["translation_link"])}</a></p>')
project_prefix = '/sideby/'
site_paths = [locale_path(code) for code in languages]
for language in languages:
    content = json.loads((ROOT / f'site/content/{language}.json').read_text())
    policies = json.loads((ROOT / f'site/policies/{language}.json').read_text())
    prefix = locale_path(language)
    for slug, policy in policies['pages'].items():
        path = prefix + slug + '/'
        site_paths.append(path)
        links = ''.join(f'<a href="{parsed.path}{prefix}{key}/"' + (' aria-current="page"' if key == slug else '') + f'>{esc(value["title"])}</a>' for key, value in policies['pages'].items())
        sections = []
        for section in policy['sections']:
            body = ''.join(f'<p>{esc(paragraph)}</p>' for paragraph in section['paragraphs'])
            body += ''.join(f'<p><a href="{esc(href.replace(project_prefix, parsed.path, 1) if href.startswith(project_prefix) else href, quote=True)}">{esc(label)} ↗</a></p>' for label, href in section.get('links', []))
            section_id = f' id="{esc(section["id"], quote=True)}"' if 'id' in section else ''
            sections.append(f'<section{section_id}><h2>{esc(section["title"])}</h2>{body}</section>')
        values = dict(lang=language, title=esc(policy['title']), description=esc(policy['summary'], quote=True),
                      canonical=base + path, alternates=alternates(slug + '/'),
                      language_picker=language_picker(language, content["language_label"], slug + "/"),
                      base_path=parsed.path, home_path=parsed.path + prefix, style_version=style_version, script_version=script_version,
                      icon_version=media('icon', 'png'), skip=esc(content['skip']), language_label=esc(content['language_label']),
                      nav_pricing=esc(content['nav_pricing']), legal_nav=esc(content['legal_nav']),
                      policy_links=links + guide_links(language), summary=esc(policy['summary']), sections=''.join(sections),
                      translation_note=translation_note(policies, slug),
                      notice=esc(policies['notice']), updated=esc(policies['updated']),
                      publisher=esc(content['publisher']), contact_label=esc(content['contact_label']))
        target = output / path
        target.mkdir(parents=True, exist_ok=True)
        (target / 'index.html').write_text(policy_template.substitute(values))
page_template = Template((ROOT / 'site/page.html').read_text())
# Dodo returns buyers to the thank-you page with the payment status, their email and license key in
# the query. This runs before any other script, keeps only the status and clears the address.
thanks_head = ('<meta name="referrer" content="no-referrer">\n<script>(function(){var q=new URLSearchParams(location.search);'
               "document.documentElement.dataset.payment=q.get('status')||'';"
               "if(location.search)history.replaceState(null,'',location.pathname+location.hash)})();</script>")
def steps_list(steps):
    return ''.join(f'<li><h3>{esc(title)}</h3><p>{esc(text)}</p></li>' for title, text in steps)
def paragraphs(texts):
    return ''.join(f'<p>{esc(text)}</p>' for text in texts)
for language in languages:
    content = json.loads((ROOT / f'site/content/{language}.json').read_text())
    policies = json.loads((ROOT / f'site/policies/{language}.json').read_text())
    prefix = locale_path(language)
    home = parsed.path + prefix
    support = home + 'support/'
    download_path, buy_path = home + 'download/', home + 'buy/'
    links = ''.join(f'<a href="{home}{key}/">{esc(value["title"])}</a>' for key, value in policies['pages'].items())
    d, b, t = content['download_page'], content['buy_page'], content['thanks_page']
    bodies = {
        # Macs start the download; other devices are offered the link to send to a Mac instead.
        'download': (
            f'<h1>{esc(d["heading"])}</h1><p class="page-lede">{esc(d["summary"])}</p>'
            f'<div class="get" id="get"><p id="get-status" data-started="{esc(d["started"], quote=True)}">{esc(d["manual"])}</p>'
            f'<a class="btn primary" id="dmg" href="{dmg_url}">{download_icon}{esc(d["button"])}</a></div>'
            f'<div class="get" id="elsewhere" hidden><h2>{esc(d["other_title"])}</h2><p>{esc(d["other_text"])}</p>'
            f'<div class="ctas"><button class="btn primary" type="button" id="send" data-url="{esc(base + prefix + "download/", quote=True)}" '
            f'data-subject="{esc(d["send_subject"], quote=True)}">{esc(d["send"])}</button></div>'
            f'<p class="price-links"><a href="{dmg_url}">{esc(d["anyway"])}</a></p></div>'
            f'<ol class="steps">{steps_list(d["steps"])}</ol>'
            f'<section class="page-note" aria-labelledby="warning-title"><h2 id="warning-title">{esc(d["warning_title"])}</h2>{paragraphs(d["warning"])}</section>'
            f'<section class="page-next" aria-labelledby="try-title"><h2 id="try-title">{esc(d["try_title"])}</h2><p>{esc(d["try_text"])}</p></section>'
            f'<section class="page-next" aria-labelledby="next-title"><h2 id="next-title">{esc(d["buy_title"])}</h2><p>{esc(d["buy_text"])}</p>'
            f'<div class="ctas"><a class="btn ghost" href="{buy_path}" rel="nofollow" data-carry>{esc(content["buy_button"])}</a></div>'
            f'<p class="price-links"><a href="{support}#installation">{esc(content["install_help"])}</a>'
            f'<a href="mailto:support@sidebymac.app">{esc(content["contact_label"])}</a></p></section>'),
        # site.js adds the visitor's ref and discount code, then opens checkout.
        'buy': (
            f'<h1>{esc(b["heading"])}</h1><p class="page-lede">{esc(b["text"])}</p>'
            f'<div class="ctas"><a class="btn primary" id="checkout" href="{esc(checkout_link(language), quote=True)}" rel="nofollow">{esc(b["button"])}</a></div>'
            f'<p class="price-links"><a href="{home}">{esc(b["back"])}</a></p>'),
        'thanks': (
            f'<div id="paid"><h1>{esc(t["heading"])}</h1><p class="page-lede">{esc(t["lede"])}</p>'
            f'<ol class="steps">{steps_list(t["steps"])}</ol>'
            f'<section class="page-next" aria-labelledby="install-title"><h2 id="install-title">{esc(t["install_title"])}</h2><p>{esc(t["install_text"])}</p>'
            f'<div class="ctas"><a class="btn primary" href="{download_path}">{download_icon}{esc(t["install_button"])}</a></div></section>'
            f'<section class="page-note" aria-labelledby="lost-title"><h2 id="lost-title">{esc(t["lost_title"])}</h2><p>{esc(t["lost_text"])}</p>'
            f'<p class="price-links"><a href="{support}#license">{esc(content["license_help"])}</a>'
            f'<a href="mailto:support@sidebymac.app?subject=Sideby%20license">{esc(content["contact_label"])}</a></p></section></div>'
            f'<div id="unpaid" hidden><h1>{esc(t["failed_title"])}</h1><p class="page-lede">{esc(t["failed_text"])}</p>'
            f'<div class="ctas"><a class="btn primary" href="{buy_path}" rel="nofollow">{esc(t["retry"])}</a></div></div>'),
    }
    copy = {'download': d, 'buy': b, 'thanks': t}
    for slug in utility_pages:
        title = copy[slug]['title']
        values = dict(lang=language, page=slug, robots='noindex, nofollow' if slug == 'buy' else 'noindex',
                      head_extra=thanks_head if slug == 'thanks' else '',
                      title=esc(title if 'Sideby' in title else f'{title} — Sideby'),
                      description=esc(copy[slug].get('description', copy[slug]['heading']), quote=True),
                      base_path=parsed.path, home_path=home, style_version=style_version, script_version=script_version,
                      icon_version=media('icon', 'png'), skip=esc(content['skip']), nav_pricing=esc(content['nav_pricing']),
                      legal_nav=esc(content['legal_nav']), policy_links=links, publisher=esc(content['publisher']), body=bodies[slug])
        target = output / prefix / slug
        target.mkdir(parents=True, exist_ok=True)
        (target / 'index.html').write_text(page_template.substitute(values))
guide_template = Template((ROOT / 'site/guide.html').read_text())
def inline(text):
    # Guide text is escaped, then may use **bold** and [^n] for numbered source n.
    text = esc(text, quote=False)
    text = re.sub(r'\[\^(\d+)\]', r'<sup class="ref"><a href="#source-\1" aria-label="Source \1">\1</a></sup>', text)
    # Only sources cited side by side get a comma; CSS alone can't tell them from two with text between.
    text = text.replace('</sup><sup class="ref">', '</sup><sup class="ref next">')
    text = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', text)
    return text
def plain(text):
    return re.sub(r'\[\^\d+\]', '', text).replace('**', '')
def phrases(text):
    # Japanese has no spaces: "|" in a guide heading marks where a line may break.
    parts = text.split('|')
    return esc(text) if len(parts) == 1 else ''.join(f'<span>{esc(part)}</span>' for part in parts)

def guide_block(block):
    if isinstance(block, str):
        return f'<p>{inline(block)}</p>'
    if 'list' in block:
        return '<ul>' + ''.join(f'<li>{inline(item)}</li>' for item in block['list']) + '</ul>'
    return '<ol class="guide-steps">' + ''.join(f'<li>{inline(item)}</li>' for item in block['steps']) + '</ol>'
guide_paths = []
for language in languages:
    content = json.loads((ROOT / f'site/content/{language}.json').read_text())
    policies = json.loads((ROOT / f'site/policies/{language}.json').read_text())
    prefix = locale_path(language)
    home = parsed.path + prefix
    for path, guide in guides(language):
        guide_paths.append(path)
        heading_html, guide['heading'] = phrases(guide['heading']), guide['heading'].replace('|', '')
        sections = ''.join(f'<section id="{esc(section["id"], quote=True)}"><h2>{phrases(section["title"])}</h2>'
                           + ''.join(guide_block(block) for block in section['blocks']) + '</section>'
                           for section in guide['sections'])
        cta = guide['cta']
        others = ''.join(f'<li><a href="{parsed.path}{other}">{esc(item["heading"].replace("|", ""))}</a></li>'
                         for other, item in guides(language) if other != path)
        body = (''.join(f'<p class="guide-lede">{inline(text)}</p>' for text in guide['intro']) + sections
                + f'<aside class="guide-cta" aria-labelledby="try-title"><h2 id="try-title">{esc(cta["title"])}</h2><p>{esc(cta["text"])}</p>'
                f'<div class="ctas"><a class="btn primary" href="{home}download/" data-carry>{download_icon}{esc(cta["download"])}</a>'
                f'<a class="btn ghost" href="{home}#pricing">{esc(cta["pricing"])}</a></div></aside>'
                + f'<section id="questions"><h2>{esc(guide["faq_title"])}</h2>'
                + ''.join(f'<h3>{esc(question)}</h3><p>{inline(answer)}</p>' for question, answer in guide['faqs']) + '</section>'
                + (f'<section id="more-guides" class="guide-more"><h2>{esc(content["more_guides"])}</h2><ul>{others}</ul></section>' if others else '')
                + f'<section id="sources" class="guide-sources"><h2>{esc(guide["sources_title"])}</h2><ol>'
                + ''.join(f'<li id="source-{number}">{esc(label)} <a href="{esc(url, quote=True)}">{esc(url)}</a></li>'
                          for number, (label, url) in enumerate(guide['sources'], 1)) + '</ol></section>')
        canonical = base + path
        og_name = 'og-' + language.lower()
        og_image = f'{base}assets/sideby-{og_name}.png?v={media(og_name, "png")}'
        graph = {'@context': 'https://schema.org', '@graph': [
            {'@type': 'Article', '@id': canonical + '#article', 'headline': guide['heading'], 'description': guide['description'],
             'inLanguage': language, 'datePublished': guide['published'], 'dateModified': guide.get('modified', guide['published']),
             'mainEntityOfPage': canonical, 'image': og_image,
             'author': {'@type': 'Organization', 'name': 'Sideby', 'url': base},
             'publisher': publisher, 'about': {'@id': base + '#app', 'name': 'Sideby', 'url': base}},
            # The same trail as the line above the heading.
            {'@type': 'BreadcrumbList', '@id': canonical + '#breadcrumb', 'itemListElement': [
                {'@type': 'ListItem', 'position': 1, 'name': 'Sideby', 'item': base + prefix},
                {'@type': 'ListItem', 'position': 2, 'name': guide['heading']}]},
            {'@type': 'FAQPage', '@id': canonical + '#questions', 'inLanguage': language,
             'mainEntity': [{'@type': 'Question', 'name': question,
                             'acceptedAnswer': {'@type': 'Answer', 'text': plain(answer)}} for question, answer in guide['faqs']]},
        ]}
        values = dict(lang=language, title=esc(guide['title']), heading=esc(guide['heading'], quote=True), heading_html=heading_html,
                      description=esc(guide['description'], quote=True), canonical=canonical,
                      alternates=guide_alternates(path.rstrip('/').rsplit('/', 1)[1]),
                      og_locale=languages[language][1], og_image=og_image, og_alt=esc(content['og_alt'], quote=True),
                      structured_data=json.dumps(graph, ensure_ascii=False).replace('<', '\\u003c'),
                      base_path=parsed.path, home_path=home, download_url=home + 'download/',
                      style_version=style_version, script_version=script_version, icon_version=media('icon', 'png'),
                      skip=esc(content['skip']), nav_pricing=esc(content['nav_pricing']), header_cta=esc(content['header_cta']),
                      eyebrow=esc(guide['eyebrow']), updated=esc(guide['updated']), disclosure=esc(guide['disclosure']),
                      body=body, legal_nav=esc(content['legal_nav']), publisher=esc(content['publisher']),
                      policy_links=''.join(f'<a href="{home}{key}/">{esc(value["title"])}</a>' for key, value in policies['pages'].items())
                      + guide_links(language, path))
        target = output / path
        target.mkdir(parents=True, exist_ok=True)
        (target / 'index.html').write_text(guide_template.substitute(values))
site_paths += guide_paths
for filename in ['style.css', 'site.js']:
    shutil.copyfile(ROOT / 'site' / filename, assets / filename)
(output / '.nojekyll').write_text('')
# Each sitemap date is when that page's own content last changed on the live site.
dates = json.loads(LEDGER.read_text())
content_now = {'/' + path: fingerprint((output / path / 'index.html').read_text(), base) for path in site_paths}
if args.stamp:
    live = json.loads(subprocess.run(['git', 'show', f'{args.stamp}:site/{LEDGER.name}'], cwd=ROOT, check=True, capture_output=True, text=True).stdout)
    now = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    dates = {path: live[path] if live.get(path, [None, None])[1] == content else [now, content] for path, content in content_now.items()}
    write_ledger(dates)
    print(f'Dated {sum(date == now for date, _ in dates.values())} changed pages {now}')
elif stale := [path for path, content in content_now.items() if dates.get(path, [None, None])[1] != content]:
    print(f'{len(stale)} pages changed since site/{LEDGER.name}; run with --stamp before publishing: {" ".join(stale[:5])}')
(output / 'sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + ''.join(
    f'  <url><loc>{esc(base + path)}</loc>' + (f'<lastmod>{dates["/" + path][0]}</lastmod>' if '/' + path in dates else '') + '</url>\n'
    for path in site_paths) + '</urlset>\n')
# IndexNow proves the site is ours by this file, named after the key it holds. The key is public.
indexnow_key = (ROOT / 'site/indexnow-key.txt').read_text()
(output / f'{indexnow_key}.txt').write_text(indexnow_key)
(output / 'robots.txt').write_text(f'User-agent: *\nAllow: /\n\nSitemap: {base}sitemap.xml\n')
(output / '404.html').write_text(f'<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex"><title>Page not found — Sideby</title><h1>Page not found</h1><p><a href="{esc(parsed.path)}">Back to Sideby / Sideby로 돌아가기</a></p></html>')
print(f'Built site in {len(languages)} languages: {output}')
