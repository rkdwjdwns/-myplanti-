// 월별 탄생화 샘플정보
const BIRTH_FLOWERS = {
  1: { name: '수선화', lang: '자존심', img: 'https://i.imgur.com/HptHyfX.png' },
  2: { name: '제비꽃', lang: '겸손', img: 'https://i.imgur.com/RMvl1ao.png' },
  3: { name: '프리지아', lang: '천진난만', img: 'https://i.imgur.com/rHsvHQY.png' },
  4: { name: '데이지', lang: '순수', img: 'https://i.imgur.com/dPCjj3l.png' },
  5: { name: '작약', lang: '부끄러움', img: 'https://i.imgur.com/koNNnjo.png' },
  6: { name: '장미', lang: '열정', img: 'https://i.imgur.com/2x7kIjQ.png' },
  7: { name: '수국', lang: '변덕', img: 'https://i.imgur.com/UikLffw.png' },
  8: { name: '글라디올러스', lang: '진실한 사랑', img: "/static/accounts/img/birth/글라디올러스.jpg" },
  9: { name: '다알리아', lang: '화려함', img: 'https://i.imgur.com/05VuqB0.png' },
  10:{ name: '코스모스', lang: '순정', img: 'https://i.imgur.com/ZnAVyWK.png' },
  11:{ name: '국화', lang: '진실', img: 'https://i.imgur.com/9G8GA7j.png' },
  12:{ name: '포인세티아', lang: '행복', img: 'https://i.imgur.com/2TSXiYh.png' }
};

// 월 탄생화 표시 영역 제거됨




/* ===== 탭 전환 ===== */
const tabs = document.querySelectorAll('.tab');
const panels = {
  home:     document.getElementById('home'),
  reco:     document.getElementById('panel-reco'),
  shops:    document.getElementById('panel-shops'),
  board:    document.getElementById('panel-board'),
  calendar: document.getElementById('panel-calendar'),
  mypage:   document.getElementById('panel-mypage')
};

function setActiveTab(target){
  // 메인 탭은 내부적으로 추천 패널을 보여주되, 스크롤은 최상단으로
  const effective = (target==='home' ? 'reco' : target);
  tabs.forEach(t => t.setAttribute('aria-selected', String(t.dataset.target===target)));
  Object.entries(panels).forEach(([key, el])=>{
    if(key!=='home') el.classList.toggle('active', key===effective);
  });
  if(target==='home'){
    window.scrollTo({top:0,behavior:'smooth'});
  } else {
    const top = document.querySelector('main').offsetTop - 8;
    window.scrollTo({top, behavior:'smooth'});
  }
  const activeBtn = [...tabs].find(t=>t.dataset.target===target);
  activeBtn && activeBtn.focus({preventScroll:true});
}

tabs.forEach(t => {
  if (t.dataset.target) t.addEventListener('click', () => setActiveTab(t.dataset.target));
});

document.querySelector('.tabs').addEventListener('keydown', (e)=>{
  const list = [...tabs].filter(t=>t.dataset.target); // 로그아웃 버튼 제외
  const idx = list.findIndex(t=>t.getAttribute('aria-selected')==='true');
  if(e.key==='ArrowRight'){ e.preventDefault(); list[(idx+1)%list.length].click(); }
  if(e.key==='ArrowLeft'){  e.preventDefault(); list[(idx-1+list.length)%list.length].click(); }
  if(e.key==='Home'){ e.preventDefault(); list[0].click(); }
  if(e.key==='End'){  e.preventDefault(); list[list.length-1].click(); }
});

// 히어로 버튼 → 추천으로 스크롤
document.addEventListener('DOMCONTLoaded', ()=> setActiveTab('reco')); 

/* ===== 데모 데이터 ===== */
const PLANTS = [
  {id:1, name:'장미(핑크)', meaning:'감사, 설렘', water:'적당히', light:'밝음',
   img:'https://images.unsplash.com/photo-1501004318641-b39e6451bec6?q=80&w=1200&auto=format&fit=crop'},
  {id:2, name:'라넌큘러스', meaning:'매력, 우아', water:'적당히', light:'밝음',
   img:'https://images.unsplash.com/photo-1614850715855-2a0e9f4e1c01?q=80&w=1200&auto=format&fit=crop'},
  {id:3, name:'수국', meaning:'변함없는 사랑', water:'자주', light:'간접광',
   img:'https://images.unsplash.com/photo-1509043759401-136742328bb3?q=80&w=1200&auto=format&fit=crop'},
];

/* ===== 추천 렌더 ===== */
function renderReco(){
  const grid = document.getElementById('recoGrid');
  grid.innerHTML = PLANTS.map(p=>`
    <article class="card">
      <img src="${p.img}" alt="${p.name}">
      <div class="b">
        <strong>${p.name}</strong>
        <div class="muted">꽃말: ${p.meaning}</div>
        <div class="muted" style="font-size:12px">물주기 ${p.water} · 빛 ${p.light}</div>
      </div>
      <div class="b">
        <button class="btn-ghost" data-like="${p.id}">☆ 즐겨찾기</button>
      </div>
    </article>
  `).join('');
  grid.querySelectorAll('[data-like]').forEach(b=>b.onclick=()=>addFavorite(+b.dataset.like));
}

/* ===== 즐겨찾기 / 로컬 스토리지 ===== */
const LS = {
  get(k, d){ try{return JSON.parse(localStorage.getItem(k)) ?? d}catch{ return d } },
  set(k, v){ localStorage.setItem(k, JSON.stringify(v)) }
};

function addFavorite(id){
  const fav = LS.get('favorites', []);
  if(!fav.includes(id)) fav.push(id);
  LS.set('favorites', fav);
  updateMypage();
  alert('즐겨찾기에 추가되었습니다.');
}

function updateMypage(){
  // 닉네임/이메일 채우기(가능한 경우)
  try{
    fetch('/api/auth/me/')
      .then(r=>r.json())
      .then(d=>{
        if(d && d.ok){
          const nameEl = document.getElementById('myName');
          const emailEl = document.getElementById('myEmail');
          if(nameEl) nameEl.textContent = d.name || '닉네임';
          if(emailEl) emailEl.textContent = d.email || '';
          const cntP = document.getElementById('cntPost');
          const cntC = document.getElementById('cntComment');
          if(cntP) cntP.textContent = d.post_count;
          if(cntC) cntC.textContent = d.comment_count;
        }
      }).catch(()=>{});
  }catch{}

  // 추가 집계는 불필요(서버에서 제공)
}

/* ===== 꽃집 검색 (데모 필터) ===== */
document.getElementById('findShop')?.addEventListener('click', ()=>{
  const area = document.getElementById('shopArea').value.trim();
  const key  = document.getElementById('shopKey').value.trim();
  const mock = [
    {name:'꽃담 플라워', area:'강남구', tags:['드라이플라워','꽃다발']},
    {name:'라벤더샵',   area:'마포구', tags:['꽃다발']},
    {name:'데이지 공방', area:'강남구', tags:['프리저브드','드라이플라워']},
    {name:'포레스트',    area:'송파구', tags:['꽃바구니']},
  ];
  const hit = mock.filter(s => (!area || s.area.includes(area)) && (!key || s.tags.join(',').includes(key)));
  const wrap = document.getElementById('shopResult');
  wrap.innerHTML = hit.length
    ? hit.map(s => `
      <article class="card">
        <div class="b">
          <strong>${s.name}</strong>
          <div class="muted">${s.area} · ${s.tags.join(', ')}</div>
          <div style="margin-top:8px">
            <button class="btn-ghost" type="button">상세 보기</button>
          </div>
        </div>
      </article>
    `).join('')
    : `<p class="muted">검색 결과가 없습니다.</p>`;
});

// 기존 꽃집 검색 초기화 버튼 제거 → 꽃다발 추천 초기화로 대체됨
// 새 폼에 맞춰 버튼 핸들러 교체
function renderBouquetResult(r){
  const box = document.getElementById('bouquetResult');
  if(!box) return;
  const chosen = (r.price_band||'').trim();
  let chosenText = '';
  if(chosen==='소') chosenText = r.options?.small||'';
  else if(chosen==='중') chosenText = r.options?.medium||'';
  else chosenText = r.options?.large||'';
  box.innerHTML = `
    <article class="card">
      <div class="b">
        <strong>${r.concept||'추천 꽃다발'}</strong>
        <div style="margin-top:6px" class="muted">메인: ${(r.main_flowers||[]).join(', ')} · 서브: ${(r.sub_flowers||[]).join(', ')}</div>
        <div style="margin-top:6px">컬러: ${(r.colors||[]).join(', ')} · 포장: ${r.wrap||''}</div>
        <div style="margin-top:8px;white-space:pre-wrap">${r.message||''}</div>
        ${(r.card_keywords&&r.card_keywords.length) ? `<div style=\"margin-top:6px\" class=\"muted\">추천 카드 키워드: ${r.card_keywords.join(', ')}</div>` : ''}
        ${chosen ? `<div style=\"margin-top:10px\"><b>입력 예산에 맞는 구성(${chosen})</b>: ${chosenText}</div>` : ''}
      </div>
    </article>`;
}

// DOMContentLoaded 이후에도 안전하게 바인딩
function bindBouquet(){
  const goBtn = document.getElementById('bouquetGo');
  if(goBtn && !goBtn.dataset.bound){
    goBtn.dataset.bound = '1';
    goBtn.addEventListener('click', onBouquetGo);
  }
  const clrBtn = document.getElementById('bouquetClear');
  if(clrBtn && !clrBtn.dataset.bound){
    clrBtn.dataset.bound = '1';
    clrBtn.addEventListener('click', ()=>{
      document.getElementById('bqRecipient').value='';
      document.getElementById('bqBudget').value='';
      const box = document.getElementById('bouquetResult'); if(box) box.innerHTML='';
    });
  }
}

async function onBouquetGo(){
  const occasion = document.getElementById('bqOccasion').value;
  const tone = document.getElementById('bqTone').value;
  const recipient = document.getElementById('bqRecipient').value.trim();
  const budget = document.getElementById('bqBudget').value.trim();
  const box = document.getElementById('bouquetResult'); if(box) box.innerHTML = '<p class="muted">추천 생성 중...</p>';
  try{
    const res = await fetch('/api/bouquet_suggest/', {method:'POST', headers:{'Content-Type':'application/json'}, body: JSON.stringify({occasion, tone, recipient, budget})});
    const d = await res.json();
    if(!d.ok){ box.innerHTML = '<p class="muted">추천 실패. 잠시 후 다시 시도해 주세요.</p>'; return; }
    renderBouquetResult(d.result||{});
  }catch(e){
    if(box) box.innerHTML = '<p class="muted">추천 실패. 네트워크를 확인해 주세요.</p>';
  }
}

document.addEventListener('DOMContentLoaded', bindBouquet);

/* ===== 게시판 (서버) ===== */
async function fetchPosts(){
  const r = await fetch('/api/board/posts/');
  return r.json();
}

function boardRenderList(items){
  const wrap = document.getElementById('postList');
  if(!wrap) return;
  if(!items.length){ wrap.innerHTML = '<p class="muted">게시글이 없습니다.</p>'; return; }
  const listHTML = `
    <ul class="board-ul">
      ${items.map(p=>`
        <li class="board-item" data-open="${p.id}">
          <div class="board-row">
            <span class="board-title">${p.title}</span>
            <span class="board-meta">${p.author} · ${p.created_at} ${p.is_mine ? '<span class=\"my-badge\">내 글</span>' : ''}</span>
          </div>
        </li>`).join('')}
    </ul>`;
  wrap.innerHTML = listHTML;
  wrap.querySelectorAll('.board-item').forEach(el=>el.onclick=()=>openPost(+el.getAttribute('data-open')));
}

async function openPost(id){
  const r = await fetch(`/api/board/posts/${id}/`);
  const d = await r.json();
  if(!d.ok) return alert('불러오기 실패');
  const box = document.getElementById('postDetail');
  box.innerHTML = `
    <article class="card" style="max-width:860px;margin:0 auto">
      <div class="b">
        <div style="display:flex;justify-content:space-between;align-items:center">
          <strong style="font-size:20px">${d.post.title}</strong>
          <div style="display:flex;align-items:center;gap:8px">
            <div class="muted" style="font-size:12px">작성자: ${d.post.author} · ${d.post.created_at} ${d.post.is_mine ? '(내 글)' : ''}</div>
            <button class="btn-ghost" onclick="closeDetail()">닫기</button>
          </div>
        </div>
        <p style="margin-top:12px; white-space:pre-wrap">${d.post.body}</p>
        ${d.post.is_mine ? `
          <div class="row" style="margin-top:10px">
            <button class="btn-ghost" onclick="showEdit(${d.post.id}, '${encodeURIComponent(d.post.title)}', '${encodeURIComponent(d.post.body)}')">수정</button>
            <button class="btn-ghost" onclick="deletePost(${d.post.id})">삭제</button>
          </div>` : ''}
      </div>
    </article>
    <div class="form" style="margin-top:12px;max-width:860px;margin:12px auto 0">
      <label>댓글</label>
      <div id="comments">${d.comments.map(c=>`
        <div style="border-top:1px solid var(--border); padding:8px 0">
          <div><strong>${c.author}</strong> <span class="muted" style="font-size:12px">${c.created_at} ${c.is_mine?'(내 댓글)':''}</span></div>
          <div style="white-space:pre-wrap">${c.body}</div>
        </div>`).join('')}</div>
      <form id="cmtForm" class="row" style="margin-top:8px">
        <input id="cmtBody" placeholder="댓글 내용" />
        <button id="cmtSubmit" class="btn btn-primary" type="submit">등록</button>
      </form>
    </div>`;
  // 안전하게 이벤트 바인딩
  const cmtForm = document.getElementById('cmtForm');
  if(cmtForm){
    cmtForm.addEventListener('submit', (e)=>{ e.preventDefault(); createComment(d.post.id); });
  }
}

function closeDetail(){
  const box = document.getElementById('postDetail');
  if(box) box.innerHTML='';
}

async function deletePost(id){
  const ok = confirm('삭제하시겠습니까?');
  if(!ok) return;
  const r = await fetch(`/api/board/posts/${id}/delete/`, {method:'DELETE', credentials:'same-origin'});
  const d = await r.json();
  if(!d.ok) return alert('삭제 실패');
  document.getElementById('postDetail').innerHTML='';
  initBoard();
}

async function createComment(id){
  const body = document.getElementById('cmtBody').value.trim();
  if(!body) return alert('댓글을 입력하세요.');
  try{
    const r = await fetch(`/api/board/posts/${id}/comments/create/`, {
      method:'POST', headers:{'Content-Type':'application/json'}, body: JSON.stringify({body}), credentials:'same-origin'
    });
    let d = null;
    try{ d = await r.json(); } catch(e){
      const txt = await r.text();
      alert('등록 실패(응답 파싱 오류). 상태코드: '+r.status+'\n'+txt.slice(0,200));
      return;
    }
    if(!d.ok){
      if(d.error==='login_required') return alert('로그인이 필요합니다.');
      return alert('등록 실패: '+(d.error||'unknown'));
    }
    openPost(id);
  }catch{
    alert('등록 실패');
  }
}

async function createPost(){
  const title = document.getElementById('postTitle').value.trim();
  const body  = document.getElementById('postBody').value.trim();
  if(!title || !body) return alert('제목/내용을 입력하세요.');
  const r = await fetch('/api/board/posts/create/', {method:'POST', headers:{'Content-Type':'application/json'}, body: JSON.stringify({title, body}), credentials:'same-origin'});
  const d = await r.json();
  if(!d.ok){
    if(d.error==='login_required') return alert('로그인이 필요합니다.');
    return alert('등록 실패');
  }
  document.getElementById('postForm').style.display='none';
  document.getElementById('postTitle').value='';
  document.getElementById('postBody').value='';
  initBoard();
}

function showEdit(id, t, b){
  const title = decodeURIComponent(t);
  const body = decodeURIComponent(b);
  const box = document.getElementById('postDetail');
  box.innerHTML = `
    <div class="form" style="max-width:860px;margin:0 auto">
      <label>제목</label>
      <input id="editTitle" value="${title.replace(/"/g,'&quot;')}" />
      <label>내용</label>
      <textarea id="editBody" rows="6">${body.replace(/</g,'&lt;')}</textarea>
      <div class="row" style="margin-top:8px">
        <button class="btn btn-primary" onclick="submitEdit(${id})">저장</button>
        <button class="btn btn-ghost" onclick="openPost(${id})">취소</button>
      </div>
    </div>`;
}

async function submitEdit(id){
  const title = document.getElementById('editTitle').value.trim();
  const body  = document.getElementById('editBody').value.trim();
  const r = await fetch(`/api/board/posts/${id}/update/`, {method:'POST', headers:{'Content-Type':'application/json'}, body: JSON.stringify({title, body}), credentials:'same-origin'});
  const d = await r.json();
  if(!d.ok){
    if(d.error==='login_required') return alert('로그인이 필요합니다.');
    if(d.error==='forbidden') return alert('작성자만 수정할 수 있습니다.');
    return alert('수정 실패');
  }
  openPost(id);
}

async function initBoard(){
  const data = await fetchPosts();
  boardRenderList((data.posts)||[]);
}

// 글쓰기 버튼 핸들러
document.addEventListener('DOMContentLoaded', ()=>{
  const w = document.getElementById('postWriteBtn');
  const f = document.getElementById('postForm');
  const s = document.getElementById('postSubmit');
  const c = document.getElementById('postCancel');
  if(w){ w.addEventListener('click', ()=>{ f.style.display='block'; document.getElementById('postDetail').innerHTML=''; }); }
  if(s){ s.addEventListener('click', createPost); }
  if(c){ c.addEventListener('click', ()=>{ f.style.display='none'; }); }
});

/* ===== 달력 ===== */
let CAL = new Date();
function buildCalendar(){
  const y = CAL.getFullYear(), m = CAL.getMonth();
  document.getElementById('calTitle').textContent = `${y}.${String(m+1).padStart(2,'0')}`;
  const first = new Date(y, m, 1);
  const last  = new Date(y, m+1, 0);
  const startIdx = (first.getDay()+6)%7; // 월=0 기준
  const names = ['월','화','수','목','금','토','일'];
  let html = names.map(n=>`<div style="background:#fafafa;font-weight:700">${n}</div>`).join('');
  for(let i=0;i<startIdx;i++) html += `<div></div>`;
  for(let d=1; d<=last.getDate(); d++){
    const key = String(d).padStart(2,'0');
    const info = (window.__MONTH_FLOWERS__||{})[key];
    const imgHTML = info && info.image ? `<img src="${info.image}" alt="${info.name}" class="cal-thumb">` : '';
    const nameHTML = info && info.name ? `<div class="muted" style="font-size:12px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;margin-top:4px">${info.name}</div>` : '';
    html += `<div><div>${d}</div>${imgHTML}${nameHTML}</div>`;
  }
  document.getElementById('calGrid').innerHTML = html;
}
document.getElementById('prevMonth').addEventListener('click', ()=>{
  CAL.setMonth(CAL.getMonth()-1);
  loadMonthFlowers(CAL.getMonth()+1).then(()=>buildCalendar());
});
document.getElementById('nextMonth').addEventListener('click', ()=>{
  CAL.setMonth(CAL.getMonth()+1);
  loadMonthFlowers(CAL.getMonth()+1).then(()=>buildCalendar());
});

// 월별 데이터 로드 후 전역 캐시에 저장
async function loadMonthFlowers(month){
  try{
    const res = await fetch(`/api/month_flowers/?month=${month}`);
    const data = await res.json();
    if(data && data.ok){
      window.__MONTH_FLOWERS__ = data.days || {};
    } else {
      window.__MONTH_FLOWERS__ = {};
    }
  }catch{
    window.__MONTH_FLOWERS__ = {};
  }
}

/* ===== 초기 로드 ===== */
document.addEventListener('DOMContentLoaded', ()=>{
  // 오늘의 탄생화 1개 로드
  loadTodayFlower();
  loadAirPlant();
  updateMypage();
  initBoard();
  // 달력: 해당 월 데이터 먼저 로드 후 렌더
  loadMonthFlowers(CAL.getMonth()+1).then(()=>buildCalendar());
});

/* ===== 오늘의 탄생화 ===== */
function loadTodayFlower(){
  fetch('/api/today_flower/')
    .then(r=>r.json())
    .then(data=>{
      const panel = document.getElementById('panel-reco');
      if(!panel) return;
      if(!data.ok){
        panel.innerHTML = `<h2>오늘의 탄생화</h2><p class="muted">오늘 날짜 데이터가 없습니다. 관리자에서 해당 날짜(예: MM-DD)로 데이터를 추가하세요.</p>`;
        return;
      }
      const parts = parseFlowerDetailSections(data.meaning||'');
      const detailHTML = [
        parts.meaning ? `<div><strong>꽃말</strong>: ${parts.meaning}</div>` : '',
        parts.content ? `<div style="margin-top:6px"><strong>내용</strong>: ${parts.content}</div>` : '',
        parts.growing ? `<div style="margin-top:6px"><strong>기르기</strong>: ${parts.growing}</div>` : '',
      ].filter(Boolean).join('');
      const isAI = data.source === 'gemini';
      panel.innerHTML = `
        <h2>오늘의 탄생화</h2>
        <article class="card" style="display:grid;grid-template-columns:200px 1fr;gap:14px;align-items:center">
          <div>
            ${data.image ? `<img src="${data.image}" alt="${data.name}">` : ''}
          </div>
          <div class="b">
            <strong style="font-size:20px">${data.name}</strong>
            ${isAI ? '<span class="muted" style="margin-left:6px;font-size:12px">(AI 추정)</span>' : ''}
            <div class="muted" style="margin-top:4px">기념일: ${data.date}</div>
            <div style="margin-top:8px; line-height:1.7">${detailHTML || '<div class="muted">상세 정보 없음</div>'}</div>
            <div style="margin-top:10px">
              <button class="btn-ghost" id="btnStories">우화/로맨스 보기</button>
              ${data.id ? `<a class="btn-ghost" href="/flower/${data.id}/">상세 보기</a>` : ''}
            </div>
            <div id="stories" class="muted" style="margin-top:10px;white-space:pre-wrap"></div>
          </div>
        </article>`;
      const storiesBtn = document.getElementById('btnStories');
      if(storiesBtn){
        storiesBtn.addEventListener('click', ()=>loadStories(data.name, data.meaning));
      }
    }).catch(()=>{});
}

function loadStories(name, meaning){
  const box = document.getElementById('stories');
  if(box) box.textContent = '생성 중...';
  const url = `/api/flower_stories/?name=${encodeURIComponent(name)}&meaning=${encodeURIComponent(meaning||'')}`;
  fetch(url)
    .then(r=>r.json())
    .then(d=>{
      if(!d.ok){ if(box) box.textContent = '생성 실패'; return; }
      if(box){
        box.innerHTML = `
          <div><strong>우화</strong><br>${(d.fable||'').slice(0,500)}</div>
          <div style="margin-top:8px"><strong>로맨스</strong><br>${(d.romance||'').slice(0,500)}</div>
        `;
      }
    }).catch(()=>{ if(box) box.textContent = '생성 실패'; });
}

// --- Helper: 꽃말/내용/기르기 정리 ---
function parseFlowerDetailSections(raw){
  if(!raw) return {meaning:'', content:'', growing:''};
  const txt = String(raw)
    .replace(/\r/g,'')
    .replace(/\s+$/,'')
    .replace(/꽃말\s*:\s*꽃말\s*:/g, '꽃말:')
    .replace(/내용\s*:\s*내용\s*:/g, '내용:')
    .replace(/기르기\s*:\s*기르기\s*:/g, '기르기:');
  const pick = (label)=>{
    const re = new RegExp(label+"\\s*:\\s*([\\s\\S]*?)(?=(꽃말|내용|기르기)\\s*:|$)");
    const m = txt.match(re);
    return m ? m[1].trim() : '';
  };
  return {
    meaning: pick('꽃말'),
    content: pick('내용'),
    growing: pick('기르기')
  };
}

/* ===== 오늘의 공기정화 식물 (랜덤) ===== */
function loadAirPlant(){
  fetch('/api/airplant_random/')
    .then(r=>r.json())
    .then(data=>{
      if(!data.ok) return;
      const panel = document.getElementById('panel-reco');
      if(!panel) return;
      const wrap = document.createElement('div');
      wrap.innerHTML = `
        <h2 style="margin-top:16px">오늘의 공기정화 식물</h2>
        <article class="card">
          <div class="b">
            <strong style="font-size:20px">${data.title}</strong>
            ${data.desc ? `<p style="margin:8px 0 0; white-space:pre-wrap">${data.desc}</p>` : ''}
            ${data.placement ? `<div class="muted" style="margin-top:6px">추천 배치: ${data.placement}</div>` : ''}
          </div>
        </article>`;
      panel.appendChild(wrap);
    }).catch(()=>{});
}
