"""
Entry point for Behtarino scraping pipeline.

Flow:
1. Scrape listing pages for all (category, city) combinations to collect PDP URLs
2. Save PDP URLs to data/behtarino_data.json
3. Scrape each PDP URL for business data
4. Save business data to data/behtarino_business_data.csv
"""

from listing_scraper import scrape_listings
from pdp import scrape_behtarino_to_csv
import json
import time
import os

DATA_DIR = os.path.join(os.path.dirname(__file__), 'data')

CITIES = [
    "اندیشه", "ملارد", "هشتگرد", "کمالشهر", "باغستان", "شهریار",
    "اسلامشهر", "فردیس", "مهرشهر", "کردان", "عظیمیه", "وردآورد",
    "شهر قدس", "اشتهارد", "پرند", "ورامین", "پاکدشت", "پیشوا",
    "پردیس", "رباط کریم", "لواسانات", "آبعلی", "رودهن", "بومهن",
    "دماوند", "فیروزکوه", "جاجرود", "پردیس"
]

CATEGORIES = [
    "تعمیر گیربکس", "تعویض روغن", "برقکار خودرو", "مکانیکی",
    "صافکاری", "لوازم یدکی خودرو", "لاستیک فروشی",
    "فروشگاه لوازم خودرو", "فروشگاه موتور سیکلت",
    "تعمیرگاه موتور سیکلت", "کارواش", "نمایشگاه ماشین",
    "اتوبار", "کارواش اتوماتیک"
]


def step_1_scrape_listings():
    """Scrape all listing pages and save PDP URLs to JSON."""
    os.makedirs(DATA_DIR, exist_ok=True)
    output_path = os.path.join(DATA_DIR, 'behtarino_data.json')
    scrape_listings(CITIES, CATEGORIES, output_path)
    return output_path


def step_2_scrape_pdps(listings_path):
    """Read PDP URLs from JSON and scrape each one."""
    with open(listings_path, 'r', encoding='utf-8') as f:
        data = json.load(f)

    csv_path = os.path.join(DATA_DIR, 'behtarino_business_data.csv')

    total = 0
    errors = 0

    for city, categories in data.items():
        if not isinstance(categories, dict):
            continue
        for category, urls in categories.items():
            if not isinstance(urls, list):
                continue
            for url in urls:
                if not isinstance(url, str) or not url.startswith('https://'):
                    continue
                try:
                    time.sleep(0.3)
                    scrape_behtarino_to_csv(url, city, category, csv_path)
                    total += 1
                except Exception:
                    errors += 1

    print(f"\nDone. Scraped: {total}, Errors: {errors}")


if __name__ == '__main__':
    listings_path = step_1_scrape_listings()
    step_2_scrape_pdps(listings_path)
