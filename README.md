# Sideby

Switch tasks. Your screens follow.

[Website](https://sidebymac.app/) · [한국어](README.ko.md)

Sideby connects the macOS Spaces you use together, so your displays move to the next task in one action. Save different window layouts on the same desktop and recognize your next workspace in a visual gallery.

[Download the 7-day trial](https://github.com/ethznn/sideby/releases/latest/download/Sideby.dmg) · [Buy Sideby](https://checkout.dodopayments.com/buy/pdt_0NsE1BI1QjY6sK2EF51FN?quantity=1&singlePage=true&showDiscounts=false&metadata_source=github-readme-en)

US$12.99 once for one person on up to two Macs. Includes future updates. You may request a full refund within seven days of purchase. [License terms](https://sidebymac.app/terms/)

## What Sideby does

![Sideby gallery with numbered setup names above two columns of previews](docs/images/sideby-gallery-en.png)

- Switch connected Spaces across your displays together.
- Save different window positions and sizes on the same ordinary desktop.
- Hold **⌥⇧Space** to open the gallery. Read each row from left to right, then click a preview or press its number. Swipe sideways with two fingers to browse pages.
- Edit Space connections from the menu bar.

Sideby supports Apple silicon Macs running macOS 14 or later. Layout restoration uses windows that are still available on the destination desktop. It does not reopen apps, documents, or tabs, and it does not move windows out of another Space. Full-screen apps switch Spaces only. Layout restoration supports Stage Manager off and remains subject to each app's window-size restrictions.

## Privacy and permissions

Accessibility supports configured global input and window-layout restoration. Screen Switching access permits desktop transitions; some paths also need System Events Automation. Screen Recording is optional and is requested when you allow previews.

Ordinary previews stay in memory. Explicitly saved setup images and window information stay on your Mac. Disabling previews does not remove saved setup images. Images and typed input are not uploaded.

## This repository

This repository contains the public product website, not the application source or app installers. The MIT license in this repository covers its website source. See [website maintenance](docs/WEBSITE.md) for local build and verification instructions.
