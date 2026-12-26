#!/usr/bin/env python3
"""Tell IndexNow search engines which pages a deployment changed. Only the Pages workflow runs this.

`changed` compares the built sitemap with the live one before the deployment and prints a JSON list.
`send` waits until the deployment is visible, then reports that list in one request, which the
participating engines share (https://www.indexnow.org/faq). Google does not take part.
"""
import argparse
import hashlib
import json
import os
import sys
import time
import urllib.request
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime
from pathlib import Path
from urllib.parse import urlparse

ENDPOINT = 'https://api.indexnow.org/indexnow'
KEY = (Path(__file__).resolve().parents[1] / 'site/indexnow-key.txt').read_text()
SITEMAP = '{http://www.sitemaps.org/schemas/sitemap/0.9}'

def read_dates(sitemap):
    return {node.findtext(SITEMAP + 'loc'): node.findtext(SITEMAP + 'lastmod') for node in ET.fromstring(sitemap)}

def changed_urls(live, built, deployed):
    # New pages, pages with a new date, then removed ones: IndexNow asks for those too. A live sitemap
    # without dates (before they were added) says nothing, so compare with the time it was deployed.
    return ([url for url, date in built.items() if url not in live or date != live[url] and (live[url] or date > deployed)]
            + [url for url in live if url not in built])

def fetch(url):
    # The query avoids a copy that the CDN kept from before the deployment.
    with urllib.request.urlopen(f'{url}?t={time.time_ns()}', timeout=30) as response:
        return response.read(), response.headers

def request_body(base, urls):
    return {'host': urlparse(base).netloc, 'key': KEY, 'keyLocation': f'{base}{KEY}.txt', 'urlList': urls}

def changed(base, site):
    sitemap, headers = fetch(base + 'sitemap.xml')
    deployed = parsedate_to_datetime(headers['Last-Modified']).strftime('%Y-%m-%dT%H:%M:%SZ')
    return changed_urls(read_dates(sitemap), read_dates((site / 'sitemap.xml').read_bytes()), deployed)

def deployment_visible(base, digest):
    try:
        return (hashlib.sha256(fetch(base + 'sitemap.xml')[0]).hexdigest() == digest
                and fetch(f'{base}{KEY}.txt')[0].decode() == KEY)
    except OSError:
        return False

def send(base, digest, urls, tries=20, pause=15):
    for attempt in range(tries):
        if attempt:
            time.sleep(pause)
        if deployment_visible(base, digest):
            break
    else:
        sys.exit('The deployment is not visible yet, so nothing was sent. Run this job again later.')
    request = urllib.request.Request(ENDPOINT, json.dumps(request_body(base, urls)).encode(),
                                     {'Content-Type': 'application/json; charset=utf-8'})
    with urllib.request.urlopen(request, timeout=30) as response:
        # 202 means received, with the key still to be checked.
        print(f'IndexNow answered {response.status} for {len(urls)} pages:', *urls, sep='\n')

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=['changed', 'send'])
    parser.add_argument('--base-url', required=True)
    parser.add_argument('--site', type=Path, help='the built site, for `changed`')
    args = parser.parse_args()
    if args.command == 'changed':
        print(json.dumps(changed(args.base_url, args.site)))
    else:
        send(args.base_url, os.environ['SITEMAP_SHA256'], json.loads(os.environ['CHANGED_URLS']))
