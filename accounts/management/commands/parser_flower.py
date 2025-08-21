from django.core.management.base import BaseCommand
from django.db import transaction
from accounts.models import Flower, FlowerDetail

from bs4 import BeautifulSoup
from urllib.parse import urljoin
import re


class Command(BaseCommand):
    help = "원예원 꽃말사전 HTML(오프라인 파일)에서 꽃 데이터(이름/꽃말/내용/기르기/이미지)를 파싱해 DB 저장"

    def add_arguments(self, parser):
        parser.add_argument('--html', required=True, help='다운로드한 꽃말사전 HTML 파일 경로(Flower_library)')
        parser.add_argument('--detail', required=False, help='다운로드한 오늘의 꽃 상세 HTML 파일 경로(Flower_today)')

    def handle(self, *args, **opts):
        path = opts['html']
        detail_path = opts.get('detail')

        with open(path, 'r', encoding='utf-8') as f:
            soup = BeautifulSoup(f.read(), 'html.parser')

        # 테이블 행에서 (월일, 이름, 꽃말) 파싱
        rows = soup.select('table tbody tr')
        created, updated = 0, 0

        for r in rows:
            tds = r.select('td')
            if len(tds) < 3:
                continue
            date_text = tds[0].get_text(strip=True)  # 예: 8월 19일
            name = tds[1].get_text(strip=True)
            meaning = tds[2].get_text(strip=True)

            m = re.search(r'(\d+)\s*월\s*(\d+)\s*일', date_text)
            if not m:
                continue
            mm, dd = int(m.group(1)), int(m.group(2))
            date_mmdd = f"{mm:02d}-{dd:02d}"

            with transaction.atomic():
                obj, is_created = Flower.objects.get_or_create(
                    date=date_mmdd,
                    defaults={
                        'name_kr': name,
                        'meaning': meaning,
                    }
                )
                if not is_created:
                    # 갱신
                    dirty = False
                    if not obj.name_kr:
                        obj.name_kr = name; dirty = True
                    if not obj.meaning:
                        obj.meaning = meaning; dirty = True
                    if dirty:
                        obj.save(update_fields=['name_kr', 'meaning'])
                        updated += 1
                    else:
                        updated += 0
                else:
                    created += 1

        self.stdout.write(self.style.SUCCESS(f"기본 저장 완료: created={created}, updated={updated}"))

        if not detail_path:
            self.stdout.write(self.style.WARNING("상세 HTML(--detail) 미지정: 내용/기르기/이미지는 저장하지 않음"))
            return

        with open(detail_path, 'r', encoding='utf-8') as f:
            dsoup = BeautifulSoup(f.read(), 'html.parser')

        # 상세 페이지: 제목(h3), 표('꽃 말','학 명','내 용','기르기') 및 메인 이미지
        title = dsoup.select_one('h3')
        flower_name = title.get_text(strip=True).split('(')[0].strip() if title else None

        rows = dsoup.select('table tbody tr')
        detail_map = {}
        for tr in rows:
            th = tr.select_one('th'); td = tr.select_one('td')
            if not th or not td:
                continue
            key = th.get_text(strip=True)
            val = td.get_text('\n', strip=True)
            detail_map[key] = val

        img_tag = dsoup.select_one('#mainZone')
        image_url = None
        if img_tag and img_tag.get('src'):
            image_url = urljoin('https://www.nihhs.go.kr', img_tag.get('src'))

        # Flower 매칭: 이름이 같은 레코드를 찾아 상세 저장(오늘의 꽃 상세는 단일 항목 기준)
        if flower_name:
            try:
                obj = Flower.objects.filter(name_kr__icontains=flower_name).first()
                if obj:
                    FlowerDetail.objects.update_or_create(
                        flower=obj,
                        defaults={
                            'content': detail_map.get('내 용', ''),
                            'growing': detail_map.get('기르기', ''),
                        }
                    )
                    self.stdout.write(self.style.SUCCESS(f"상세 저장: {obj.name_kr}"))
                else:
                    self.stdout.write(self.style.WARNING(f"상세 매칭 실패: {flower_name}"))
            except Exception as e:
                self.stdout.write(self.style.ERROR(f"상세 저장 오류: {e}"))


