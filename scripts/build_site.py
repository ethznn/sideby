#!/usr/bin/env python3
"""Build the Sideby project site from explicit public inputs; no packages required."""
import argparse
import hashlib
import html
import json
import shutil
from functools import lru_cache
from pathlib import Path
from string import Template
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser()
parser.add_argument('--output', type=Path, default=ROOT / '.build/website/sideby')
parser.add_argument('--base-url', default='https://sidebymac.app/')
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
script_version = hashlib.sha256((ROOT / 'site/site.js').read_bytes()).hexdigest()[:12]
style_version = hashlib.sha256((ROOT / 'site/style.css').read_bytes()).hexdigest()[:12]
screenshots = ['gallery', 'editor', 'spaces', 'rename']
films = ['marketing', 'screens-together', 'saved-layouts', 'find-return']

@lru_cache(maxsize=None)
def media(name, extension):
    source = ROOT / 'docs' / ('videos' if extension == 'mp4' else 'images') / f'sideby-{name}.{extension}'
    version = hashlib.sha256(source.read_bytes()).hexdigest()[:12]
    shutil.copyfile(source, assets / source.name)
    return version

# Tags match the app. Paths stay lowercase for shareable URLs.
languages = {
    'en': ('English', 'en_US'),
    'ko': ('한국어', 'ko_KR'),
    'ja': ('日本語', 'ja_JP'),
    'zh-Hant': ('繁體中文', 'zh_TW'),
    'es-419': ('Español (Latinoamérica)', 'es_LA'),
    'pt-BR': ('Português (Brasil)', 'pt_BR'),
}

def locale_path(code):
    return '' if code == 'en' else code.lower() + '/'

def alternates(suffix=''):
    return '\n'.join(
        f'<link rel="alternate" hreflang="{code}" href="{esc(base + prefix + suffix)}">'
        for code, prefix in [(code, locale_path(code)) for code in languages] + [('x-default', '')])

def language_picker(language, label, suffix=''):
    links = []
    for code, (name, _) in languages.items():
        href = parsed.path + locale_path(code) + suffix
        if code == 'en' and not suffix:
            href += '?lang=en'
        selected = ' aria-current="page"' if code == language else ''
        links.append(f'<a href="{esc(href)}" lang="{code}" hreflang="{code}"{selected}>{esc(name)}</a>')
    full_name = languages[language][0]
    short_name = full_name.split(' (')[0]
    globe = ('<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
             'stroke-width="1.6" aria-hidden="true"><circle cx="12" cy="12" r="9"/>'
             '<ellipse cx="12" cy="12" rx="4" ry="9"/><path d="M3 12h18"/></svg>')
    return (f'<details class="languages"><summary aria-label="{esc(label)} · {esc(full_name)}">{globe}{esc(short_name)}</summary>'
            f'<div class="language-options">{"".join(links)}</div></details>')

for language in languages:
    content = json.loads((ROOT / f'site/content/{language}.json').read_text())
    path = locale_path(language)
    media_lang = 'ko' if language == 'ko' else 'en'
    canonical = base + path
    values = {k: esc(v, quote=True) for k, v in content.items() if isinstance(v, str)}
    values.update(base_url=base, base_path=parsed.path, canonical=canonical, script_version=script_version, style_version=style_version,
                  home_path=parsed.path + path, repo_url=repo, checkout_url=checkout_url,
                  docs_url='#how',
                  privacy_url=parsed.path + path + 'privacy/',
                  terms_url=parsed.path + path + 'terms/', refunds_url=parsed.path + path + 'refunds/',
                  support_url=parsed.path + path + 'support/',
                  media_lang=media_lang, og_locale=languages[language][1], alternates=alternates(),
                  og_alternates='\n'.join(f'<meta property="og:locale:alternate" content="{locale}">'
                                          for code, (_, locale) in languages.items() if code != language),
                  language_picker=language_picker(language, content['language_label']))
    for stem in screenshots:
        values[f'{stem}_image_version'] = media(f'{stem}-{media_lang}', 'png')
    for stem in films:
        for extension in ['png', 'mp4']:
            values[f'{stem}_{extension}_version'] = media(f'{stem}-{media_lang}', extension)
    assert [item[0] for item in content['short_films']] == films[1:]
    values['short_film_items'] = ''.join(
        f'<article class="short-film"><div><h3>{esc(title)}</h3><p class="body-copy">{esc(description)}</p></div>'
        f'<figure class="film"><video id="{stem}" controls muted loop playsinline preload="none" width="1920" height="1080" '
        f'aria-label="{esc(title, quote=True)}" poster="{parsed.path}assets/sideby-{stem}-{media_lang}.png?v={values[stem + "_png_version"]}" '
        f'src="{parsed.path}assets/sideby-{stem}-{media_lang}.mp4?v={values[stem + "_mp4_version"]}"></video>'
        f'<figcaption><a href="{parsed.path}assets/sideby-{stem}-{media_lang}.mp4?v={values[stem + "_mp4_version"]}" download>{esc(content["video_download"])} ↓</a></figcaption></figure></article>'
        for stem, title, description in content['short_films'])
    values['review_demo_link'] = ''
    if 'review_demo_label' in content:
        version = media(f'review-demo-{language}', 'mp4')
        href = f'{parsed.path}assets/sideby-review-demo-{language}.mp4?v={version}'
        values['review_demo_link'] = f'<p><a class="text-link" href="{href}">{esc(content["review_demo_label"])} ↗</a></p>'
    values['pricing_fact_items'] = ''.join(f'<div><dt>{esc(title)}</dt><dd>{esc(text)}</dd></div>' for title, text in content['pricing_facts'])
    values['benefit_items'] = ''.join(f'<li>{esc(text)}</li>' for text in content['benefits'])
    values['step_items'] = ''.join(f'<li><div><h3>{esc(title)}</h3><p>{esc(text)}</p></div></li>' for title, text in content['steps'])
    values['feature_items'] = ''.join(f'<section><h3>{esc(title)}</h3><p>{esc(text)}</p></section>' for title, text in content['small_features'])
    faq_items = []
    for index, (title, text) in enumerate(content['faqs']):
        attributes = ' id="privacy"' if index == len(content['faqs']) - 1 else ''
        faq_items.append(f'<details{attributes}><summary>{esc(title)}</summary><p>{esc(text)}</p></details>')
    values['faq_items'] = ''.join(faq_items)
    values['purchase_faq_items'] = ''.join(
        f'<details><summary>{esc(title)}</summary><p>{esc(text)}</p></details>'
        for title, text in content['purchase_faqs'])
    graph = {'@context': 'https://schema.org', '@graph': [
        {'@type': 'WebSite', '@id': base + '#website', 'name': 'Sideby', 'url': base, 'inLanguage': list(languages)},
        {'@type': 'WebPage', '@id': canonical, 'url': canonical, 'name': content['title'],
         'description': content['description'], 'inLanguage': language, 'isPartOf': {'@id': base + '#website'},
         'about': {'@id': base + '#app'}},
        {'@type': 'SoftwareApplication', '@id': base + '#app', 'name': 'Sideby',
         'url': base, 'description': content['description'], 'operatingSystem': 'macOS 14 or later',
         'applicationCategory': 'UtilitiesApplication', 'processorRequirements': 'Apple silicon',
         'downloadUrl': 'https://github.com/ethznn/sideby/releases/latest/download/Sideby.dmg',
         'inLanguage': list(languages),
         'offers': {'@type': 'Offer', 'price': '12.99', 'priceCurrency': 'USD', 'url': checkout_url}}
    ]}
    values['structured_data'] = json.dumps(graph, ensure_ascii=False).replace('<', '\\u003c')
    target = output / path
    target.mkdir(parents=True, exist_ok=True)
    (target / 'index.html').write_text(template.substitute(values))
policy_template = Template((ROOT / 'site/policy.html').read_text())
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
                      skip=esc(content['skip']), language_label=esc(content['language_label']),
                      nav_pricing=esc(content['nav_pricing']), legal_nav=esc(content['legal_nav']),
                      policy_links=links, summary=esc(policy['summary']), sections=''.join(sections),
                      notice=esc(policies['notice']), updated=esc(policies['updated']),
                      publisher=esc(content['publisher']), contact_label=esc(content['contact_label']))
        target = output / path
        target.mkdir(parents=True, exist_ok=True)
        (target / 'index.html').write_text(policy_template.substitute(values))
for filename in ['style.css', 'site.js']:
    shutil.copyfile(ROOT / 'site' / filename, assets / filename)
(output / '.nojekyll').write_text('')
(output / 'sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + ''.join(f'  <url><loc>{esc(base + path)}</loc></url>\n' for path in site_paths) + '</urlset>\n')
(output / '404.html').write_text(f'<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex"><title>Page not found — Sideby</title><h1>Page not found</h1><p><a href="{esc(parsed.path)}">Back to Sideby / Sideby로 돌아가기</a></p></html>')
print(f'Built site in {len(languages)} languages: {output}')
