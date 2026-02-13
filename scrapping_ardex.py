# cd C:\Users\Weronika\Desktop\Anna\bot\scrapping_ardex
# python -m venv venv
# .\venv\Scripts\activate
# python scrapping_ardex.py

import requests
from bs4 import BeautifulSoup
import json
import time
from typing import Dict, List, Optional

# Konfiguracja
BASE_URL = "https://ardex.pl"
CATEGORIES = {
    "Stan surowy": f"{BASE_URL}/pl/produkty/stan-surowy/",
    "Gruntowanie": f"{BASE_URL}/pl/produkty/gruntowanie/",
    "Wyrównanie posadzki": f"{BASE_URL}/pl/produkty/wyrownanie-posadzki/",
    "Powłoki posadzkowe": f"{BASE_URL}/pl/produkty/powloki-posadzkowe/",
    "Uszczelnienia podplytkowe": f"{BASE_URL}/pl/produkty/uszczelnienia-podplytkowe/",
    "Klejenie płytek i kamienia": f"{BASE_URL}/pl/produkty/klejenie-plytek-i-kamienia/",
    "Fugowanie": f"{BASE_URL}/pl/produkty/fugowanie/",
    "Klejenie podłóg": f"{BASE_URL}/pl/produkty/klejenie-podlog/",
    "Szpachlowanie ścian": f"{BASE_URL}/pl/produkty/szpachlowanie-scian/"
}
HEADERS = {"User-Agent": "Mozilla/5.0"}
DELAY = 1  # Sekundy między żądaniami
OUTPUT_FILE = "ardex_products.json"

# Funkcja pomocnicza do pobierania strony
def fetch_page(url: str) -> Optional[BeautifulSoup]:
    try:
        response = requests.get(url, headers=HEADERS)
        response.raise_for_status()
        return BeautifulSoup(response.content, "html.parser")
    except requests.RequestException as e:
        print(f"Błąd podczas pobierania {url}: {e}")
        return None

# Funkcja do pobierania szczegółów produktu
def scrape_product_details(product_url: str, category: str) -> Dict:
    soup = fetch_page(product_url)
    if not soup:
        return {"url": product_url, "category": category, "error": "Nie udało się pobrać strony"}

    # Nazwa produktu
    name_elem = soup.find("h1", itemprop="name")
    name = name_elem.text.strip() if name_elem else "Brak nazwy"

    # Opis produktu
    desc_elem = soup.find("p", class_="product-description")
    description = desc_elem.text.strip() if desc_elem else "Brak opisu"

    # Obraz produktu
    image_elem = soup.find("img", class_="wp-post-image")
    image_url = image_elem["src"] if image_elem and "src" in image_elem.attrs else ""
    image_alt = image_elem["alt"] if image_elem and "alt" in image_elem.attrs else name

    # Dane techniczne i informacje
    technical_data = []
    for tab_id in ["tab_1", "tab_2"]:  # "Informacje" i "Dane Techniczne"
        tab = soup.find("li", id=tab_id)
        if tab:
            content = tab.find("div", class_="tab-columns")
            if content:
                technical_data.append(content.get_text(strip=True, separator="\n"))
    technical_data_str = "\n".join(technical_data).strip()

    # Pliki do pobrania
    downloads = []
    downloads_tab = soup.find("li", id="tab_3")
    if downloads_tab:
        downloads_content = downloads_tab.find("div", class_="tab-columns")
        if downloads_content:
            for link in downloads_content.find_all("a", href=True):
                downloads.append({"name": link.text.strip(), "url": link["href"]})

    return {
        "category": category,
        "url": product_url,
        "name": name,
        "description": description,
        "technical_data": technical_data_str,
        "image": {"url": image_url, "alt": image_alt},
        "downloads": downloads
    }

# Główna funkcja scrapingu
def scrape_ardex_products() -> List[Dict]:
    all_products = []
    seen_urls = set()  # Zbiór do śledzenia unikalnych URL-i

    for category, category_url in CATEGORIES.items():
        print(f"Scraping kategorii: {category} ({category_url})")
        soup = fetch_page(category_url)
        if not soup:
            continue

        # Znajdź listę produktów
        product_list = soup.find("div", class_="row row-match-height")
        if not product_list:
            print(f"Nie znaleziono listy produktów w kategorii {category}")
            continue

        product_items = product_list.find_all("li", class_=["col-xs-6", "col-sm-6", "col-md-4", "col-lg-3"])
        for item in product_items:
            product_link = item.find("a", class_="thumbnail")
            if product_link and "href" in product_link.attrs:
                product_url = product_link["href"]
                if product_url in seen_urls:
                    continue  # Pomijaj duplikaty
                seen_urls.add(product_url)

                print(f"Scraping produktu: {product_url}")
                product = scrape_product_details(product_url, category)
                all_products.append(product)
                time.sleep(DELAY)

    return all_products

# Zapis do pliku JSON
def save_to_json(data: List[Dict], filename: str):
    with open(filename, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=4)
    print(f"Zakończono scraping. Wyniki zapisano w {filename}")

# Uruchomienie
if __name__ == "__main__":
    products = scrape_ardex_products()
    save_to_json(products, OUTPUT_FILE)