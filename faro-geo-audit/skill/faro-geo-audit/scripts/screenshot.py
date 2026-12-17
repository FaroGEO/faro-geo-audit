#!/usr/bin/env python3
"""
Faro GEO Audit · home page screenshot for the report.

    python screenshot.py https://example.com --out raw/home.jpg [--chrome /path/to/chrome]

Desktop 1440x900 at 2x, then resized to ~1400px wide JPEG.
Uses Playwright's bundled Chromium, or a system Chrome via --chrome.
Honours HTTPS_PROXY if set.
"""
import argparse
import io
import os

from PIL import Image
from playwright.sync_api import sync_playwright


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("url")
    ap.add_argument("--out", required=True)
    ap.add_argument("--chrome", default=None, help="path to a Chrome/Chromium binary")
    ap.add_argument("--width", type=int, default=1400)
    a = ap.parse_args()

    launch = {"headless": True}
    if a.chrome:
        launch["executable_path"] = a.chrome
    proxy = os.environ.get("HTTPS_PROXY") or os.environ.get("https_proxy")
    if proxy:
        launch["proxy"] = {"server": proxy}

    with sync_playwright() as p:
        b = p.chromium.launch(**launch)
        pg = b.new_page(viewport={"width": 1440, "height": 900}, device_scale_factor=2)
        pg.goto(a.url, wait_until="networkidle", timeout=60000)
        pg.wait_for_timeout(1500)
        # close cookie banners so they don't cover the page (reject first)
        for label in ["Rifiuta", "Rifiuta tutto", "Reject", "Reject all", "Decline",
                      "Accetta", "Accept", "Accept all", "OK"]:
            btn = pg.get_by_role("button", name=label, exact=True)
            if btn.count():
                try:
                    btn.first.click(timeout=2000)
                    pg.wait_for_timeout(800)
                    break
                except Exception:  # noqa: BLE001
                    pass
        png = pg.screenshot(full_page=False)
        b.close()

    im = Image.open(io.BytesIO(png)).convert("RGB")
    h = int(im.height * a.width / im.width)
    im.resize((a.width, h), Image.LANCZOS).save(a.out, "JPEG", quality=82)
    print(f"[faro] saved {a.out}")


if __name__ == "__main__":
    main()
