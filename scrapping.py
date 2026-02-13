# cd C:\Users\Weronika\Desktop\Anna\bot\scrapping
# python -m venv venv
# .\venv\Scripts\activate
# python scrapping.py

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.action_chains import ActionChains
from selenium.common.exceptions import TimeoutException, NoSuchElementException, WebDriverException
import time
import csv
import re

# Konfiguracja Selenium
chrome_options = Options()
chrome_options.add_argument("--disable-gpu")
chrome_options.add_argument("--no-sandbox")
chrome_options.add_argument("--disable-dev-shm-usage")
chrome_options.add_argument("--window-size=1920,1080")
driver = webdriver.Chrome(options=chrome_options)

# Lista do przechowywania danych
developers_data = []

def accept_cookies():
    try:
        cookie_button = WebDriverWait(driver, 10).until(
            EC.element_to_be_clickable((By.CSS_SELECTOR, 'li[data-action="consent-to-all"] span.box--ci__btn-highlight'))
        )
        cookie_button.click()
        time.sleep(2)
        print("Cookies zaakceptowane.")
    except TimeoutException:
        print("Brak komunikatu o cookies lub błąd w akceptacji.")

def clean_text(text):
    """Czyści tekst z problematycznych znaków dla CSV."""
    if not text:
        return ""
    # Usuń znaki nowej linii, nadmiarowe spacje, i znaki specjalne
    text = re.sub(r'[\n\r\t]+', ' ', text.strip())
    # Zamień wielokrotne spacje na pojedyncze
    text = re.sub(r'\s+', ' ', text)
    return text

def extract_phone(block, index, page_num):
    """Wyciąga pełny numer telefonu, obsługując wiele numerów."""
    try:
        phone_short = block.find_element(By.CSS_SELECTOR, "p.phone.first span")
        phone_text = phone_short.text
        if "..." in phone_text:
            try:
                arrow = block.find_element(By.CSS_SELECTOR, "p.phone.first em.icon__common.icon-arrow-black-right")
                driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", arrow)
                time.sleep(0.5)
                ActionChains(driver).move_to_element(arrow).pause(0.5).click(arrow).perform()
                print(f"Strona {page_num}, blok {index}: Kliknięto strzałkę telefonu.")

                full_phone_div = WebDriverWait(block, 5).until(
                    EC.visibility_of_element_located((By.CSS_SELECTOR, "div.phone-wrapper.full"))
                )
                phone_elements = full_phone_div.find_elements(By.CSS_SELECTOR, "p.phone span")
                phones = [re.sub(r'[^\d+]', '', elem.text) for elem in phone_elements if elem.text]
                return ";".join(phones) if phones else "Nie udało się pobrać numeru"
            except (NoSuchElementException, TimeoutException) as e:
                print(f"Strona {page_num}, blok {index}: Błąd przy klikaniu strzałki: {e}")
                return "Nie udało się pobrać numeru"
        else:
            return re.sub(r'[^\d+]', '', phone_text)
    except NoSuchElementException:
        print(f"Strona {page_num}, blok {index}: Brak elementu telefonu.")
        return "Nie udało się pobrać numeru"

def scrape_page(page_num):
    """Scraping jednej strony."""
    url = f"https://www.nieruchomosci-online.pl/deweloperzy/?p={page_num}" if page_num > 1 else "https://www.nieruchomosci-online.pl/deweloperzy/"
    try:
        driver.get(url)
        WebDriverWait(driver, 15).until(
            EC.presence_of_all_elements_located((By.CSS_SELECTOR, "div.ag-devs-descr.agencies-descr"))
        )
        driver.execute_script("window.scrollTo(0, document.body.scrollHeight / 2);")
        time.sleep(1)
        driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        time.sleep(2)

        developer_blocks = driver.find_elements(By.CSS_SELECTOR, "div.ag-devs-descr.agencies-descr")
        print(f"Strona {page_num}: Znaleziono {len(developer_blocks)} deweloperów.")

        for index, block in enumerate(developer_blocks):
            try:
                driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", block)
                time.sleep(0.5)

                # Nazwa firmy
                name_elem = block.find_element(By.CSS_SELECTOR, "p.name.header-xs.font-bold")
                name = clean_text(name_elem.text)
                full_name = clean_text(name_elem.get_attribute("data-fullname") or name)

                # Adres
                try:
                    address_elem = block.find_element(By.CSS_SELECTOR, "p.address.body-sm")
                    address = clean_text(address_elem.text)
                except NoSuchElementException:
                    print(f"Strona {page_num}, blok {index}: Brak adresu.")
                    address = "Brak adresu"

                # Liczba inwestycji
                try:
                    counter_elem = block.find_element(By.CSS_SELECTOR, "p.counter-wrapper span.header-xs.font-bold")
                    investments = clean_text(counter_elem.text)
                except NoSuchElementException:
                    print(f"Strona {page_num}, blok {index}: Brak liczby inwestycji.")
                    investments = "Brak danych"

                # Numer telefonu
                phone = extract_phone(block, index, page_num)

                developers_data.append({
                    "Nazwa": full_name,
                    "Adres": address,
                    "Liczba inwestycji": investments,
                    "Telefon": phone
                })
                print(f"Strona {page_num}, blok {index}: Pobrano dane dla {full_name} | Adres: {address} | Inwestycje: {investments} | Telefon: {phone}")

            except NoSuchElementException as e:
                print(f"Strona {page_num}, blok {index}: Błąd w parsowaniu bloku: {e}")
                print(f"HTML bloku: {block.get_attribute('outerHTML')[:200]}...")
                continue
            except Exception as e:
                print(f"Strona {page_num}, blok {index}: Nieoczekiwany błąd: {e}")
                continue

    except TimeoutException:
        print(f"Strona {page_num}: Timeout podczas ładowania strony.")
    except WebDriverException as e:
        print(f"Strona {page_num}: Błąd WebDriver: {e}")

# Główna logika
try:
    driver.get("https://www.nieruchomosci-online.pl/deweloperzy/")
    accept_cookies()

    # Scrapuj 5 stron
    for page in range(1, 6):
        scrape_page(page)
        time.sleep(3)

    # Zapisz do CSV z poprawnym kodowaniem i separatorem
    if developers_data:
        with open('deweloperzy.csv', 'w', newline='', encoding='utf-8-sig') as file:
            writer = csv.DictWriter(file, fieldnames=["Nazwa", "Adres", "Liczba inwestycji", "Telefon"], delimiter=',')
            writer.writeheader()
            writer.writerows(developers_data)
        print(f"Scraping zakończony. Pobrano {len(developers_data)} deweloperów. Dane zapisane do 'deweloperzy.csv'.")
    else:
        print("Nie udało się pobrać żadnych danych.")

except Exception as e:
    print(f"Krytyczny błąd: {e}")

finally:
    driver.quit()