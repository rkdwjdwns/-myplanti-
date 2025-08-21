from django.shortcuts import render, get_object_or_404
from django.http import JsonResponse
from django.conf import settings
from datetime import datetime
import json
import requests
import pytz
from bs4 import BeautifulSoup
from urllib.parse import urlencode, urljoin
from typing import Optional, Tuple
from types import SimpleNamespace
from .models import Flower
from django.db.models import Q
from django.views.decorators.http import require_http_methods
from django.views.decorators.csrf import csrf_exempt
from django.utils.crypto import pbkdf2
import hashlib
from django.middleware.csrf import get_token
from .models import Member, BoardPost, BoardComment
def _airplant_desc_fallback(title_kr: str, placement: Optional[str] = None) -> str:
    """Gemini 미사용/실패 시에도 노출할 친근한 설명 두 단락 텍스트 생성."""
    p1 = (
        f"{title_kr}는 공간에 싱그러움을 더해 주는 공기정화 식물이에요.\n"
        "부담스럽지 않은 초록 기운으로 분위기를 환하게 바꿔 주고, 보기만 해도 기분 전환이 되는 반가운 동반자예요."
    )
    place = placement or "창가 근처 밝은 실내"
    p2 = (
        f"배치는 {place}를 추천해요.\n"
        "직사광선은 잠시 피하고, 흙이 마르면 물을 듬뿍 주는 정도면 충분해요. 가볍게 시작하기 좋은 반려식물이에요."
    )
    return p1 + "\n\n" + p2

@csrf_exempt
@require_http_methods(["POST"])
def api_bouquet_suggest(request):
    try:
        data = json.loads(request.body.decode('utf-8'))
    except Exception:
        data = request.POST
    occasion = (data.get('occasion') or '').strip()
    tone = (data.get('tone') or '').strip()
    recipient = (data.get('recipient') or '').strip()
    budget = (data.get('budget') or '').strip()

    api_key = getattr(settings, 'GEMINI_API_KEY', None) or getattr(settings, 'API_KEY', None)
    if not api_key:
        return JsonResponse({"ok": False, "error": "no_api_key"}, status=500)

    # 예산대 분류 텍스트 생성 (서버에서 가이드 전달)
    try:
        b = int(budget or '0')
    except Exception:
        b = 0
    price_band = '소' if 10000 <= b <= 30000 else ('중' if 30000 < b <= 70000 else ('대' if b > 70000 else '소'))

    prompt = (
        "너는 플로리스트야. 아래 조건에 맞는 꽃다발을 추천해줘. 한국어로 JSON만 반환해.\n"
        f"기념일/상황: {occasion}\n분위기/컬러: {tone}\n받는 사람/관계: {recipient}\n입력 예산대: {price_band}\n"
        "출력 형식(JSON): {\n  \"concept\": \"이모지 1개 포함한 한 줄 콘셉트\",\n  \"main_flowers\": [\"장미\", \"프리지아\"],\n  \"sub_flowers\": [\"안개꽃\", \"유칼립투스\"],\n  \"colors\": [\"핑크\", \"화이트\"],\n  \"wrap\": \"권장 포장/리본 색\",\n  \"message\": \"카드 문구 예시 1문장\",\n  \"card_keywords\": [\"늘 감사합니다\", \"건강하세요\"],\n  \"price_band\": \"소|중|대 중 하나 (입력 예산대와 동일하게)\",\n  \"options\": {\"small\": \"소 예산 구성\", \"medium\": \"중 예산 구성\", \"large\": \"대 예산 구성\"}\n}\n"
        "제한: 긍정적/따뜻한 톤, 과장 금지, 이모지 최대 1개."
    )
    url = (
        "https://generativelanguage.googleapis.com/v1beta/models/"
        "gemini-2.5-flash:generateContent?key=" + api_key
    )
    payload = {"contents": [{"parts": [{"text": prompt}]}], "generationConfig": {"temperature": 0.7}}
    try:
        res = requests.post(url, headers={"Content-Type": "application/json"}, data=json.dumps(payload), timeout=20)
        data = res.json()
        text = data.get('candidates', [{}])[0].get('content', {}).get('parts', [{}])[0].get('text', '')
        start = text.find('{'); end = text.rfind('}')
        obj = json.loads(text[start:end+1]) if start != -1 and end != -1 else {}
        return JsonResponse({"ok": True, "result": obj})
    except Exception as e:
        return JsonResponse({"ok": False, "error": str(e)})

# 메인 검색 페이지
def main_search_view(request):
    is_logged_in = bool(request.session.get('member_id'))
    return render(request, 'accounts/main.html', { 'is_logged_in': is_logged_in })

# 인덱스 페이지 (홈)
def index_view(request):
    return render(request, 'accounts/index.html')

# 식물 리스트 페이지
def plant_list(request):
    plants = Flower.objects.all()
    return render(request, 'accounts/plant_list.html', {'plants': plants})

# 회원가입 페이지
def signup_view(request):
    return render(request, 'accounts/signup.html')

# 꽃 상세 검색 페이지
def flower_detail(request):
    query = request.GET.get('q', '')
    results = Flower.objects.none()  # 빈 QuerySet으로 초기화
    if query:
        # 이름(name_kr)에만 부분 일치하도록 제한
        results = Flower.objects.filter(name_kr__icontains=query)
    scraped_results = []
    if (not results.exists()) and query:
        try:
            scraped_results = _selenium_library_search_by_name(query) or []
            # 각 항목에 이미지/학명 보강 (오늘의 꽃 상세에서 가져옴)
            enriched = []
            for it in scraped_results[:5]:  # 과도한 호출 방지: 최대 5건
                detail = _scrape_today_detail(it['date_mm'], it['date_dd'])
                if detail:
                    it['image'] = detail.get('image')
                    it['scientific_name'] = detail.get('scientific_name')
                enriched.append(it)
            scraped_results = enriched
        except Exception:
            scraped_results = []
    return render(request, 'accounts/flower_detail.html', {
        'results': results,
        'query': query,
        'scraped_results': scraped_results,
    })

# 단일 꽃 상세 페이지
def flower_show(request, pk: int):
    flower = get_object_or_404(Flower, pk=pk)
    return render(request, 'accounts/flower_show.html', {
        'flower': flower
    })

# KST(대한민국 표준시) 기준 오늘의 탄생화 1개 반환
def api_today_flower(request):
    kst = pytz.timezone('Asia/Seoul')
    today = datetime.now(kst)
    mmdd = today.strftime('%m-%d')  # 08-19 형태
    md = f"{today.month}-{today.day}"  # 8-19 형태까지 허용
    candidates = {
        mmdd,
        md,
        f"{today.month:02d}-{today.day}",
        f"{today.month}-{today.day:02d}",
        f"{today.month}/{today.day}",
        f"{today.month:02d}/{today.day:02d}",
        f"{today.month}월 {today.day}일",
    }
    flower = Flower.objects.filter(date__in=candidates).first()
    if not flower:
        # 1차 폴백: 원예원(국립원예특작과학원) '오늘의 꽃' 상세 페이지 스크랩
        scrape_debug = {}
        try:
            base_url = "https://www.nihhs.go.kr/usr/persnal/Flower_today.do"
            params = {"mc": "MN0000000091", "mm": str(today.month), "dd": str(today.day)}
            url = f"{base_url}?{urlencode(params)}"
            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0 Safari/537.36",
                "Referer": base_url,
                "Accept-Language": "ko-KR,ko;q=0.9,en-US;q=0.8,en;q=0.7",
            }
            res = requests.get(url, headers=headers, timeout=8)
            res.raise_for_status()
            soup = BeautifulSoup(res.text, "html.parser")
            # 제목: h3에 '이름 (월일)' 형태
            scraped_name = None
            scraped_meaning = None
            scraped_scientific = None
            scraped_image = None
            title = soup.select_one('h3')
            if title:
                t = title.get_text(strip=True)
                if '(' in t:
                    scraped_name = t.split('(')[0].strip()
                else:
                    scraped_name = t
            # 테이블에서 '꽃 말' 행과 '학 명' 행 추출
            rows = soup.select('table tbody tr')
            for tr in rows:
                th = tr.select_one('th')
                if not th:
                    continue
                key = th.get_text(strip=True)
                td = tr.select_one('td')
                if not td:
                    continue
                val = td.get_text(strip=True)
                if key == '꽃 말':
                    scraped_meaning = val
                elif key == '학 명':
                    scraped_scientific = val
            # 이미지: 메인 이미지 선택
            img_tag = soup.select_one("#mainZone") or soup.select_one(".image_container02")
            if img_tag and img_tag.get('src'):
                scraped_image = urljoin("https://www.nihhs.go.kr", img_tag.get('src'))

            scrape_debug = {
                "url": url,
                "has_name": bool(scraped_name),
                "has_meaning": bool(scraped_meaning),
                "has_image": bool(scraped_image),
            }
            if scraped_name:
                # 이미지가 없을 경우 Gemini로만 이미지 URL 추정 시도
                if not scraped_image:
                    api_key_img = getattr(settings, 'GEMINI_API_KEY', None) or getattr(settings, 'API_KEY', None)
                    if api_key_img:
                        try:
                            prompt_img = (
                                f"꽃 이름: {scraped_name}\n"
                                "이 꽃을 대표하는 사진 한 장의 공개 정적 이미지 URL만 출력해. 응답은 순수 URL 한 줄.\n"
                                "요구사항: https, 직접 접근 가능(jpg/png), 상업적 제약 없는 공개 이미지 우선."
                            )
                            g_url = (
                                "https://generativelanguage.googleapis.com/v1beta/models/"
                                "gemini-2.5-flash:generateContent?key=" + api_key_img
                            )
                            payload_img = {"contents": [{"parts": [{"text": prompt_img}]}]}
                            g_res = requests.post(g_url, headers={"Content-Type": "application/json"}, data=json.dumps(payload_img), timeout=15)
                            g_data = g_res.json()
                            g_text = g_data.get('candidates', [{}])[0].get('content', {}).get('parts', [{}])[0].get('text', '')
                            g_text = (g_text or '').strip().split()[0]
                            if g_text.startswith('http'):
                                scraped_image = g_text
                        except Exception:
                            pass

                return JsonResponse({
                    "ok": True,
                    "date": today.strftime('%m-%d'),
                    "name": scraped_name,
                    "meaning": scraped_meaning,
                    "image": scraped_image,
                    "id": None,
                    "source": "scrape",
                    "scientific_name": scraped_scientific,
                })
        except Exception as e:
            scrape_debug["error"] = str(e)

        # 2차 폴백: Selenium으로 페이지 렌더링 후 표 파싱(헤드리스)
        try:
            sel = _scrape_nihs_with_selenium(today.month, today.day)
            if sel and sel[0]:
                scraped_name, scraped_meaning = sel
                return JsonResponse({
                    "ok": True,
                    "date": today.strftime('%m-%d'),
                    "name": scraped_name,
                    "meaning": scraped_meaning,
                    "image": None,
                    "id": None,
                    "source": "selenium",
                    "scientific_name": None,
                })
        except Exception as e:
            scrape_debug["selenium_error"] = str(e)

        # 3차 폴백: Gemini로 해당 월/일의 탄생화 정보를 조회
        api_key = getattr(settings, 'GEMINI_API_KEY', None) or getattr(settings, 'API_KEY', None)
        if not api_key:
            resp = {"ok": False, "error": "no_flower_for_today", "candidates": list(candidates)}
            if request.GET.get('debug') == '1':
                resp["scrape_debug"] = scrape_debug
            return JsonResponse(resp)
        query_date = today.strftime('%m-%d')
        prompt = (
            "너는 한국어로 답하는 도우미야. 한국 원예원/국내 관행을 우선으로 고려해서, 지정한 날짜의 탄생화를 알려줘.\n"
            f"날짜: {query_date}\n"
            "JSON으로만 답해. 필드: name(꽃 이름, 한글), meaning(꽃말), scientific_name(가능하면), image_url(가능하면 https 로 바로 열리는 jpg/png 정적 이미지 URL), source(참고 출처 간단 요약).\n"
            "예시: {\"name\":\"장미\",\"meaning\":\"사랑\",\"scientific_name\":\"Rosa hybrida\",\"image_url\":\"https://...\",\"source\":\"...\"}"
        )
        url = (
            "https://generativelanguage.googleapis.com/v1beta/models/"
            "gemini-2.5-flash:generateContent?key=" + api_key
        )
        payload = {"contents": [{"parts": [{"text": prompt}]}], "generationConfig": {"temperature": 0.4}}
        try:
            res = requests.post(url, headers={"Content-Type": "application/json"}, data=json.dumps(payload), timeout=20)
            data = res.json()
            text = data.get('candidates', [{}])[0].get('content', {}).get('parts', [{}])[0].get('text', '')
            start = text.find('{'); end = text.rfind('}')
            obj = json.loads(text[start:end+1]) if start != -1 and end != -1 else {}
            if obj.get('name'):
                image_url = obj.get('image_url') or None
                if not image_url:
                    # 이미지 없으면 단색 플레이스홀더 사용
                    image_url = f"https://placehold.co/600x400?text={obj.get('name') }"
                return JsonResponse({
                    "ok": True,
                    "date": query_date,
                    "name": obj.get('name'),
                    "meaning": obj.get('meaning'),
                    "image": image_url,
                    "id": None,
                    "source": "gemini",
                    "scientific_name": obj.get('scientific_name'),
                })
        except Exception as e:
            err = str(e)
            resp = {"ok": False, "error": "no_flower_for_today", "candidates": list(candidates)}
            if request.GET.get('debug') == '1':
                resp["scrape_debug"] = scrape_debug; resp["gemini_error"] = err
            return JsonResponse(resp)
    if not flower:
        return JsonResponse({"ok": False, "error": "no_flower_for_today"})
    image_url = None
    try:
        if getattr(flower, 'image', None):
            if flower.image:
                image_url = request.build_absolute_uri(flower.image.url)
    except Exception:
        image_url = None
    if not image_url:
        # 과거 스키마 호환: URLField 사용 데이터
        url_field = getattr(flower, 'image_url', '')
        if url_field:
            image_url = url_field
    return JsonResponse({
        "ok": True,
        "date": mmdd,
        "name": flower.name_kr,
        "meaning": flower.meaning,
        "image": image_url,
        "id": flower.pk,
        "source": "db",
    })


# 월별 꽃 데이터 반환: 해당 월의 각 일(day)에 대한 이름/이미지 간단 정보
def api_month_flowers(request):
    try:
        month_str = request.GET.get('month') or request.GET.get('mm')
        if not month_str:
            return JsonResponse({"ok": False, "error": "month_required"}, status=400)
        month = int(month_str)
        if month < 1 or month > 12:
            return JsonResponse({"ok": False, "error": "invalid_month"}, status=400)
    except Exception:
        return JsonResponse({"ok": False, "error": "invalid_month"}, status=400)

    def _parse_mm_dd(date_text: str) -> Optional[Tuple[int, int]]:
        if not date_text:
            return None
        s = str(date_text).strip()
        try:
            import re as _re
            m1 = _re.match(r"^\s*(\d{1,2})\s*[-\/]\s*(\d{1,2})\s*$", s)
            if m1:
                return int(m1.group(1)), int(m1.group(2))
            mm, dd = _parse_korean_date(s)
            if mm and dd:
                return mm, dd
        except Exception:
            pass
        return None

    days = {}
    # 데이터 수가 매우 크지 않으므로 전체를 순회하여 월/일 파싱
    for f in Flower.objects.all():
        parsed = _parse_mm_dd(getattr(f, 'date', ''))
        if not parsed:
            continue
        mm, dd = parsed
        if mm != month:
            continue
        # 이미지 URL 결정(ImageField 우선, 과거 호환 URLField 폴백)
        image_url = None
        try:
            if getattr(f, 'image', None) and f.image:
                image_url = request.build_absolute_uri(f.image.url)
        except Exception:
            image_url = None
        if not image_url:
            url_field = getattr(f, 'image_url', '')
            if url_field:
                image_url = url_field
        key = f"{dd:02d}"
        days[key] = {
            "id": f.pk,
            "name": f.name_kr,
            "image": image_url,
            "date": f"{mm:02d}-{dd:02d}",
        }

    return JsonResponse({"ok": True, "month": month, "days": days})


# ===== 간단 인증(세션) =====
def _hash_password(raw: str) -> str:
    salt = getattr(settings, 'PASSWORD_SALT', None) or 'flower_salt'
    dk = pbkdf2(raw.encode('utf-8'), salt.encode('utf-8'), 390000, 32, hashlib.sha256)
    return dk.hex()

@csrf_exempt
@require_http_methods(["POST"])
def api_signup(request):
    try:
        data = json.loads(request.body.decode('utf-8'))
    except Exception:
        data = request.POST
    name = (data.get('name') or '').strip()
    email = (data.get('email') or '').strip().lower()
    password = (data.get('password') or '').strip()
    if not name or not email or not password:
        return JsonResponse({"ok": False, "error": "missing_fields"}, status=400)
    # 이메일 도메인 화이트리스트
    allowed = {"naver.com", "gmail.com", "daum.net"}
    try:
        domain = email.split('@', 1)[1]
    except Exception:
        domain = ''
    if domain not in allowed:
        return JsonResponse({"ok": False, "error": "domain_not_allowed", "allowed": sorted(list(allowed))}, status=400)
    if Member.objects.filter(email=email).exists():
        return JsonResponse({"ok": False, "error": "email_exists"}, status=409)
    m = Member.objects.create(name=name, email=email, password=_hash_password(password))
    request.session['member_id'] = m.id
    return JsonResponse({"ok": True, "id": m.id, "name": m.name, "email": m.email})

@require_http_methods(["GET"])
def api_check_email(request):
    email = (request.GET.get('email') or '').strip().lower()
    allowed = {"naver.com", "gmail.com", "daum.net"}
    try:
        domain = email.split('@', 1)[1]
    except Exception:
        domain = ''
    domain_ok = domain in allowed
    exists = Member.objects.filter(email=email).exists() if email else False
    return JsonResponse({"ok": True, "email": email, "exists": exists, "domain_ok": domain_ok, "allowed": sorted(list(allowed))})

@csrf_exempt
@require_http_methods(["POST"])
def api_login(request):
    try:
        data = json.loads(request.body.decode('utf-8'))
    except Exception:
        data = request.POST
    email = (data.get('email') or '').strip().lower()
    password = (data.get('password') or '').strip()
    m = Member.objects.filter(email=email, password=_hash_password(password)).first()
    if not m:
        return JsonResponse({"ok": False, "error": "invalid_credentials"}, status=401)
    request.session['member_id'] = m.id
    return JsonResponse({"ok": True, "id": m.id, "name": m.name, "email": m.email})

@csrf_exempt
@require_http_methods(["POST"])
def api_logout(request):
    request.session.flush()
    return JsonResponse({"ok": True})

@require_http_methods(["GET"])
def api_me(request):
    me = _require_member(request)
    if not me:
        return JsonResponse({"ok": False, "error": "login_required"}, status=401)
    post_count = BoardPost.objects.filter(author=me).count()
    comment_count = BoardComment.objects.filter(author=me).count()
    return JsonResponse({
        "ok": True,
        "id": me.id,
        "name": me.name,
        "email": me.email,
        "post_count": post_count,
        "comment_count": comment_count,
    })
def _require_member(request):
    mid = request.session.get('member_id')
    if not mid:
        return None
    try:
        return Member.objects.get(id=mid)
    except Member.DoesNotExist:
        return None


# ===== 게시판 API =====
@require_http_methods(["GET"])
def api_posts(request):
    posts = BoardPost.objects.select_related('author').all()
    out = []
    me_id = request.session.get('member_id')
    for p in posts:
        out.append({
            'id': p.id,
            'title': p.title,
            'body': p.body[:200],
            'author': p.author.name,
            'author_id': p.author_id,
            'created_at': p.created_at.strftime('%Y-%m-%d %H:%M'),
            'is_mine': (me_id == p.author_id),
        })
    return JsonResponse({'ok': True, 'posts': out})

@require_http_methods(["GET"])
def api_post_detail(request, post_id: int):
    p = get_object_or_404(BoardPost.objects.select_related('author'), id=post_id)
    comments = BoardComment.objects.filter(post=p).select_related('author')
    me_id = request.session.get('member_id')
    return JsonResponse({
        'ok': True,
        'post': {
            'id': p.id,
            'title': p.title,
            'body': p.body,
            'author': p.author.name,
            'author_id': p.author_id,
            'created_at': p.created_at.strftime('%Y-%m-%d %H:%M'),
            'is_mine': (me_id == p.author_id),
        },
        'comments': [
            {
                'id': c.id,
                'body': c.body,
                'author': c.author.name,
                'author_id': c.author_id,
                'created_at': c.created_at.strftime('%Y-%m-%d %H:%M'),
                'is_mine': (me_id == c.author_id),
            } for c in comments
        ]
    })

@csrf_exempt
@require_http_methods(["POST"])
def api_post_create(request):
    me = _require_member(request)
    if not me:
        return JsonResponse({"ok": False, "error": "login_required"}, status=401)
    try:
        data = json.loads(request.body.decode('utf-8'))
    except Exception:
        data = request.POST
    title = (data.get('title') or '').strip()
    body = (data.get('body') or '').strip()
    if not title or not body:
        return JsonResponse({"ok": False, "error": "missing_fields"}, status=400)
    p = BoardPost.objects.create(title=title, body=body, author=me)
    return JsonResponse({"ok": True, "id": p.id})

@csrf_exempt
@require_http_methods(["DELETE"])
def api_post_delete(request, post_id: int):
    me = _require_member(request)
    if not me:
        return JsonResponse({"ok": False, "error": "login_required"}, status=401)
    p = get_object_or_404(BoardPost, id=post_id)
    if p.author_id != me.id:
        return JsonResponse({"ok": False, "error": "forbidden"}, status=403)
    p.delete()
    return JsonResponse({"ok": True})

@csrf_exempt
@require_http_methods(["POST"])
def api_post_update(request, post_id: int):
    me = _require_member(request)
    if not me:
        return JsonResponse({"ok": False, "error": "login_required"}, status=401)
    p = get_object_or_404(BoardPost, id=post_id)
    if p.author_id != me.id:
        return JsonResponse({"ok": False, "error": "forbidden"}, status=403)
    try:
        data = json.loads(request.body.decode('utf-8'))
    except Exception:
        data = request.POST
    title = (data.get('title') or '').strip() or p.title
    body = (data.get('body') or '').strip() or p.body
    p.title = title
    p.body = body
    p.save(update_fields=['title','body'])
    return JsonResponse({"ok": True})

@csrf_exempt
@require_http_methods(["POST"])
def api_comment_create(request, post_id: int):
    me = _require_member(request)
    if not me:
        return JsonResponse({"ok": False, "error": "login_required"}, status=401)
    p = get_object_or_404(BoardPost, id=post_id)
    try:
        data = json.loads(request.body.decode('utf-8'))
    except Exception:
        data = request.POST
    body = (data.get('body') or '').strip()
    if not body:
        return JsonResponse({"ok": False, "error": "missing_body"}, status=400)
    c = BoardComment.objects.create(post=p, author=me, body=body)
    return JsonResponse({"ok": True, "id": c.id})

# Gemini API로 우화/로맨스 이야기 생성
def api_flower_stories(request):
    name = request.GET.get('name', '')
    meaning = request.GET.get('meaning', '')
    if not name:
        return JsonResponse({"ok": False, "error": "name_required"}, status=400)
    api_key = getattr(settings, 'GEMINI_API_KEY', None) or getattr(settings, 'API_KEY', None)
    if not api_key:
        return JsonResponse({"ok": False, "error": "api_key_missing"}, status=500)

    prompt = (
        "너는 한국어로 글을 쓰는 작가야. 주제는 꽃.\n"
        f"꽃 이름: {name}\n꽃말: {meaning}\n"
        "요청: 아래 JSON 형식으로만 답해. 각 항목은 500자 이내.\n"
        "{\n  \"fable\": \"꽃과 관련된 재밌는 우화 이야기 1개\",\n"
        "  \"romance\": \"꽃과 사랑/로맨스 분위기의 짧은 이야기 1개\"\n}"
    )

    url = (
        "https://generativelanguage.googleapis.com/v1beta/models/"
        "gemini-2.5-flash:generateContent?key=" + api_key
    )
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.8}
    }
    try:
        res = requests.post(url, headers={"Content-Type": "application/json"}, data=json.dumps(payload), timeout=20)
        data = res.json()
        text = data.get('candidates', [{}])[0].get('content', {}).get('parts', [{}])[0].get('text', '')
        # 응답에서 JSON 추출 시도
        try:
            start = text.find('{')
            end = text.rfind('}')
            obj = json.loads(text[start:end+1]) if start != -1 and end != -1 else {}
        except Exception:
            obj = {"fable": text.strip()[:500], "romance": ""}
        return JsonResponse({"ok": True, "name": name, "meaning": meaning, **obj})
    except Exception as e:
        return JsonResponse({"ok": False, "error": str(e)})


# --- 내부 유틸: Selenium으로 원예원 표 파싱 (옵션) ---
def _scrape_nihs_with_selenium(month: int, day: int) -> Optional[Tuple[str, str]]:
    """
    헤드리스 크롬으로 원예원 꽃말사전 페이지를 렌더링 후,
    현재 월/일의 첫 행에서 (꽃이름, 꽃말) 를 반환. 실패 시 None.
    로컬에 Chrome/Chromedriver가 있어야 동작.
    """
    try:
        # 지연 임포트 (서버에 셀레니움이 없을 수 있음)
        from selenium import webdriver
        from selenium.webdriver.chrome.options import Options
        from selenium.webdriver.common.by import By
        from selenium.webdriver.support.ui import WebDriverWait
        from selenium.webdriver.support import expected_conditions as EC

        options = Options()
        options.add_argument('--headless=new')
        options.add_argument('--no-sandbox')
        options.add_argument('--disable-gpu')
        options.add_argument('--window-size=1280,800')

        driver = webdriver.Chrome(options=options)
        try:
            base = 'https://www.nihhs.go.kr/usr/persnal/Flower_library.do'
            url = f"{base}?{urlencode({'mc':'MN0000000090'})}"
            driver.get(url)

            # 월/일 드롭다운 선택
            WebDriverWait(driver, 10).until(EC.presence_of_element_located((By.CSS_SELECTOR, 'select')))
            selects = driver.find_elements(By.CSS_SELECTOR, 'select')
            if len(selects) >= 2:
                # 첫 번째: 월, 두 번째: 일 (페이지 구조 가정)
                from selenium.webdriver.support.ui import Select
                Select(selects[0]).select_by_value(str(month))
                Select(selects[1]).select_by_value(str(day))

            # 검색 버튼 클릭
            btn = driver.find_element(By.CSS_SELECTOR, 'button.btn_search') if driver.find_elements(By.CSS_SELECTOR, 'button.btn_search') else None
            if btn:
                btn.click()

            # 테이블 로드 대기 후 첫 행 읽기
            WebDriverWait(driver, 10).until(EC.presence_of_element_located((By.CSS_SELECTOR, 'table tbody tr')))
            rows = driver.find_elements(By.CSS_SELECTOR, 'table tbody tr')
            if rows:
                cols = rows[0].find_elements(By.CSS_SELECTOR, 'td')
                if len(cols) >= 3:
                    name = cols[1].text.strip()
                    meaning = cols[2].text.strip()
                    return (name, meaning)
        finally:
            driver.quit()
    except Exception:
        return None


def _selenium_library_search_by_name(name: str):
    """원예원 꽃말사전에서 검색분류=꽃이름, 검색어=name으로 조회한 표 결과를 반환.
    반환: [{"date_mm":8, "date_dd":19, "date":"08-19", "name":"색동호박", "meaning":"..."}, ...]
    """
    try:
        from selenium import webdriver
        from selenium.webdriver.chrome.options import Options
        from selenium.webdriver.common.by import By
        from selenium.webdriver.support.ui import WebDriverWait
        from selenium.webdriver.support import expected_conditions as EC
        from selenium.webdriver.support.ui import Select

        options = Options()
        options.add_argument('--headless=new')
        options.add_argument('--no-sandbox')
        options.add_argument('--disable-gpu')
        options.add_argument('--window-size=1280,900')

        driver = webdriver.Chrome(options=options)
        try:
            base = 'https://www.nihhs.go.kr/usr/persnal/Flower_library.do?mc=MN0000000090'
            driver.get(base)
            WebDriverWait(driver, 10).until(EC.presence_of_element_located((By.CSS_SELECTOR, '#searchType')))
            # 검색분류 select
            Select(driver.find_element(By.CSS_SELECTOR, '#searchType')).select_by_value('1')  # 1=꽃이름
            # 검색어 입력
            inp = driver.find_element(By.CSS_SELECTOR, '#searchWord')
            inp.clear(); inp.send_keys(name)
            # 검색 버튼 클릭 (a.btn.btnSrh)
            driver.find_element(By.CSS_SELECTOR, 'a.btn.btnSrh').click()
            WebDriverWait(driver, 10).until(EC.presence_of_element_located((By.CSS_SELECTOR, 'table tbody tr')))
            rows = driver.find_elements(By.CSS_SELECTOR, 'table tbody tr')
            out = []
            for r in rows:
                tds = r.find_elements(By.CSS_SELECTOR, 'td')
                if len(tds) >= 3:
                    date_text = tds[0].text.strip()  # 예: 8월 19일
                    nm = tds[1].text.strip()
                    meaning = tds[2].text.strip()
                    mm, dd = _parse_korean_date(date_text)
                    out.append({
                        'date_mm': mm,
                        'date_dd': dd,
                        'date': f"{mm:02d}-{dd:02d}",
                        'name': nm,
                        'meaning': meaning,
                    })
            return out
        finally:
            driver.quit()
    except Exception:
        return []


def _parse_korean_date(text: str) -> Tuple[int, int]:
    # "8월 19일" → (8, 19)
    try:
        import re
        m = re.search(r'(\d+)\s*월\s*(\d+)\s*일', text)
        if m:
            return int(m.group(1)), int(m.group(2))
    except Exception:
        pass
    return (1, 1)


def flower_by_date(request, mm: int, dd: int):
    """원예원 '오늘의 꽃' 상세 페이지를 스크랩하여 템플릿으로 렌더링."""
    data = _scrape_today_detail(mm, dd)
    if not data:
        return render(request, 'accounts/flower_detail.html', {
            'results': Flower.objects.none(),
            'query': f'{mm:02d}-{dd:02d}',
            'scraped_results': [],
        })
    # 기존 템플릿을 재활용: image_url을 별도로 전달
    ns = SimpleNamespace(
        name_kr=data.get('name'),
        meaning=data.get('meaning'),
        scientific_name=data.get('scientific_name'),
        date=f'{mm:02d}-{dd:02d}',
        image=None,
    )
    return render(request, 'accounts/flower_show.html', {
        'flower': ns,
        'image_url': data.get('image'),
    })


def _scrape_today_detail(mm: int, dd: int) -> Optional[dict]:
    try:
        base_url = "https://www.nihhs.go.kr/usr/persnal/Flower_today.do"
        params = {"mc": "MN0000000091", "mm": str(mm), "dd": str(dd)}
        url = f"{base_url}?{urlencode(params)}"
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0 Safari/537.36",
            "Referer": base_url,
            "Accept-Language": "ko-KR,ko;q=0.9,en-US;q=0.8,en;q=0.7",
        }
        res = requests.get(url, headers=headers, timeout=8)
        res.raise_for_status()
        soup = BeautifulSoup(res.text, 'html.parser')
        title = soup.select_one('h3')
        name = title.get_text(strip=True).split('(')[0].strip() if title else None
        meaning = None
        scientific = None
        rows = soup.select('table tbody tr')
        for tr in rows:
            th = tr.select_one('th'); td = tr.select_one('td')
            if not th or not td:
                continue
            key = th.get_text(strip=True)
            val = td.get_text(strip=True)
            if key == '꽃 말':
                meaning = val
            elif key == '학 명':
                scientific = val
        img_tag = soup.select_one('#mainZone') or soup.select_one('.image_container02')
        image = urljoin('https://www.nihhs.go.kr', img_tag.get('src')) if img_tag and img_tag.get('src') else None
        return {"name": name, "meaning": meaning, "scientific_name": scientific, "image": image}
    except Exception:
        return None


# === 공기정화식물 추천 ===
def api_airplant_random(request):
    """원예원 공기정화식물 목록에서 무작위 1개를 추천.
    반환: { ok, title, image, placement, view_url }
    """
    try:
        # 0) 로컬 저장 HTML 우선 사용(요청자 제공 파일)
        try:
            import os
            from lxml import html as _lh
            base_file = os.path.join(os.getcwd(), '공기정화식물 목록 _ 공기정화식물 _ 치유·도시농업 _ 홈 _ 국립원예특작과학원2.html')
            if os.path.exists(base_file):
                with open(base_file, 'r', encoding='utf-8') as fp:
                    doc = fp.read()
                tree = _lh.fromstring(doc)
                # XPATH(상세)에서 배치/제목 추출
                xp_place = "/html/body/div[2]/div[1]/div/div/div[1]/form[2]/div/div/table/tbody/tr[3]/td/div/div/div/p[3]"
                place_nodes = tree.xpath(xp_place)
                title_node = tree.xpath('//h3/text()')
                placement = ''
                if place_nodes:
                    placement = (place_nodes[0].text_content() if hasattr(place_nodes[0], 'text_content') else str(place_nodes[0])).strip()
                raw_title = (title_node[0].strip() if title_node else '공기정화식물')
                # 한글 이름만 추출
                try:
                    import re as _re
                    m = _re.search(r"([가-힣\s]+)", raw_title or '')
                    title_kr = (m.group(1).strip() if m else (raw_title or '')).replace('\xa0',' ')
                except Exception:
                    title_kr = raw_title
                # Gemini 설명 생성 후 즉시 반환
                desc = None
                try:
                    api_key = getattr(settings, 'GEMINI_API_KEY', None) or getattr(settings, 'API_KEY', None)
                    if api_key:
                        prompt = (
                            "너는 공기정화 식물 큐레이터야. 답변은 한국어로, 따뜻하고 친근한 말투로 2~3문장만 써줘.\n"
                            f"식물 이름: {title_kr}\n"
                            "형식: 두 단락으로 작성하고, 단락 사이에 빈 줄 1개를 넣어 가독성을 높여.\n"
                            "1단락: 이 식물이 주는 긍정적인 효과(공기 정화, 기분 전환, 인테리어 포인트 등) 소개.\n"
                            "2단락: 집/사무실 중 어울리는 배치 장소 1~2곳을 추천하고, 간단한 이유를 덧붙여줘.\n"
                            "제한: 과장/의학적 단정 금지, 마크업 금지, 이모지는 최대 1개."
                        )
                        url = (
                            "https://generativelanguage.googleapis.com/v1beta/models/"
                            "gemini-2.5-flash:generateContent?key=" + api_key
                        )
                        payload = {"contents": [{"parts": [{"text": prompt}]}], "generationConfig": {"temperature": 0.7}}
                        _r = requests.post(url, headers={"Content-Type": "application/json"}, data=json.dumps(payload), timeout=15)
                        _d = _r.json()
                        desc = _d.get('candidates', [{}])[0].get('content', {}).get('parts', [{}])[0].get('text', '')
                except Exception:
                    desc = None
                if not desc:
                    desc = _airplant_desc_fallback(title_kr, placement)
                return JsonResponse({'ok': True, 'title': title_kr, 'desc': desc, 'placement': placement or None, 'source': 'local_html'})
        except Exception:
            pass

        base_url = "https://www.nihhs.go.kr/usr/persnal/Air.do"
        params = {"t_cd": "6", "mc": "MN0000000087"}
        url = f"{base_url}?{urlencode(params)}"
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0 Safari/537.36",
            "Accept-Language": "ko-KR,ko;q=0.9",
        }
        res = requests.get(url, headers=headers, timeout=8)
        res.raise_for_status()
        soup = BeautifulSoup(res.text, 'html.parser')
        # 사용자가 준 XPATH로 우선 파싱(가능하면 lxml), 실패 시 CSS/bs4 보조
        items = []
        try:
            from lxml import html as _lh
            tree = _lh.fromstring(res.text)
            rows = tree.xpath('/html/body/div[2]/div[1]/div/div/div[1]/form[2]/div[2]/div/table/tbody/tr')
            for r in rows:
                # 두번째 td 혹은 첫번째 td 안의 a
                links = r.xpath('.//a')
                if not links:
                    continue
                a = links[0]
                onclick = a.attrib.get('onclick', '')
                import re
                m = re.search(r"viewContent\('(\d+)'\)", onclick)
                data_no = m.group(1) if m else None
                title = (a.text_content() or '').strip()
                if data_no:
                    items.append({"title": title, "data_no": data_no})
        except Exception:
            # bs4 폴백
            form_list = soup.select('form')
            if len(form_list) >= 2:
                tbody = form_list[1].select_one('div div table tbody') or form_list[1].find('tbody')
                if tbody:
                    for r in tbody.select('tr'):
                        a = r.select_one('a')
                        if not a:
                            continue
                        onclick = a.get('onclick', '')
                        import re
                        m = re.search(r"viewContent\('(\d+)'\)", onclick)
                        data_no = m.group(1) if m else None
                        title = a.get_text(strip=True)
                        if data_no:
                            items.append({"title": title, "data_no": data_no})
        import random
        if not items:
            # 스크랩 실패 시에도 제목을 정해 Gemini 설명 생성
            fallback_titles = ["파키라", "페페로미아", "제라니움", "산세베리아", "스파티필럼"]
            title_kr = random.choice(fallback_titles)
            # Gemini 설명 생성
            desc = None
            try:
                api_key = getattr(settings, 'GEMINI_API_KEY', None) or getattr(settings, 'API_KEY', None)
                if api_key:
                    prompt = (
                        "너는 공기정화 식물 큐레이터야. 답변은 한국어로, 따뜻하고 친근한 말투로 2~3문장만 써줘.\n"
                        f"식물 이름: {title_kr}\n"
                        "형식: 두 단락으로 작성하고, 단락 사이에 빈 줄 1개를 넣어 가독성을 높여.\n"
                        "1단락: 이 식물이 주는 긍정적인 효과 소개.\n"
                        "2단락: 어울리는 배치 장소 1~2곳 추천과 이유.\n"
                        "제한: 과장 금지, 마크업 금지, 이모지 최대 1개."
                    )
                    url = (
                        "https://generativelanguage.googleapis.com/v1beta/models/"
                        "gemini-2.5-flash:generateContent?key=" + api_key
                    )
                    payload = {"contents": [{"parts": [{"text": prompt}]}], "generationConfig": {"temperature": 0.7}}
                    _r = requests.post(url, headers={"Content-Type": "application/json"}, data=json.dumps(payload), timeout=15)
                    _d = _r.json()
                    desc = _d.get('candidates', [{}])[0].get('content', {}).get('parts', [{}])[0].get('text', '')
            except Exception:
                desc = None
            if not desc:
                desc = _airplant_desc_fallback(title_kr, None)
            return JsonResponse({"ok": True, "title": title_kr, "desc": desc, "placement": None, "source": "fallback"})
        pick = random.choice(items)
        title = pick["title"]
        data_no = pick["data_no"]

        # 상세 페이지(이미지 포함) 요청
        detail_url = "https://www.nihhs.go.kr/usr/persnal/AirView.do"
        # 목록 폼에는 hidden mc 값이 함께 전달됨. 같이 넘겨야 상세가 정상 반환됨.
        form = {"dataNo": data_no, "mc": "MN0000000087"}
        detail_headers = dict(headers)
        detail_headers["Referer"] = url
        detail_res = requests.post(detail_url, headers=detail_headers, data=form, timeout=10)
        detail_res.raise_for_status()
        dsoup = BeautifulSoup(detail_res.text, 'html.parser')
        # 상세 페이지의 실제 식물 이미지는 파일서버 경로(/cmm/fms/getImage.do)를 사용함.
        # 헤더 로고(/nihhs/images/...)가 선택되지 않도록 필터링한다.
        # 콘텐츠 본문 이미지 우선: 파일서버 경로(/cmm/fms/getImage.do)
        img_tag = None
        for im in dsoup.select('img'):
            src = (im.get('src') or '')
            if '/cmm/fms/getImage.do' in src:
                img_tag = im
                break
        if not img_tag:
            img_tag = (
                dsoup.select_one('#mainZone') or
                dsoup.select_one('.image_container02')
            )
        if not img_tag:
            # 마지막 보강: 로고/아이콘이 아닌 첫 번째 콘텐츠 이미지 선택
            blacklist = (
                '/nihhs/images', '/usr/image', '/usr/images', '/usr/image/common',
                'logo', 'ico', 'icon', '/favicon', 'btn-', 'banner', 'sns', 'twitter', 'facebook'
            )
            for im in dsoup.select('img'):
                src = im.get('src') or ''
                if not src:
                    continue
                if any(b in src for b in blacklist):
                    continue
                img_tag = im
                break
        image_url = urljoin('https://www.nihhs.go.kr', img_tag.get('src')) if img_tag and img_tag.get('src') else None

        # 제공된 XPATH로 폴백 시도 (lxml 사용)
        if True:  # 강제적으로 XPATH 우선 시도
            try:
                from lxml import html as _lh
                tree = _lh.fromstring(detail_res.text)
                xp_img = "/html/body/div[2]/div[1]/div/div/div[1]/form[2]/div/div/table/tbody/tr[3]/td/div/div/div/div[1]/img/@src"
                vals = tree.xpath(xp_img) or tree.xpath("//form[2]//table//tr[3]//img/@src")
                if vals:
                    image_url = urljoin('https://www.nihhs.go.kr', vals[0])
                xp_place = "/html/body/div[2]/div[1]/div/div/div[1]/form[2]/div/div/table/tbody/tr[3]/td/div/div/div/p[3]"
                nodes = tree.xpath(xp_place) or tree.xpath("//form[2]//table//tr[3]//p[3]")
                if nodes:
                    txt = nodes[0].text_content().strip()
                    import re
                    m = re.search(r"추천\s*:\s*([^\n]+)", txt)
                    placement = (m.group(1) if m else txt).strip()
            except Exception:
                pass
        # 배치 추천 파싱: "공기정화 효과에 따른 생활공간 배치 추천 : OO" 패턴
        placement = None
        try:
            text = dsoup.get_text('\n', strip=True)
            import re
            m = re.search(r'공기정화\s*효과에\s*따른\s*생활공간\s*배치\s*추천\s*:\s*([^\s\n·]+)', text)
            if m:
                placement = m.group(1)
        except Exception:
            placement = None
        # 한글 이름만 추출
        try:
            import re as _re
            m = _re.search(r"([가-힣\s]+)", title or '')
            title_kr = (m.group(1).strip() if m else (title or '')).replace('\xa0',' ')
        except Exception:
            title_kr = title

        # Gemini로 친근한 설명 생성 (2~3문장, 한국어, 긍정적 톤 + 배치 추천)
        desc = None
        try:
            api_key = getattr(settings, 'GEMINI_API_KEY', None) or getattr(settings, 'API_KEY', None)
            if api_key:
                prompt = (
                    "너는 공기정화 식물 큐레이터야. 답변은 한국어로, 따뜻하고 친근한 말투로 2~3문장만 써줘.\n"
                    f"식물 이름: {title_kr}\n"
                    "형식: 두 단락으로 작성하고, 단락 사이에 빈 줄 1개를 넣어 가독성을 높여.\n"
                    "1단락: 이 식물이 주는 긍정적인 효과(공기 정화, 기분 전환, 인테리어 포인트 등) 소개.\n"
                    "2단락: 집/사무실 중 어울리는 배치 장소 1~2곳을 추천하고, 간단한 이유를 덧붙여줘.\n"
                    "제한: 과장/의학적 단정 금지, 마크업 금지, 이모지는 최대 1개."
                )
                url = (
                    "https://generativelanguage.googleapis.com/v1beta/models/"
                    "gemini-2.5-flash:generateContent?key=" + api_key
                )
                payload = {"contents": [{"parts": [{"text": prompt}]}], "generationConfig": {"temperature": 0.7}}
                res = requests.post(url, headers={"Content-Type": "application/json"}, data=json.dumps(payload), timeout=15)
                data = res.json()
                desc = data.get('candidates', [{}])[0].get('content', {}).get('parts', [{}])[0].get('text', '')
        except Exception:
            desc = None
        if not desc:
            desc = _airplant_desc_fallback(title_kr, placement)

        return JsonResponse({
            "ok": True,
            "title": title_kr,
            "desc": desc,
            "placement": placement,
            "source": "airplant_list",
        })
    except Exception:
        # 최후 폴백: 데모 데이터로라도 노출
        demo = [
            {"title": "파키라(Guiana chestnut)", "image": "https://img.freepik.com/free-photo/green-pachira-aquatica-plant_53876-106160.jpg", "placement": "거실"},
            {"title": "페페로미아(Peperomia)", "image": "https://img.freepik.com/free-photo/green-houseplant-white-pot_1232-3210.jpg", "placement": "사무실"},
            {"title": "제라니움(geranium)", "image": "https://img.freepik.com/free-photo/beautiful-red-geranium-plant_181624-12388.jpg", "placement": "베란다"},
        ]
        import random
        pick = random.choice(demo)
        return JsonResponse({"ok": True, **pick, "source": "demo"})
