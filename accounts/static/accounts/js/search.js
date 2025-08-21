document.addEventListener('DOMContentLoaded', () => {
  const input = document.getElementById('keyword');
  const btn   = document.getElementById('btnSearch');
  const area  = document.getElementById('resultWrap');

  btn.addEventListener('click', () => {
    const q = input.value.trim();
    area.innerHTML = '';

    if (!q) {
      alert('검색어를 입력하세요');
      return;
    }

    const found = FLOWERS.filter(f =>
      f.name.includes(q) || f.lang.includes(q)
    );

    if (found.length === 0) {
      area.innerHTML = '<p style="margin-top:20px;">검색 결과가 없습니다.</p>';
      return;
    }

    found.forEach(f => {
      const card = document.createElement('article');
      card.className = 'card';
      card.innerHTML = `
        <img src="${f.image}" alt="${f.name}" style="width:100%;border-radius:12px;">
        <div style="padding:8px;">
          <strong>${f.name}</strong><br>
          <span class="muted">${f.lang}</span>
        </div>`;
      area.appendChild(card);
    });
  });
});
