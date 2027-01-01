"""Draws the pictures in docs/ that come from web pages: `python tools/draw_docs.py [CHROME]`. Needs Chrome and Pillow.

Edit the page, never the picture. The look is that of Bloodwarden, and docs/style/blood.css has it.
"""
import pathlib
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

from PIL import Image

DOCS = pathlib.Path(__file__).resolve().parent.parent / "docs"
# Page, and its height in CSS pixels. All are 1200 wide.
PAGES = {"banner": 700, "build-time": 447, "speed": 850, "suites": 800}


def photograph(chrome, page, height):
    # Each has its own profile, so that they can run at once.
    target = DOCS / f"{page}.png"
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as profile:
        subprocess.run([chrome, "--headless=new", "--hide-scrollbars", "--no-first-run", "--allow-file-access-from-files",
                        f"--user-data-dir={profile}", "--virtual-time-budget=4000", "--force-device-scale-factor=2",
                        f"--window-size=1200,{height}", f"--screenshot={target}", (DOCS / f"{page}.html").as_uri()],
                       check=True, capture_output=True, timeout=60)
    # Few colours, so a palette loses nothing you can see and makes the files much smaller.
    Image.open(target).convert("RGB").quantize(128, dither=Image.Dither.NONE).save(target, optimize=True)


def main():
    usual = "C:/Program Files/Google/Chrome/Application/chrome.exe"
    chrome = sys.argv[1] if len(sys.argv) > 1 else shutil.which("google-chrome") or shutil.which("chrome") or usual
    with ThreadPoolExecutor() as pool:
        list(pool.map(lambda page: photograph(chrome, *page), PAGES.items()))


if __name__ == "__main__":
    main()
