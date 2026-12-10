#!/usr/bin/env python3
"""Build browser-specific copies of Internet Archive Live.

Usage:
    python3 build.py

Outputs (in dist/):
    chromium/   Chrome, Edge, Brave, Opera, Vivaldi, and other Chromium browsers
    firefox/    Firefox 140+ (adds a Gecko extension ID)
    safari/     Source folder for `xcrun safari-web-extension-converter`
    *.zip       Ready-to-install archives for each build

The script deliberately uses only uncompressed ZIP entries so that it works
even on systems where Python's zlib module is unavailable.
"""

import json
import os
import shutil
import struct

ROOT = os.path.dirname(os.path.abspath(__file__))
DIST = os.path.join(ROOT, "dist")

SHARED_FILES = ("popup.html", "popup.css", "popup.js")
ICON_FILES = (
    "icons/icon16.png",
    "icons/icon32.png",
    "icons/icon48.png",
    "icons/icon128.png",
)
FIREFOX_ID = "internet-archive-live@rjcamandona123.github.io"
REPO_URL = "https://github.com/rjcamandona123/internet_archive_live"
DEVELOPER_URL = "https://github.com/rjcamandona123"

CRC_TABLE = []
for _n in range(256):
    _c = _n
    for _ in range(8):
        _c = (0xEDB88320 ^ (_c >> 1)) if (_c & 1) else (_c >> 1)
    CRC_TABLE.append(_c)


def crc32(data):
    crc = 0xFFFFFFFF
    for byte in data:
        crc = CRC_TABLE[(crc ^ byte) & 0xFF] ^ (crc >> 8)
    return crc ^ 0xFFFFFFFF


def load_manifest():
    with open(os.path.join(ROOT, "manifest.json"), encoding="utf-8") as handle:
        return json.load(handle)


def write_manifest(path, manifest):
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(manifest, handle, indent=2, ensure_ascii=False)
        handle.write("\n")


def copy_shared(target):
    for relative in SHARED_FILES + ICON_FILES:
        source = os.path.join(ROOT, relative)
        if not os.path.isfile(source):
            raise SystemExit(
                "Missing %s. Run `python3 tools/make_icons.py` first." % relative
            )
        destination = os.path.join(target, relative)
        os.makedirs(os.path.dirname(destination), exist_ok=True)
        shutil.copy2(source, destination)


def write_target(name, manifest):
    target = os.path.join(DIST, name)
    os.makedirs(target, exist_ok=True)
    copy_shared(target)
    write_manifest(os.path.join(target, "manifest.json"), manifest)
    print("built dist/%s" % name)
    return target


def zip_directory(source, destination):
    """Create a stored (uncompressed) ZIP archive without the zipfile module."""
    entries = []
    for base, _dirs, files in os.walk(source):
        for filename in sorted(files):
            full = os.path.join(base, filename)
            relative = os.path.relpath(full, source).replace(os.sep, "/")
            with open(full, "rb") as handle:
                data = handle.read()
            entries.append((relative, data))

    local_parts = []
    central_parts = []
    offset = 0

    for relative, data in entries:
        name = relative.encode("utf-8")
        checksum = crc32(data)
        size = len(data)

        local_header = struct.pack(
            "<IHHHHHIIIHH",
            0x04034B50,  # local file header signature
            20,  # version needed
            0,  # flags
            0,  # method: stored
            0,  # mod time
            0x0021,  # mod date (1980-01-01)
            checksum,
            size,
            size,
            len(name),
            0,  # extra length
        )
        local_parts.append(local_header + name + data)

        central_header = struct.pack(
            "<IHHHHHHIIIHHHHHII",
            0x02014B50,  # central directory signature
            20,  # version made by
            20,  # version needed
            0,  # flags
            0,  # method: stored
            0,  # mod time
            0x0021,  # mod date
            checksum,
            size,
            size,
            len(name),
            0,  # extra length
            0,  # comment length
            0,  # disk number
            0,  # internal attributes
            0,  # external attributes
            offset,
        )
        central_parts.append(central_header + name)
        offset += len(local_header) + len(name) + size

    central = b"".join(central_parts)
    eocd = struct.pack(
        "<IHHHHIIH",
        0x06054B50,  # end of central directory
        0,  # disk number
        0,  # central directory disk
        len(entries),
        len(entries),
        len(central),
        offset,
        0,  # comment length
    )

    with open(destination, "wb") as handle:
        handle.write(b"".join(local_parts) + central + eocd)
    print("packed %s" % os.path.relpath(destination, ROOT))


def main():
    if os.path.isdir(DIST):
        shutil.rmtree(DIST)
    os.makedirs(DIST)

    source_manifest = load_manifest()

    chromium_manifest = json.loads(json.dumps(source_manifest))
    write_target("chromium", chromium_manifest)

    firefox_manifest = json.loads(json.dumps(source_manifest))
    firefox_manifest["homepage_url"] = REPO_URL
    firefox_manifest["author"] = "rjcamandona123"
    firefox_manifest["developer"] = {
        "name": "rjcamandona123",
        "url": DEVELOPER_URL,
    }
    firefox_manifest["browser_specific_settings"] = {
        "gecko": {
            "id": FIREFOX_ID,
            "strict_min_version": "140.0",
            "data_collection_permissions": {
                "required": ["none"],
            },
        },
        # Opt in to Firefox for Android. Without gecko_android, AMO only
        # offers the add-on on desktop Firefox. The Android minimum version
        # matches the first release that understands data_collection_permissions.
        "gecko_android": {
            "strict_min_version": "142.0",
        },
    }
    write_target("firefox", firefox_manifest)

    safari_manifest = json.loads(json.dumps(source_manifest))
    safari_manifest.pop("commands", None)
    safari_manifest.pop("browser_specific_settings", None)
    write_target("safari", safari_manifest)

    for name in ("chromium", "firefox", "safari"):
        zip_directory(
            os.path.join(DIST, name),
            os.path.join(DIST, "internet-archive-live-%s.zip" % name),
        )

    print("")
    print("Chromium package: dist/chromium (Chrome, Edge, Brave, Opera, Vivaldi)")
    print("Firefox package:  dist/firefox")
    print("Safari package:   dist/safari")
    print("")
    print("Safari requires macOS + Xcode:")
    print("  xcrun safari-web-extension-converter dist/safari")


if __name__ == "__main__":
    main()
