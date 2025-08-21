from django.core.management.base import BaseCommand
from accounts.models import Flower  # 기존 모델 사용
import requests
from bs4 import BeautifulSoup
from urllib.parse import urlencode
import time

class Command(BaseCommand):
    help = "Scrape NIHHS flowers and save to DB"

    def handle(self, *args, **options):
        base_url = "https://www.nihhs.go.kr/usr/persnal/Flower_library.do"
        headers = {"User-Agent": "Mozilla/5.0"}

        for month in range(1, 13):
            for day in range(1, 32):
                date_str = f"{month:02d}-{day:02d}"
                params = {"mm": str(month), "dd": str(day)}
                url = f"{base_url}?{urlencode(params)}"

                try:
                    res = requests.get(url, headers=headers, timeout=5)
                    res.raise_for_status()
                    soup = BeautifulSoup(res.text, "html.parser")

                    # 꽃 이름
                    name_tag = soup.select_one(".flower_txt_box h4")
                    name_kr = name_tag.get_text(strip=True) if name_tag else ""

                    # 꽃말
                    meaning_tag = soup.select_one(".flower_txt_box ul li:nth-of-type(2) span")
                    meaning = meaning_tag.get_text(strip=True) if meaning_tag else ""

                    # 학명
                    sci_tag = soup.select_one(".flower_txt_box ul li:nth-of-type(1) span")
                    scientific_name = sci_tag.get_text(strip=True) if sci_tag else ""

                    # 이미지
                    img_tag = soup.select_one(".flower_img_box img")
                    img_url = img_tag["src"] if img_tag else ""

                    # DB에 저장
                    if name_kr:
                        Flower.objects.update_or_create(
                            date=date_str,
                            defaults={
                                "name_kr": name_kr,
                                "meaning": meaning,
                                "scientific_name": scientific_name,
                                "image_url": img_url
                            }
                        )
                        self.stdout.write(self.style.SUCCESS(f"✅ {date_str} {name_kr} 저장"))

                except Exception as e:
                    self.stdout.write(self.style.ERROR(f"❌ {date_str} 수집 실패: {e}"))

                time.sleep(0.5)  # 서버 부하 방지
