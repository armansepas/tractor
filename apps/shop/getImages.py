"""Download main product images from Digikala API for a list of DKPs."""

import io
import json
import os
import time
from pathlib import Path

import requests
from PIL import Image

DKP_FILE = "data/product-dkp.json"
OUTPUT_DIR = Path("data/product-images")
RESULTS_FILE = "data/product-images-downloaded.json"
API_BASE = "https://api.digikala.com/v2/product/{dkp}/"
REQUEST_DELAY = 1.0
HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; ImageHarvest/1.0)"}


def extract_base_url(webp_url: str) -> str:
    """Strip OSS processing query params to get the raw high-quality image URL."""
    # e.g. https://dkstatics-public.digikala.com/digikala-products/abc.jpg?x-oss-process=...
    return webp_url.split("?")[0]


def image_filename(dkp: int) -> str:
    """Return the canonical filename for a product image."""
    return f"ydk-{dkp}.webp"


def fetch_product(dkp: int) -> dict:
    time.sleep(REQUEST_DELAY)
    url = API_BASE.format(dkp=dkp)
    resp = requests.get(url, headers=HEADERS, timeout=30)
    resp.raise_for_status()
    return resp.json()


def download_image(url: str, dest: Path) -> None:
    """Download *url*, convert to WebP, and save to *dest*."""
    time.sleep(0.3)
    resp = requests.get(url, headers=HEADERS, timeout=60)
    resp.raise_for_status()
    img = Image.open(io.BytesIO(resp.content)).convert("RGB")
    img.save(dest, format="WEBP", quality=90)


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    with open(DKP_FILE) as f:
        dkps = json.load(f)["productDkp"]

    # Load existing results to allow resuming
    if os.path.exists(RESULTS_FILE):
        with open(RESULTS_FILE) as f:
            results = json.load(f)
    else:
        results = {}

    already_done = set(str(d) for d in results.keys())

    for dkp in dkps:
        dkp_str = str(dkp)
        if dkp_str in already_done:
            print(f"[skip] {dkp}")
            continue

        try:
            data = fetch_product(dkp)
            product = data["data"]["product"]
            webp_urls = product["images"]["main"]["webp_url"]
            if not webp_urls:
                print(f"[no image] {dkp}")
                continue

            image_url = extract_base_url(webp_urls[0])
            filename = image_filename(dkp)
            dest = OUTPUT_DIR / filename

            download_image(image_url, dest)

            results[dkp_str] = {
                "dkp": dkp,
                "title_fa": product.get("title_fa", ""),
                "image_url": image_url,
                "file": str(dest),
            }
            print(f"[ok] {dkp} -> {filename}")

        except Exception as e:
            print(f"[error] {dkp}: {e}")

        # Persist after every download so progress is not lost on crash
        with open(RESULTS_FILE, "w") as f:
            json.dump(results, f, ensure_ascii=False, indent=2)

    print(f"\nDone. {len(results)} images downloaded -> {RESULTS_FILE}")


if __name__ == "__main__":
    main()
