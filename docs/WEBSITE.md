# Sideby website

The public product site is separate from the owner's portfolio:

- English sharing link: <https://sidebymac.app/?lang=en>
- Korean: <https://sidebymac.app/ko/>
- Japanese: <https://sidebymac.app/ja/>
- Traditional Chinese: <https://sidebymac.app/zh-hant/>
- Latin American Spanish: <https://sidebymac.app/es-419/>
- Brazilian Portuguese: <https://sidebymac.app/pt-br/>
- Sitemap: <https://sidebymac.app/sitemap.xml>

This repository deploys the Sideby site at the root of its custom domain. The portfolio at
`https://ethznn.github.io/` belongs to the separate `ethznn.github.io` repository.
Do not change that repository or its Pages settings when publishing Sideby.

## Edit and preview

Each app language has a matching JSON file in `site/content/` and `site/policies/`.
The six languages share the HTML templates, styles and script. The upper-right
language menu links to the same page in each language. Korean pages use Korean
demo media. All other pages use the English recordings and screenshots.

```sh
python3 scripts/build_site.py
python3 scripts/check_site.py
node --check site/site.js
bash scripts/check_public_docs.sh
python3 -m http.server 8765 --bind 127.0.0.1 --directory .build/website/sideby
```

Open `http://127.0.0.1:8765/` or `/ko/`. The local preview keeps the
production canonical URLs. Review the six languages at narrow and wide widths,
light and dark appearance, keyboard navigation, and with reduced motion.

The 9.6-second demo shows saving a workspace, switching both displays and
returning to the saved layout. It starts on request and pauses when it leaves
the viewport or the tab is hidden. Native playback controls and the video
download link work without JavaScript. Two still images show layout restoration.
Cloudflare Web Analytics (cookieless) is the only third-party script. No external fonts are included.

Scripts, styles, screenshots, posters and videos use content-hashed URLs. The
gallery screenshots show the centered save and settings controls. The Korean tutorial also links to a 20-second code review example. The Space connections section lets readers expand the Space list screenshot.

## Deployment

`.github/workflows/pages.yml` builds and checks the site on relevant pull requests.
After a relevant change reaches `main`, it uploads the generated static files and
deploys them with GitHub Actions to this repository's GitHub Pages site. The
workflow also supports manual dispatch. Set this repository's Pages build source
to **GitHub Actions**; no branch containing generated HTML is needed.

The builder copies an explicit list of reviewed public screenshots and posters from
`docs/images/` and final MP4 exports from `docs/videos/`. It never uploads the
repository root, app bundles, local captures or production directories. `check_site.py` checks the exact deployment file
list, metadata, language links, structured data, anchors, and resource paths.
New or replaced media still needs visual privacy review before publication.

The trial buttons link to the latest Sideby.dmg release asset. Purchase buttons open Dodo checkout. The website deploys independently from signed app releases and Sparkle updates.

## Search setup

The pages contain searchable HTML, unique titles and descriptions, self-canonical
URLs, reciprocal multilingual `hreflang` links, Open Graph/Twitter preview
metadata, and `WebSite`, `WebPage`, and `SoftwareApplication` structured data.
Application claims describe the current product: it connects existing macOS
Spaces and restores saved positions and sizes for eligible windows on ordinary
desktops. It does not reopen apps/documents or restore their contents. Saved setup
images persist locally; ordinary preview images use a bounded memory cache.

The application data includes the supported platform, trial download URL and current USD purchase offer.

After the site is live:

The owner's Google Search Console verification tag is included in
`site/template.html`. Keep it in place after verification so ownership can be
rechecked. It is a public verification token, not an API credential.

1. In Google Search Console, add the **URL-prefix** property
   `https://sidebymac.app/` using the owner's Google account.
2. Verify ownership with Google's HTML tag in `site/template.html`, then redeploy.
3. Submit `https://sidebymac.app/sitemap.xml` in that property.
4. Inspect the localized URLs, run a live test, and request indexing.
5. Check Page indexing and Search results for impressions, clicks, and queries.
   Search clicks and release-download counts are different from installed users.

Search Console: <https://search.google.com/search-console/about>.
Publishing a page or submitting a sitemap does not guarantee indexing or ranking.
See <https://developers.google.com/search/docs/crawling-indexing/ask-google-to-recrawl>.
