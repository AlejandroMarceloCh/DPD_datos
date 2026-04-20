import asyncio
import re
import random
import pandas as pd
from playwright.async_api import async_playwright
from bs4 import BeautifulSoup

BASE_URL = "https://urbania.pe/buscar/alquiler-de-departamentos-en-lima"
MAX_PAGES = 30
PEN_TO_USD = 3.35

USER_AGENTS = [
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Safari/605.1.15",
]

def parse_price(text):
    if not text:
        return None
    # Prefer USD if available: "S/ 15,400 · USD 4,600"
    usd_match = re.search(r'USD\s*([\d,]+)', text)
    if usd_match:
        return float(usd_match.group(1).replace(",", ""))
    # Fallback: convert PEN
    pen_match = re.search(r'S/\s*([\d,]+)', text)
    if pen_match:
        pen = float(pen_match.group(1).replace(",", ""))
        return round(pen / PEN_TO_USD, 2)
    return None

def parse_area(spans):
    for span in spans:
        m = re.search(r'([\d,]+)\s*m²', span)
        if m:
            return float(m.group(1).replace(",", ""))
    return None

def parse_rooms(spans):
    for span in spans:
        m = re.search(r'(\d+)\s*dorm', span, re.IGNORECASE)
        if m:
            return int(m.group(1))
    return None

def parse_baths(spans):
    for span in spans:
        m = re.search(r'(\d+)\s*ba[ñn]', span, re.IGNORECASE)
        if m:
            return int(m.group(1))
    return None

def parse_card(card):
    posting_id = card.get("data-id")
    url_path = card.get("data-to-posting", "")
    url = f"https://urbania.pe{url_path.split('?')[0]}" if url_path else None

    price_el = card.find(attrs={"data-qa": "POSTING_CARD_PRICE"})
    features_el = card.find(attrs={"data-qa": "POSTING_CARD_FEATURES"})
    location_el = card.find(attrs={"data-qa": "POSTING_CARD_LOCATION"})
    address_el = card.find(class_=re.compile(r"location-address(?!.*text)"))

    spans = [s.get_text(strip=True) for s in features_el.find_all("span")] if features_el else []
    price = parse_price(price_el.get_text(strip=True) if price_el else None)
    area = parse_area(spans)

    if not price or not area:
        return None
    if area < 20 or price <= 0:
        return None

    return {
        "id_portal": posting_id,
        "url": url,
        "precio_usd": price,
        "area_m2": area,
        "num_habitaciones": parse_rooms(spans),
        "num_banos": parse_baths(spans),
        "distrito": location_el.get_text(strip=True) if location_el else None,
        "direccion": address_el.get_text(strip=True) if address_el else None,
        "latitud": None,
        "longitud": None,
        "h3_index_8": None,
    }

async def scrape_page(browser, url):
    ua = random.choice(USER_AGENTS)
    context = await browser.new_context(
        user_agent=ua,
        viewport={"width": 1280, "height": 800},
        locale="es-PE",
    )
    page = await context.new_page()
    try:
        await page.goto(url, timeout=60000, wait_until="domcontentloaded")
        # Scroll to trigger lazy loading
        await page.evaluate("window.scrollTo(0, document.body.scrollHeight / 2)")
        await page.wait_for_timeout(3000)
        await page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
        await page.wait_for_timeout(3000)
        html = await page.content()
        soup = BeautifulSoup(html, "lxml")
        cards = soup.find_all(attrs={"data-qa": "posting PROPERTY"})
        results = []
        for card in cards:
            try:
                listing = parse_card(card)
                if listing:
                    results.append(listing)
            except Exception:
                continue
        return results
    finally:
        await context.close()

async def main():
    all_listings = []

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)

        for i in range(1, MAX_PAGES + 1):
            url = BASE_URL if i == 1 else f"{BASE_URL}?page={i}"
            print(f"Página {i}/{MAX_PAGES}: {url}")
            try:
                results = await scrape_page(browser, url)
                print(f"  → {len(results)} registros válidos")
                all_listings.extend(results)
                # Random delay between pages to avoid detection
                await asyncio.sleep(random.uniform(2, 4))
            except Exception as e:
                print(f"  → Error: {e}")
                continue

        await browser.close()

    df = pd.DataFrame(all_listings).drop_duplicates(subset=["id_portal"])
    df.to_csv("data/raw/inmuebles_raw.csv", index=False)
    print(f"\nTotal: {len(df)} registros únicos → data/raw/inmuebles_raw.csv")

if __name__ == "__main__":
    asyncio.run(main())
