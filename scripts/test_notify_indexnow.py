"""Run with `python3 -m unittest discover scripts`. Nothing here reaches the network."""
import hashlib
import json
import unittest
from contextlib import redirect_stdout
from io import StringIO
from unittest import mock
import notify_indexnow as notify

BASE = 'https://sidebymac.app/'

class Response:
    def __init__(self, body=b'', status=200): self.body, self.status, self.headers = body, status, {}
    def read(self): return self.body
    def __enter__(self): return self
    def __exit__(self, *_): pass

class NotifyIndexNow(unittest.TestCase):
    def test_reads_dates(self):
        sitemap = ('<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"><url><loc>/a</loc></url>'
                   '<url><loc>/b</loc><lastmod>2026-12-26T00:00:00Z</lastmod></url></urlset>')
        self.assertEqual(notify.read_dates(sitemap), {'/a': None, '/b': '2026-12-26T00:00:00Z'})

    def test_lists_new_changed_and_removed_pages_only(self):
        live = {'same': '2026-12-20T00:00:00Z', 'edited': '2026-12-20T00:00:00Z', 'removed': '2026-12-20T00:00:00Z'}
        built = {'same': '2026-12-20T00:00:00Z', 'edited': '2026-12-26T00:00:00Z', 'new': '2026-12-26T00:00:00Z'}
        self.assertEqual(notify.changed_urls(live, built, '2026-12-25T00:00:00Z'), ['edited', 'new', 'removed'])
        self.assertEqual(notify.changed_urls(built, built, '2026-12-25T00:00:00Z'), [])

    def test_live_sitemap_without_dates_counts_changes_since_it_was_deployed(self):
        built = {'old': '2026-12-19T00:00:00Z', 'edited': '2026-12-26T00:00:00Z'}
        self.assertEqual(notify.changed_urls({'old': None, 'edited': None}, built, '2026-12-25T00:00:00Z'), ['edited'])

    def run_send(self, live_sitemap):
        sent = []
        def urlopen(target, timeout):
            if not isinstance(target, str):
                sent.append(target)
                return Response(status=202)
            return Response(notify.KEY.encode() if notify.KEY in target else live_sitemap)
        digest = hashlib.sha256(b'new').hexdigest()
        with mock.patch('urllib.request.urlopen', urlopen), mock.patch('time.sleep'), redirect_stdout(StringIO()):
            notify.send(BASE, digest, [BASE + 'ko/'], tries=2)
        return sent

    def test_sends_one_request_once_the_deployment_is_visible(self):
        [request] = self.run_send(b'new')
        self.assertEqual(request.full_url, 'https://api.indexnow.org/indexnow')
        self.assertEqual(json.loads(request.data), {'host': 'sidebymac.app', 'key': notify.KEY,
                                                    'keyLocation': f'{BASE}{notify.KEY}.txt', 'urlList': [BASE + 'ko/']})

    def test_sends_nothing_while_the_old_site_is_live(self):
        with self.assertRaises(SystemExit):
            self.run_send(b'old')

if __name__ == '__main__':
    unittest.main()
