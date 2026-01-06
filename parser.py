import requests
from bs4 import BeautifulSoup
import csv
import time
from urllib.parse import urljoin
from tqdm import tqdm

BASE_URL = "https://www.needletravel.com/"
HEADERS = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'}

def get_soup(url):
    try:
        response = requests.get(url, headers=HEADERS, timeout=15)
        if response.status_code == 200:
            return BeautifulSoup(response.text, "html.parser")
    except Exception as e:
        print(f"\n Ошибка на {url}: {e}")
    return None

def parse_shops(city_url):
    """Парсит все магазины на странице города"""
    # Добавляем нужные тебе параметры к ссылке города
    if "?" in city_url:
        final_url = f"{city_url}&dist=100&zoom=7"
    else:
        final_url = city_url # На случай если ссылка уже полная
        
    soup = get_soup(final_url)
    if not soup: return []

    shops_data = []
    # Ищем контейнеры магазинов
    shop_containers = soup.find_all("div", class_="focal")
    
    for shop in shop_containers:
        try:
            # 1. Название и ссылка
            header_link = shop.find("div", class_="header").find("a")
            name = header_link.get_text(strip=True)
            shop_link = urljoin(BASE_URL, header_link["href"])

            # 2. Адрес и Гугл карты
            address_block = shop.find("p", class_="mb-2")
            # Убираем лишнее из текста адреса (тег small с ссылкой на карты)
            if address_block.find("small"):
                google_maps = address_block.find("small").find("a")["href"]
                address_text = address_block.get_text(separator=" ", strip=True).replace("Get Directions", "").strip()
            else:
                google_maps = "N/A"
                address_text = address_block.get_text(strip=True)

            # 3. Телефон
            phone_tag = shop.find("a", href=lambda x: x and x.startswith("tel:"))
            phone = phone_tag.get_text(strip=True) if phone_tag else "N/A"

            # 4. Чем торгуют
            merch_tag = shop.find("div", class_="footer tags")
            merch = merch_tag.get_text(strip=True).replace("Merchandise", "").strip() if merch_tag else "N/A"

            shops_data.append([name, shop_link, address_text, google_maps, phone, merch])
        except Exception:
            continue # Пропускаем битые карточки
            
    return shops_data

def main():
    # Создаем файл и пишем заголовок
    with open("needle_travel_shops.csv", "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)
        writer.writerow(["Название", "Ссылка", "Адрес", "Google Maps", "Телефон", "Товары"])

        # 1. Получаем штаты
        print("Загрузка списка штатов...")
        main_soup = get_soup(BASE_URL)
        state_cards = main_soup.find_all("div", class_="card merch_filtered")
        
        # Запускаем прогресс-бар по штатам
        for state_card in tqdm(state_cards, desc="Штаты"):
            state_link_tag = state_card.find("a", class_="text-dark")
            if not state_link_tag: continue
            
            state_url = urljoin(BASE_URL, state_link_tag["href"])
            
            # 2. Получаем города штата
            state_soup = get_soup(state_url)
            if not state_soup: continue
            
            city_cards = state_soup.find_all("div", class_="card merch_filtered")
            
            for city_card in city_cards:
                city_link_tag = city_card.find("a", class_="text-dark")
                if not city_link_tag: continue
                
                city_url = urljoin(BASE_URL, city_link_tag["href"])
                
                # 3. Парсим магазины и сразу пишем в CSV
                shops = parse_shops(city_url)
                writer.writerows(shops)
                
                # Небольшая пауза, чтобы не забанили как панка на фейс-контроле
                time.sleep(0.2)

    print("\nГотово! Данные сохранены в needle_travel_shops.csv")

if __name__ == "__main__":
    main()