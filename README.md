# Internet Archive Live

A tiny, deliberately retro browser extension. Open the popup, and it reads the
**address bar of your active tab automatically**. Press **Live** and the current
URL is sent to the Internet Archive's Wayback Machine at:

```text
https://web.archive.org/save/<your-current-url>
```

The result opens in a new tab, so the page you are reading stays put.

This build follows [index.toml](index.toml), with a 2000s-style first page:
beveled window chrome, a marquee, a blinking `NEW!` badge, a visitor counter,
and a starfield background.

**Repository:** <https://github.com/rjcamandona123/internet_archive_live>
**Primary publishing target:** Firefox Add-ons (AMO)

---

## Features

- **Automatic address-bar source** — no URL text field, no copying/pasting.
- **Live while open** — listens for `tabs.onUpdated` / `tabs.onActivated` and
  refreshes the displayed address when the tab changes.
- **Fresh URL at click time** — re-reads the active tab when you press **Live**,
  so the archive always targets the page that is current right now.
- **Clear feedback** — status line and status bar report reading, archiving, and
  unsupported-page states.
- **Keyboard shortcut** — `Alt+Shift+A` opens the popup (Firefox and Chromium).
- **No background network traffic** — only the user-triggered Wayback tab.

Only `http(s)` pages can be archived. Browser-internal pages such as
`about:`, `chrome://`, `edge://`, and `file://` are rejected with a message.

---

## Install in Firefox

### From AMO after publishing

Once the add-on is approved on [addons.mozilla.org](https://addons.mozilla.org/),
Firefox users install it with one click — including Firefox for Android.

### Temporary install from this repository

1. Run `python3 build.py`.
2. Open `about:debugging#/runtime/this-firefox`.
3. Choose **Load Temporary Add-on…**.
4. Select `dist/firefox/manifest.json`.

Requires Firefox 109 or newer. Temporary add-ons disappear when Firefox
restarts; use AMO for a permanent install.

`build.py` adds the Gecko extension ID
(`internet-archive-live@rjcamandona123.github.io`), `strict_min_version`,
repository/homepage metadata, the required `none` data-collection declaration,
and an empty `gecko_android` object. Without `gecko_android`, AMO only offers
the add-on on desktop Firefox; the empty object opts it in to Firefox for
Android with the same version range.

### Build the package for AMO

```bash
python3 build.py
```

Upload this file to AMO:

```text
dist/internet-archive-live-firefox.zip
```

See [PUBLISHING.md](PUBLISHING.md) for the full Firefox Add-ons submission and
signing checklist.

---

## Install in Chromium browsers

1. Open the extensions page:
   - Chrome: `chrome://extensions`
   - Edge: `edge://extensions`
   - Brave: `brave://extensions`
   - Opera: `opera://extensions`
2. Enable **Developer mode**.
3. Choose **Load unpacked** and select `dist/chromium/`.
4. Pin **Internet Archive Live** to the toolbar.

Requires Chromium 88 or newer. Chrome on Android does not support extensions;
use Firefox for Android or an extension-capable Chromium browser.

---

## Install in Safari

Safari requires macOS and Xcode; a prebuilt Safari app cannot be produced on
Linux. The `dist/safari/` folder is ready for Apple's converter:

```bash
xcrun safari-web-extension-converter dist/safari
```

Then build and run the generated Xcode project. Requires Safari 16.4+ /
macOS 13.3+ (or the matching iOS/iPadOS version).

The Safari build omits the `commands` key because keyboard shortcuts are not
part of the Safari web-extension action model.

---

## Build from source

```bash
python3 tools/make_icons.py   # regenerate the pixel-art PNG icons
python3 build.py              # create dist/chromium, dist/firefox, dist/safari
```

`build.py` output:

| Folder / archive | Browser |
| --- | --- |
| `dist/firefox/` | Firefox 109+ (primary) |
| `dist/chromium/` | Chrome, Edge, Brave, Opera, Vivaldi |
| `dist/safari/` | Safari source for the Xcode converter |
| `dist/internet-archive-live-*.zip` | Store-ready archives |

The scripts only use the Python standard library. ZIP entries are stored
uncompressed, and the icons are written with a small built-in PNG encoder, so
neither script depends on Python's `zlib` module.

---

## How it works

```text
popup opens
  └─ tabs.query({active, currentWindow}) → active tab URL
       └─ shown in the “Current address” box
            └─ tabs.onUpdated / tabs.onActivated keep it live

Live pressed
  └─ tabs.query again (fresh address)
       └─ https://web.archive.org/save/ + current URL
            └─ tabs.create({url, active: true})
```

The endpoint and `${url_address_live_realtime}` placeholder come directly from
[index.toml](index.toml).

---

## Files

| File | Purpose |
| --- | --- |
| `manifest.json` | Shared Manifest V3 source (Chromium-clean) |
| `popup.html` | 2000s-style first page / popup |
| `popup.css` | Retro window, button, marquee, and counter styling |
| `popup.js` | Cross-browser address-bar reading and archiving |
| `icons/` | Pixel-art floppy icons (16/32/48/128 px) |
| `tools/make_icons.py` | Dependency-free PNG icon generator |
| `build.py` | Per-browser manifest variants, folders, and ZIPs |
| `index.toml` | Completed build specification |
| `PUBLISHING.md` | Firefox Add-ons (AMO) submission guide |
| `dist/` | Generated packages (ignored by git) |

---

## Permissions and privacy

- **`activeTab`** — granted when you open the popup, and gives temporary access
  to the active tab's URL only. No install-time browsing-history warning, no
  long-term website access, and no access to restricted browser pages.
- No host permissions are requested.
- No analytics, no remote storage, no background requests.
- The visitor counter is decorative and stored only in the extension's local
  `localStorage`.
- The only network destination is the new tab you open explicitly by pressing
  **Live**: `web.archive.org`.

---

## Compatibility summary

| Browser | Minimum | Package |
| --- | --- | --- |
| **Firefox** | **109+** | **`dist/firefox` / AMO** |
| Firefox for Android | 109+ | AMO |
| Chrome / Edge / Brave / Opera / Vivaldi | Chromium 88+ | `dist/chromium` |
| Safari (macOS/iOS/iPadOS) | 16.4+ | `dist/safari` + Xcode converter |
| Extension-capable Chromium Android browsers | Chromium 88+ | `dist/chromium` |

**Note:** The Internet Archive may rate-limit or briefly delay Save Page Now
requests. That behaviour is controlled by `web.archive.org`, not by this
extension.
