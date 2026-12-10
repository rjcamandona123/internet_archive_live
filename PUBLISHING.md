# Publishing Internet Archive Live on Firefox Add-ons (AMO)

This is the Firefox-first release checklist for:

- Repository: <https://github.com/rjcamandona123/internet_archive_live>
- Package: `dist/internet-archive-live-firefox.zip`
- Add-on ID: `internet-archive-live@rjcamandona123.github.io`
- Minimum Firefox: 109
- Firefox for Android: enabled with `browser_specific_settings.gecko_android: {}`,
  so the AMO listing is offered on Android as well as desktop

---

## 1. Build the upload package

From the repository root:

```bash
python3 tools/make_icons.py
python3 build.py
```

Confirm the manifest inside the Firefox build:

```bash
python3 - <<'PY'
import json
print(json.dumps(json.load(open("dist/firefox/manifest.json")), indent=2))
PY
```

Upload the **ZIP**, not the folder and not the Chromium package:

```text
dist/internet-archive-live-firefox.zip
```

---

## 2. Create the AMO developer account

1. Go to <https://addons.mozilla.org/developers/>.
2. Sign in with a Mozilla/Firefox Account.
3. Accept the developer agreement.
4. Optionally add a display name and profile details.

No payment is required for Firefox Add-ons.

---

## 3. Submit the add-on

1. Open <https://addons.mozilla.org/developers/addon/submit/>.
2. Choose **Submit a New Add-on**.
3. Choose a distribution model:
   - **On this site (listed)** — public AMO listing; recommended. Works with
     Firefox for Android and desktop and is discoverable in AMO search.
   - **On your own (unlisted)** — AMO signs the XPI but does not publish a
     listing. Useful for private testing or self-distribution.
4. Upload `dist/internet-archive-live-firefox.zip`.
5. Wait for automatic validation to finish.
6. Fill in the listing:
   - **Name:** Internet Archive Live
   - **Summary:** One-click live archiving of the current address bar URL with
     the Internet Archive Wayback Machine.
   - **Category:** Other (or Privacy & Security)
   - **Tags:** internet archive, wayback machine, archive, save page, live
   - **Homepage:** <https://github.com/rjcamandona123/internet_archive_live>
   - **Support email/site:** your GitHub issues page
   - **License:** choose the license you want for the add-on. If you have not
     added a `LICENSE` file yet, add one before submitting (MIT and MPL-2.0 are
     common choices for browser extensions).
7. Add at least one screenshot of the popup if possible. AMO accepts PNG/JPEG
   screenshots; a 1280×800 image is a safe size.
8. Privacy section:
   - Data collection: **None**
   - The extension only reads the active tab URL after the user opens the popup.
   - The only network destination is `https://web.archive.org/save/<url>`,
     opened in a new tab when the user presses **Live**.
9. Notes for reviewers (suggested):

   > This extension has one function: when the user opens the popup and presses
   > Live, it reads the active tab URL via the `activeTab` permission and opens
   > `https://web.archive.org/save/<url>` in a new tab. It does not read page
   > content, inject scripts, collect data, or make background requests. The
   > visitor counter is decorative and uses localStorage only.

10. Submit for review.

With only `activeTab`, no host permissions, no background scripts, and no
remote code, validation/signing is usually quick. A public listing can still
take longer if a human reviewer picks it up.

### Expected lint warnings

`npx web-ext lint --source-dir dist/firefox` reports **0 errors, 0 notices, and
2 warnings**:

```text
KEY_FIREFOX_UNSUPPORTED_BY_MIN_VERSION
KEY_FIREFOX_ANDROID_UNSUPPORTED_BY_MIN_VERSION
```

Both warnings say that `browser_specific_settings.gecko.data_collection_permissions`
was introduced in Firefox 140 (desktop) / 142 (Android), while
`strict_min_version` is 109. This is intentional:

- The declaration is **required for new AMO submissions**, so it must stay.
- Firefox 109–139 simply ignore the unknown key; it does not break the add-on.
- Raising the minimum version to 140 would drop older Firefox users for no
  functional gain.

These warnings do not block validation or signing. If you prefer a completely
clean lint, raise `strict_min_version` to `140.0` in `build.py` and add
`gecko_android.strict_min_version = "142.0"`, then rebuild.

---

## 4. After approval

### Listed add-on

The public page will look like:

```text
https://addons.mozilla.org/firefox/addon/internet-archive-live/
```

Add that URL to the README once it exists. Firefox users can install from AMO,
including Firefox for Android.

### Unlisted add-on

Download the signed `.xpi` from the AMO developer hub. Install it on desktop
Firefox via:

```text
about:addons → gear icon → Install Add-on From File…
```

Keep the signed XPI for distribution.

---

## 5. Optional: sign from the command line

Create API credentials at:

```text
https://addons.mozilla.org/developers/addon/api/key/
```

Then, with Node.js available:

```bash
npx web-ext lint --source-dir dist/firefox

npx web-ext sign \
  --source-dir dist/firefox \
  --artifacts-dir dist/signed \
  --api-key "$AMO_JWT_ISSUER" \
  --api-secret "$AMO_JWT_SECRET" \
  --channel unlisted
```

Use `--channel listed` for a public listing. The signed XPI is written to
`dist/signed/`.

Set the two environment variables to the JWT issuer and secret from the API key
page — do not commit them to the repository.

---

## 6. Shipping updates

1. Update `"version"` in `manifest.json` (for example `1.0.1`).
2. Update the version in `index.toml` if you keep it in sync.
3. Rebuild:

   ```bash
   python3 build.py
   ```

4. Upload the new `dist/internet-archive-live-firefox.zip` to the existing AMO
   add-on page.
5. Add release notes describing the change.

AMO requires every new version number to be higher than the previous one.

---

## 7. Checklist

- [ ] Firefox developer account created
- [ ] `dist/internet-archive-live-firefox.zip` built from the current commit
- [ ] Manifest ID is `internet-archive-live@rjcamandona123.github.io`
- [ ] Version is correct and higher than the last submitted version
- [ ] Licence selected (and `LICENSE` added if desired)
- [ ] Screenshot(s) prepared
- [ ] Privacy answers set to “no data collected”
- [ ] Reviewer notes added
- [ ] Submission sent
- [ ] Public AMO URL added to README after approval
