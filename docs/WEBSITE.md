# Sideby website

The public product site is separate from the owner's portfolio:

- English sharing link: <https://sidebymac.app/?lang=en>
- Korean: <https://sidebymac.app/ko/>
- Japanese: <https://sidebymac.app/ja/>
- Traditional Chinese: <https://sidebymac.app/zh-hant/>
- Latin American Spanish: <https://sidebymac.app/es-419/>
- Brazilian Portuguese: <https://sidebymac.app/pt-br/>
- German: <https://sidebymac.app/de/>
- French: <https://sidebymac.app/fr/>
- Italian: <https://sidebymac.app/it/>
- Sitemap: <https://sidebymac.app/sitemap.xml>

This repository deploys the Sideby site at the root of its custom domain. The portfolio at
`https://ethznn.github.io/` belongs to the separate `ethznn.github.io` repository.
Do not change that repository or its Pages settings when publishing Sideby.

## Edit and preview

Each site language has a matching JSON file in `site/content/` and `site/policies/`.
The nine languages share the HTML templates, styles and script. The upper-right
language menu links to the same page in each language. Korean pages use Korean
demo media. All other pages use the English recordings and screenshots.

Simplified Chinese is translated in `site/content/zh-Hans.json` and
`site/policies/zh-Hans.json` but not published yet. The builder lists it under
`unpublished`, so it gets no pages, menu entry, `hreflang` or sitemap entry, and
Simplified Chinese browsers stay on English. To publish it, move it from
`unpublished` into `languages` in both `scripts/build_site.py` and
`scripts/check_site.py`. The app itself ships Simplified Chinese, so every page
still lists it among the app languages.

The English home page and policy pages follow the visitor's language. A visitor
whose browser prefers a site language is sent to the same page in that language,
keeping the query and fragment. A language picked in the menu is remembered and
wins over the browser. `?lang=en` keeps the English page and is remembered too;
the menu's English entry and every link from a translated page to an English page
carry it. Translated pages never redirect.

Pages quote the app's controls with the exact strings the app shows in that
language and name macOS features the way macOS does in that language. The
control permission is Accessibility, but macOS 27.0–27.2 lists it as Device
Control and Data Access and macOS 27.3 and later as System & App Protection
Override, where Sideby must be allowed for the whole Mac. The setup step, the
permissions answer and the support page name both lists, and `check_site.py`
requires them. A FAQ answer can be a list of paragraphs. German,
French, Simplified Chinese and Italian policies carry a `translation_note`
saying the English text governs; the build puts it at the top of each policy
page with a link to the English page that opts out of the redirect.

```sh
python3 scripts/build_site.py
python3 scripts/check_site.py
node --check site/site.js
bash scripts/check_public_docs.sh
python3 -m http.server 8765 --bind 127.0.0.1 --directory .build/website/sideby
```

Open `http://127.0.0.1:8765/` or `/ko/`. The local preview keeps the
production canonical URLs. Review the nine languages at narrow and wide widths,
keyboard navigation, and with reduced motion.

The site is light only: a white page with light grey panels, black ink and blue
actions. It does not follow the system's dark appearance. Copy must not suggest
a fixed number of displays. Sideby works with any number, including one.
The purchase block says where the release was tested; only the supported-Macs
answer says it has not been run on Sonoma 14. Do not say that Screen Switching
access is picked up after Touch ID: it has not been confirmed, and
`check_site.py` rejects any page that mentions Touch ID.

The first screen has an interactive drawing of a desk. `site/site.js` builds it
from the localized labels in each language's `stage` entry: Sideby's gallery
opens, a workspace is picked, and every display slides to its desktop, or one
big display rearranges the windows it already shows. It runs on its own until
the visitor uses it, respects reduced motion, and stays hidden without JavaScript.

The 9.6-second demo shows saving a workspace, switching every display and
returning to the saved layout. It plays muted while it is on screen, unless the
visitor prefers reduced motion or pauses it, and it pauses when it leaves the
viewport or the tab is hidden. Without JavaScript the native playback controls
remain, and the video download link works either way.
Cloudflare Web Analytics (cookieless) is the only third-party script. No external fonts are included.

Scripts, styles, screenshots, posters and videos use content-hashed URLs. The
gallery screenshots show the centered save and settings controls. The Korean demo also links to a 20-second code review example. The Space connections section lets readers expand the Space list screenshot.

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

### Telling search engines

After a successful deployment to `main`, the workflow's `notify` job sends the
pages that were added, changed or removed to IndexNow, which shares them with
Bing, Naver, Yandex, Seznam and the other participants. The build compares its
sitemap dates with the live sitemap to find them. A failure cannot undo or fail
the deployment; run the `notify` job again if it says the site was not visible
yet. The key in `site/indexnow-key.txt` is public by design: the engines read it
from `https://sidebymac.app/<key>.txt`.

Google does not take part in IndexNow and closed its sitemap ping address in
2023. After publishing a new page, submit
`https://sidebymac.app/sitemap.xml` again in Google Search Console.

The website deploys independently from signed app releases and Sparkle updates.

## Download, checkout and thank-you pages

Each language also has `download/`, `buy/` and `thanks/` pages built from
`site/page.html` and the `download_page`, `buy_page` and `thanks_page` entries
of its content file. They are `noindex` and stay out of the sitemap, so
Cloudflare Web Analytics counts download and purchase intent by path.

- The trial buttons open `download/`. On a Mac it starts the latest Sideby.dmg
  release asset, lists the three install steps and explains, before the
  permission prompt, what macOS 27.3 shows and what Sideby uses the access
  for. Phones, tablets and PCs get "Sideby is a Mac app" with a button that
  shares or mails the page's link instead of downloading.
- The buy buttons open `buy/` (`rel="nofollow"`), which forwards to Dodo
  checkout with `metadata_source=site-<language>`, `metadata_lang`, and
  `redirect_url` set to that language's `thanks/` page. Without JavaScript its
  button holds the same link. Price and product stay as they are, and the
  coupon box stays hidden (`showDiscounts=false`).
- A link from a channel can carry `?ref=` and that channel's `?code=`, for
  example `https://sidebymac.app/de/?ref=ifun&code=IFUN25`. `site.js` keeps
  them for the tab and adds them to the `download/` and `buy/` links; `buy/`
  sends them to Dodo as `metadata_ref` and `discountCode`. Only plain tokens
  are used. The site never shows a code or a sale.
- Dodo sends buyers back to `thanks/` with the payment status, email and
  license key in the query. The page's head reads the status, clears the
  address before any other script, and sends no referrer. A failed or
  cancelled payment shows a retry link instead of the activation steps.

## Search setup

The pages contain searchable HTML, unique titles and descriptions, self-canonical
URLs, reciprocal multilingual `hreflang` links, Open Graph/Twitter preview
metadata, and `Organization`, `WebSite`, `WebPage` and `SoftwareApplication`
structured data. Guides add `Article`, `BreadcrumbList` and `FAQPage`. The data
only repeats what the page shows: no ratings or reviews, and no app version,
because the site is not rebuilt for each app release.
Link previews use a 1200×630 image per language,
`docs/images/sideby-og-<language>.png`: the name, the language's `og_line` and
the sample gallery screenshot.
Application claims describe the current product: it connects existing macOS
Spaces and restores saved positions and sizes for eligible windows on ordinary
desktops. It does not reopen apps/documents or restore their contents. Saved setup
images persist locally; ordinary preview images use a bounded memory cache.

The application data includes the supported platform, trial download URL and current USD purchase offer.

`download/` stays out of search on purpose. On a Mac it starts a download by
itself, and a crawler, which is not a Mac, reads "It doesn't run on this device"
there. The home page is the result for "Sideby download": it says where to get
the trial, and the button is one click away. Look again if Search Console shows
such searches going elsewhere.

There is no `llms.txt`. Google says its search does not use one, and the crawler
pages of OpenAI, Anthropic and Perplexity do not mention reading one.

### Page dates

Google and Bing use a sitemap's `lastmod` to decide what to crawl again, and
Google ignores it once it stops matching reality. `site/lastmod.json` holds the
time each page last changed on the live site and a fingerprint of its content:
title, description, structured data, and the text, links and media of `<main>`.
Changes to the shared header, footer, styles or scripts date no page.

Just before pushing to `main`, on the day it goes live, run:

```sh
git fetch origin
python3 scripts/build_site.py --stamp
```

It dates every page that differs from `origin/main` as changed now and leaves the
rest alone, so it is safe to run again after a rebase or a delay. Commit the
updated file. `check_site.py` fails when a page changed without a new date. When
a guide's text changes, also update its visible `updated` line and `modified`.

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
