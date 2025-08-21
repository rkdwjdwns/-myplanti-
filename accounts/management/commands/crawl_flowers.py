from django.core.management.base import BaseCommand
from django.db import transaction
from django.core.files.base import ContentFile
from django.utils.text import slugify

from accounts.models import Flower, FlowerDetail

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

from bs4 import BeautifulSoup
from urllib.parse import urljoin
import requests
import re
import time


LIB_URL = 'https://www.nihhs.go.kr/usr/persnal/Flower_library.do?mc=MN0000000090'


class Command(BaseCommand):
    help = '원예원 꽃말사전 전체를 셀레니움으로 순회하며 DB에 저장합니다. (이름/꽃말/학명/내용/기르기/이미지)'

    def add_arguments(self, parser):
        parser.add_argument('--pages', type=int, default=40, help='탐색할 최대 페이지 수(대략 37~40)')
        parser.add_argument('--sleep', type=float, default=0.5, help='페이지 전환 대기(초)')

    def handle(self, *args, **opts):
        max_pages = opts['pages']
        sleep_sec = opts['sleep']

        options = Options()
        options.add_argument('--headless=new')
        options.add_argument('--no-sandbox')
        options.add_argument('--disable-gpu')
        options.add_argument('--window-size=1280,900')

        driver = webdriver.Chrome(options=options)
        created, updated = 0, 0
        try:
            driver.get(LIB_URL)

            for page in range(1, max_pages + 1):
                # 페이지 로드 대기
                WebDriverWait(driver, 15).until(EC.presence_of_element_located((By.CSS_SELECTOR, 'table tbody tr')))

                # rows는 back() 이후 stale 되므로, 인덱스로 매회 다시 찾는다
                rows_cnt = len(driver.find_elements(By.CSS_SELECTOR, 'table tbody tr'))
                self.stdout.write(self.style.NOTICE(f'페이지 {page}, 행 {rows_cnt}'))

                for idx in range(1, rows_cnt + 1):
                    try:
                        row = driver.find_element(By.CSS_SELECTOR, f'table tbody tr:nth-child({idx})')
                        tds = row.find_elements(By.CSS_SELECTOR, 'td')
                        if len(tds) < 3:
                            continue
                        date_text = tds[0].text.strip()
                        name = tds[1].text.strip()
                        meaning = tds[2].text.strip()

                        m = re.search(r'(\d+)\s*월\s*(\d+)\s*일', date_text)
                        if not m:
                            continue
                        mm, dd = int(m.group(1)), int(m.group(2))
                        mmdd = f"{mm:02d}-{dd:02d}"

                        # dataNo 파싱
                        a = tds[1].find_element(By.CSS_SELECTOR, 'a')
                        onclick = a.get_attribute('onclick') or ''
                        m2 = re.search(r"viewContent\('(\d+)'\)", onclick)
                        data_no = m2.group(1) if m2 else None

                        with transaction.atomic():
                            flower, is_created = Flower.objects.get_or_create(
                                date=mmdd,
                                defaults={'name_kr': name, 'meaning': meaning}
                            )
                            if is_created:
                                created += 1

                        if not data_no:
                            continue

                        # 상세로 이동 (JS 함수 호출)
                        driver.execute_script("viewContent(arguments[0])", data_no)
                        WebDriverWait(driver, 15).until(EC.presence_of_element_located((By.CSS_SELECTOR, 'h3')))

                        # 상세 파싱
                        html = driver.page_source
                        soup = BeautifulSoup(html, 'html.parser')

                        title = soup.select_one('h3')
                        header = title.get_text(strip=True) if title else ''
                        # 학명/꽃말/내용/기르기
                        table_rows = soup.select('table tbody tr')
                        fields = {}
                        for tr in table_rows:
                            th = tr.select_one('th')
                            td = tr.select_one('td')
                            if not th or not td:
                                continue
                            key = th.get_text(strip=True)
                            val = td.get_text('\n', strip=True)
                            fields[key] = val

                        scientific = fields.get('학 명', '').strip()
                        meaning_d = fields.get('꽃 말', '').strip()
                        content = fields.get('내 용', '').strip()
                        growing = fields.get('기르기', '').strip()
                        combined_text = "\n\n".join([
                            f"꽃말: {meaning_d}" if meaning_d else "",
                            f"내용: {content}" if content else "",
                            f"기르기: {growing}" if growing else "",
                        ]).strip()

                        # 이미지
                        img_tag = soup.select_one('#mainZone') or soup.select_one('.image_container02')
                        image_url = urljoin('https://www.nihhs.go.kr', img_tag.get('src')) if img_tag and img_tag.get('src') else None

                        with transaction.atomic():
                            # 갱신(학명/꽃말+내용+기르기 묶음으로 Meaning 컬럼에 저장)
                            flower.name_kr = name or flower.name_kr
                            if scientific:
                                flower.scientific_name = scientific
                            if combined_text:
                                flower.meaning = combined_text
                            flower.save()

                            FlowerDetail.objects.update_or_create(
                                flower=flower,
                                defaults={'content': content, 'growing': growing}
                            )

                            # 이미지 저장(없을 때만 다운로드)
                            if image_url and not flower.image:
                                try:
                                    resp = requests.get(image_url, timeout=15)
                                    if resp.status_code == 200 and resp.content:
                                        fname = f"{mmdd}_{slugify(flower.name_kr)}.jpg"
                                        flower.image.save(fname, ContentFile(resp.content), save=True)
                                except Exception:
                                    pass

                        # 뒤로가기 -> 목록
                        driver.back()
                        WebDriverWait(driver, 15).until(EC.presence_of_element_located((By.CSS_SELECTOR, 'table tbody tr')))
                        time.sleep(sleep_sec)

                    except Exception as e:
                        self.stderr.write(f"행 처리 실패(page={page}, idx={idx}): {e}")
                        # 목록 보장을 위해 복구
                        if '/Flower_today.do' in driver.current_url:
                            try:
                                driver.back()
                                WebDriverWait(driver, 10).until(EC.presence_of_element_located((By.CSS_SELECTOR, 'table tbody tr')))
                            except Exception:
                                driver.get(LIB_URL)

                # 다음 페이지로 이동
                try:
                    driver.execute_script('fn_select_List(arguments[0])', page + 1)
                    WebDriverWait(driver, 15).until(EC.presence_of_element_located((By.CSS_SELECTOR, 'table tbody tr')))
                except Exception:
                    self.stdout.write(self.style.WARNING('더 이상 페이지가 없어 종료'))
                    break

        finally:
            driver.quit()

        self.stdout.write(self.style.SUCCESS(f'완료: created={created}, updated={updated}'))


