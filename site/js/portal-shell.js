/* شفرة — يضبط شريط البوابة حسب الشخص الداخل: اسمه، رتبته، وإخفاء اللي ما له صلاحية فيه، وزر الخروج. */
(function () {
  const me = Auth.current();
  if (!me) return;

  const prof = document.querySelector('a[aria-label="ملفي الشخصي"]');
  if (prof) {
    prof.href = 'profile.html?id=' + me.id;
    const first = prof.querySelector('span');
    if (first) first.textContent = (me.name || '؟').trim().charAt(0);
    const inner = prof.querySelectorAll('span > span');
    if (inner[0]) inner[0].textContent = me.name;
    if (inner[1]) inner[1].textContent = Auth.roleLabel(me.role) + ' · ملفي الشخصي';
  }
  document.querySelectorAll('a[href^="profile.html?id="]').forEach(function (a) {
    if (a !== prof && /id=ahmed$/.test(a.getAttribute('href')) && a.closest('.portal-bottomnav')) a.href = 'profile.html?id=' + me.id;
  });

  if (!Auth.can('viewAccounts', me)) {
    document.querySelectorAll('a[href="accounts.html"]').forEach(function (a) { a.style.display = 'none'; });
  }
  // طلبات العملاء (من صفحة تواصل): تظهر للـ Owner والأدمن فقط، مع عدد غير المقروء
  if (Auth.can('viewRequests', me) && document.getElementById('count-requests')) {
    const b0 = document.getElementById('count-requests');
    Auth.request('/api/contact/admin/all').then(function (rows) {
      const fresh = rows.filter(function (r) { return !r.is_read; }).length;
      if (fresh) { b0.textContent = String(fresh); b0.style.cssText += ';color:#0D0F12;background:var(--accent);padding:1px 7px;border-radius:99px;opacity:1;font-weight:600'; }
    }).catch(function () {});
  } else if (Auth.can('viewRequests', me)) {
    const nav = document.querySelector('nav[aria-label="أقسام البوابة"]');
    const tpl = nav && nav.querySelector('a.side-btn');
    if (tpl) {
      const a = tpl.cloneNode(true);
      a.href = 'accounts.html#requests-admin';
      const label = a.querySelector('span[style*="flex: 1"]');
      if (label) label.textContent = 'طلبات العملاء';
      const badge = a.querySelector('.mono');
      if (badge) { badge.id = 'count-requests'; badge.textContent = ''; }
      const svg = a.querySelector('svg');
      if (svg) svg.innerHTML = '<rect x="3" y="5" width="18" height="14" rx="2"></rect><path d="M3 7l9 6 9-6"></path>';
      a.removeAttribute('aria-current');
      a.addEventListener('click', function (e) {
        const box = document.getElementById('requests-admin');
        if (!box) return;
        e.preventDefault();
        e.stopPropagation();
        if (window.showAccTab) window.showAccTab('requests-admin');
        box.scrollIntoView({ behavior: 'smooth', block: 'start' });
        try { history.replaceState(null, '', '#requests-admin'); } catch (x) {}
      }, true);
      nav.appendChild(a);
      if (location.hash === '#requests-admin') setTimeout(function () {
        const box = document.getElementById('requests-admin');
        if (box) box.scrollIntoView({ block: 'start' });
      }, 400);
      Auth.request('/api/contact/admin/all').then(function (rows) {
        const fresh = rows.filter(function (r) { return !r.is_read; }).length;
        if (badge && fresh) { badge.textContent = String(fresh); badge.style.cssText += ';color:#0D0F12;background:var(--accent);padding:1px 7px;border-radius:99px;opacity:1;font-weight:600'; }
      }).catch(function () {});
    }
  }

  if (Auth.can('viewRequests', me) && !Auth.can('viewAccounts', me)) {
    const bn = document.querySelector('.portal-bottomnav');
    const tplA = bn && bn.querySelector('a');
    if (bn && tplA && !bn.querySelector('a[href="accounts.html#requests-admin"]')) {
      const a = tplA.cloneNode(true);
      a.href = 'accounts.html#requests-admin'; a.setAttribute('aria-current', 'false');
      const sp = a.querySelector('span'); if (sp) sp.textContent = 'الطلبات';
      const svg = a.querySelector('svg'); if (svg) svg.innerHTML = '<rect x="3" y="5" width="18" height="14" rx="2"></rect><path d="M3 7l9 6 9-6"></path>';
      bn.insertBefore(a, bn.querySelector('a[href^="profile.html"]'));
    }
  }

  const side = document.querySelector('[data-portal-sidebar]');
  if (side) {
    const row = document.createElement('div');
    row.style.cssText = 'display:flex;gap:8px';
    const link = 'flex:1;display:inline-flex;align-items:center;justify-content:center;min-height:42px;border-radius:10px;border:1px solid #333943;background:transparent;color:#D7DBE1;font-family:inherit;font-size:14px;text-decoration:none;cursor:pointer';
    row.innerHTML = '<a href="account.html" style="' + link + '">حسابي</a><button type="button" id="logout-btn" style="' + link + '">تسجيل الخروج</button>';
    side.appendChild(row);
  }
  const top = document.querySelector('.portal-topbar-mobile');
  if (top) {
    const b = document.createElement('button');
    b.type = 'button'; b.id = 'logout-btn-m';
    b.textContent = 'خروج';
    b.style.cssText = 'font-size:13px;color:#D7DBE1;padding:4px 12px;border-radius:99px;border:1px solid #333943;background:transparent;font-family:inherit;cursor:pointer';
    top.appendChild(b);
  }
  document.addEventListener('click', function (e) {
    if (e.target.closest('#logout-btn, #logout-btn-m')) Auth.logout('login.html');
  });
})();
