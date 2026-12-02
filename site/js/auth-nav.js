/* شفرة — قائمة الموقع العام: «خدمة عملاء» (واتساب/إيميل) + حسب الحساب:
   موظف/أدمن/Owner → «بوابة الفريق»، عميل → «حسابي»، غير داخل → «تسجيل الدخول». */
(function () {
  // «خدمة عملاء»: بدل رابط «تواصل» — قائمة صغيرة فيها واتساب وإيميل. الرقم والإيميل ما يظهرون كنص، بس الروابط تفتحهم.
  const WA = '966595192483';
  const MAIL = 'shifrah.team@gmail.com';
  const WA_URL = 'https://wa.me/' + WA + '?text=' + encodeURIComponent('السلام عليكم، أبي أستفسر من خدمة عملاء شفرة');
  const MAIL_URL = 'mailto:' + MAIL + '?subject=' + encodeURIComponent('خدمة عملاء شفرة');
  const ICON_WA = '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M21 11.5a8.4 8.4 0 0 1-12.4 7.4L3 21l2.1-5.4A8.5 8.5 0 1 1 21 11.5z"></path></svg>';
  const ICON_MAIL = '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="3" y="5" width="18" height="14" rx="2"></rect><path d="M3 7l9 6 9-6"></path></svg>';
  const itemCss = 'display:flex;align-items:center;gap:10px;min-height:44px;padding:0 14px;border-radius:10px;color:#D7DBE1;text-decoration:none;font-size:15px;white-space:nowrap';
  document.querySelectorAll('header a[href$="contact.html"]').forEach(function (a) {
    if (a.textContent.trim() !== 'تواصل') return;
    if (a.closest('.mnav-panel')) {
      const frag = document.createDocumentFragment();
      [['خدمة عملاء — واتساب', WA_URL, true], ['خدمة عملاء — إيميل', MAIL_URL, false]].forEach(function (x) {
        const l = document.createElement('a'); l.href = x[1]; if (x[2]) { l.target = '_blank'; l.rel = 'noopener'; } l.textContent = x[0]; frag.appendChild(l);
      });
      a.replaceWith(frag);
      return;
    }
    const wrap = document.createElement('span');
    wrap.style.cssText = 'position:relative;display:inline-flex';
    const btn = document.createElement('button');
    btn.type = 'button'; btn.className = 'nav-link'; btn.textContent = 'خدمة عملاء';
    btn.setAttribute('aria-haspopup', 'true'); btn.setAttribute('aria-expanded', 'false');
    btn.style.cssText = 'background:none;border:0;font-family:inherit;cursor:pointer;color:inherit;font-size:15px';
    if (a.getAttribute('aria-current')) btn.style.color = '#F2F3F5';
    const pop = document.createElement('div');
    pop.setAttribute('role', 'menu');
    pop.style.cssText = 'display:none;position:absolute;top:calc(100% + 10px);inset-inline-start:0;z-index:60;min-width:200px;padding:8px;background:#15181D;border:1px solid #262A31;border-radius:14px;box-shadow:0 24px 48px -16px rgba(0,0,0,.8);flex-direction:column;gap:2px';
    pop.innerHTML = '<a role="menuitem" href="' + WA_URL + '" target="_blank" rel="noopener" style="' + itemCss + '"><span style="color:var(--accent);display:inline-flex">' + ICON_WA + '</span>واتساب</a>' +
                    '<a role="menuitem" href="' + MAIL_URL + '" style="' + itemCss + '"><span style="color:var(--accent);display:inline-flex">' + ICON_MAIL + '</span>إيميل</a>';
    pop.querySelectorAll('a').forEach(function (l) {
      l.addEventListener('mouseenter', function () { l.style.background = '#1E2228'; });
      l.addEventListener('mouseleave', function () { l.style.background = ''; });
    });
    function close() { pop.style.display = 'none'; btn.setAttribute('aria-expanded', 'false'); }
    btn.addEventListener('click', function (e) {
      e.stopPropagation();
      const open = pop.style.display === 'flex';
      if (open) close(); else { pop.style.display = 'flex'; btn.setAttribute('aria-expanded', 'true'); }
    });
    document.addEventListener('click', function (e) { if (!wrap.contains(e.target)) close(); });
    document.addEventListener('keydown', function (e) { if (e.key === 'Escape') close(); });
    wrap.appendChild(btn); wrap.appendChild(pop);
    a.replaceWith(wrap);
  });

  if (typeof Auth === 'undefined') return;
  const me = Auth.current();
  if (!me) return;
  const staff = Auth.isStaff(me);
  const links = document.querySelectorAll('header a[href$="login.html"]');
  const prefix = links.length ? links[0].getAttribute('href').replace('login.html', '') : '';
  links.forEach(function (a) {
    a.setAttribute('href', a.getAttribute('href').replace('login.html', staff ? 'team.html' : 'account.html'));
    a.textContent = staff ? 'بوابة الفريق' : 'حسابي';
  });

  // جرس الإشعارات: للـ Owner والأدمن فقط — يعرض عدد الطلبات الجديدة (من صفحة تواصل وخدمة العملاء)
  if (Auth.can && Auth.can('viewAccounts', me) && links.length) {
    const href = prefix + 'accounts.html#requests-admin';
    const bell = document.createElement('a');
    bell.href = href; bell.id = 'nav-bell'; bell.setAttribute('aria-label', 'الإشعارات');
    bell.style.cssText = 'position:relative;display:inline-flex;align-items:center;justify-content:center;width:44px;height:44px;border-radius:10px;border:1px solid #333943;color:#D7DBE1;text-decoration:none';
    bell.innerHTML = '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M6 8a6 6 0 0 1 12 0c0 7 3 9 3 9H3s3-2 3-9"></path><path d="M10.3 21a1.94 1.94 0 0 0 3.4 0"></path></svg><span class="mono" data-bell-count style="display:none;position:absolute;top:-6px;inset-inline-start:-6px;min-width:18px;height:18px;padding:0 5px;box-sizing:border-box;border-radius:99px;background:var(--accent);color:#0D0F12;font-size:11px;font-weight:700;line-height:18px;text-align:center"></span>';
    const desk = document.querySelector('header .dnav');
    if (desk) desk.appendChild(bell);
    const mob = document.querySelector('header .mnav-panel a[href$="team.html"]');
    let mobLink = null;
    if (mob) {
      mobLink = document.createElement('a');
      mobLink.href = href;
      mobLink.innerHTML = 'الإشعارات <span class="mono" data-bell-count style="display:none;margin-inline-start:8px;min-width:20px;padding:0 6px;border-radius:99px;background:var(--accent);color:#0D0F12;font-size:12px;font-weight:700;text-align:center"></span>';
      mob.parentNode.insertBefore(mobLink, mob);
    }
    Auth.request('/api/contact/admin/all').then(function (rows) {
      const fresh = rows.filter(function (r) { return !r.is_read; }).length;
      document.querySelectorAll('[data-bell-count]').forEach(function (b) { if (fresh) { b.textContent = fresh > 99 ? '99+' : String(fresh); b.style.display = 'inline-block'; } });
      if (fresh) bell.setAttribute('aria-label', 'الإشعارات: ' + fresh + ' طلب جديد');
    }).catch(function () {});
  }
})();
