import requests
from bs4 import BeautifulSoup
import json
from urllib.parse import quote
import time

cities = ["اندیشه", "ملارد","هشتگرد", "کمالشهر", "باغستان", "شهریار", "اسلامشهر", "فردیس", "مهرشهر", "کردان", "عظیمیه", "وردآورد", "شهر قدس", "اشتهارد", "پرند", "ورامین", "پاکدشت", "پیشوا", "پردیس", "رباط کریم", "لواسانات", "آبعلی", "رودهن", "بومهن", "دماوند", "فیروزکوه", "جاجرود", "پردیس"]



services = ["تعمیر گیربکس", "تعویض روغن", "برقکار خودرو", "مکانیکی", "صافکاری", "لوازم یدکی خودرو", "لاستیک فروشی", "فروشگاه لوازم خودرو", "فروشگاه موتور سیکلت", "تعمیرگاه موتور سیکلت", "کارواش", "نمایشگاه ماشین", "اتوبار", "کارواش اتوماتیک"]

results = []
for service in services:
    for city in cities:
        urls_list = []
        for page in range(1, 201):
            service_encoded = quote(service)
            city_encoded = quote(city)
            print(f"extracting Service: {service_encoded}, in city:{city_encoded} page:{page}")
            url = f"https://behtarino.com/r/{service_encoded}/{city_encoded}?page={page}"
            
            try:
                res = requests.get(url, timeout=10)
                res.raise_for_status()
            except:
                break
                
            soup = BeautifulSoup(res.text, 'html.parser')
            script_tag = soup.find('script', type='application/ld+json')
            if not script_tag:
                break
              
            try:
                data = json.loads(script_tag.string)
                if 'mainEntity' in data and 'itemListElement' in data['mainEntity'] and data['mainEntity']['itemListElement']:
                    for business in data['mainEntity']['itemListElement']:
                        url_val = business.get('item', {}).get('url')
                        if url_val:
                            urls_list.append(url_val)
                else:
                    break
            except:
                continue
                
            time.sleep(0.5)
            
        results.append({
            'service': service,
            'city': city,
            'urls': urls_list
        })

# Build final nested dictionary structure
city_services_dict = {}
for res in results:
    city = res['city']
    service = res['service']
    urls = res['urls']
    
    if city not in city_services_dict:
        city_services_dict[city] = {}
    
    city_services_dict[city][service] = urls

# print("final dictionary:")
# print(city_services_dict)

# Save to JSON file
with open('behtarino_data.json', 'w', encoding='utf-8') as f:
    json.dump(city_services_dict, f, ensure_ascii=False, indent=4)