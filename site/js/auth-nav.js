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
  // رابط الرئيسية
  (function () {
    const w = document.querySelector('header a[href$="works.html"]');
    const home = (w ? w.getAttribute('href').replace('works.html', '') : '') + 'index.html';
    const onHome = /(^|\/)(index\.html)?$/.test(location.pathname);
    const dn = document.querySelector('header .dnav');
    if (dn && !dn.querySelector('[data-home]')) {
      const h = document.createElement('a');
      h.className = 'nav-link'; h.href = home; h.textContent = 'الرئيسية'; h.setAttribute('data-home', '');
      if (onHome) { h.setAttribute('aria-current', 'page'); h.style.color = '#F2F3F5'; }
      dn.insertBefore(h, dn.firstChild);
    }
    const mp = document.querySelector('.mnav-panel');
    if (mp && !mp.querySelector('[data-home]')) {
      const m = document.createElement('a');
      m.href = home; m.textContent = 'الرئيسية'; m.setAttribute('data-home', '');
      mp.insertBefore(m, mp.firstChild);
    }
  })();
  document.querySelectorAll('header a').forEach(function (a) {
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
    btn.style.cssText = 'background:none;border:0;font-family:inherit;cursor:pointer;color:#B4BAC4;font-size:15px;font-weight:400;line-height:inherit;padding:10px 4px';
    btn.addEventListener('mouseenter', function () { btn.style.color = '#F2F3F5'; });
    btn.addEventListener('mouseleave', function () { if (!a.getAttribute('aria-current')) btn.style.color = '#B4BAC4'; });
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

  // قائمة الحساب: الموظف (الحساب / الإدارة / خروج) والعميل (حسابي / خروج)
  {
    const adminHref = prefix + (Auth.can('viewAccounts', me) ? 'accounts.html' : 'team.html');
    const items = staff
      ? [['الحساب', prefix + 'account.html'], ['الإدارة', adminHref], ['تسجيل الخروج', null]]
      : [['حسابي', prefix + 'account.html'], ['تسجيل الخروج', null]];
    const label = staff ? 'بوابة الفريق' : 'حسابي';
    links.forEach(function (a) {
      if (a.closest('.mnav-panel')) {
        const frag = document.createDocumentFragment();
        items.forEach(function (x) {
          const l = document.createElement('a'); l.textContent = x[0];
          if (x[1]) l.href = x[1]; else { l.href = '#'; l.addEventListener('click', function (e) { e.preventDefault(); Auth.logout('login.html'); }); }
          frag.appendChild(l);
        });
        a.replaceWith(frag);
        return;
      }
      const wrap = document.createElement('span');
      wrap.style.cssText = 'position:relative;display:inline-flex';
      const btn = document.createElement('button');
      btn.type = 'button'; btn.className = 'nav-link'; btn.textContent = label;
      btn.setAttribute('aria-haspopup', 'true'); btn.setAttribute('aria-expanded', 'false');
      btn.style.cssText = 'background:none;border:0;font-family:inherit;cursor:pointer;color:#B4BAC4;font-size:15px;font-weight:400;line-height:inherit;padding:10px 4px';
      btn.addEventListener('mouseenter', function () { btn.style.color = '#F2F3F5'; });
      btn.addEventListener('mouseleave', function () { btn.style.color = '#B4BAC4'; });
      const pop = document.createElement('div');
      pop.setAttribute('role', 'menu');
      pop.style.cssText = 'display:none;position:absolute;top:calc(100% + 10px);inset-inline-start:0;z-index:60;min-width:190px;padding:8px;background:#15181D;border:1px solid #262A31;border-radius:14px;box-shadow:0 24px 48px -16px rgba(0,0,0,.8);flex-direction:column;gap:2px';
      items.forEach(function (x) {
        const l = document.createElement('a'); l.setAttribute('role', 'menuitem'); l.textContent = x[0];
        l.style.cssText = itemCss + (x[1] ? '' : ';color:#F08A8A');
        if (x[1]) l.href = x[1]; else { l.href = '#'; l.addEventListener('click', function (e) { e.preventDefault(); Auth.logout('login.html'); }); }
        l.addEventListener('mouseenter', function () { l.style.background = '#1E2228'; });
        l.addEventListener('mouseleave', function () { l.style.background = ''; });
        pop.appendChild(l);
      });
      function close() { pop.style.display = 'none'; btn.setAttribute('aria-expanded', 'false'); }
      btn.addEventListener('click', function (e) {
        e.stopPropagation();
        if (pop.style.display === 'flex') close(); else { pop.style.display = 'flex'; btn.setAttribute('aria-expanded', 'true'); }
      });
      document.addEventListener('click', function (e) { if (!wrap.contains(e.target)) close(); });
      document.addEventListener('keydown', function (e) { if (e.key === 'Escape') close(); });
      wrap.appendChild(btn); wrap.appendChild(pop);
      a.replaceWith(wrap);
    });
  }

  // جرس الإشعارات: للـ Owner والأدمن فقط — يفتح قائمة منسدلة بالطلبات الجديدة (من صفحة تواصل وخدمة العملاء) بدون ما ينقلك لصفحة ثانية
  if (Auth.can && Auth.can('viewAccounts', me) && links.length) {
    const TYPE = { site: 'موقع', app: 'تطبيق', dash: 'داشبورد', student: 'مشروع طلاب', other: 'شي ثاني', support: 'خدمة عملاء' };
    const esc = function (t) { return String(t == null ? '' : t).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); };
    let rows = [];

    const bell = document.createElement('button');
    bell.type = 'button'; bell.id = 'nav-bell'; bell.setAttribute('aria-label', 'الإشعارات'); bell.setAttribute('aria-haspopup', 'true'); bell.setAttribute('aria-expanded', 'false');
    bell.style.cssText = 'position:relative;display:inline-flex;align-items:center;justify-content:center;width:44px;height:44px;border-radius:10px;border:1px solid #333943;background:transparent;color:#D7DBE1;cursor:pointer;font-family:inherit';
    bell.innerHTML = '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M6 8a6 6 0 0 1 12 0c0 7 3 9 3 9H3s3-2 3-9"></path><path d="M10.3 21a1.94 1.94 0 0 0 3.4 0"></path></svg><span class="mono" data-bell-count style="display:none;position:absolute;top:-6px;inset-inline-start:-6px;min-width:18px;height:18px;padding:0 5px;box-sizing:border-box;border-radius:99px;background:var(--accent);color:#0D0F12;font-size:11px;font-weight:700;line-height:18px;text-align:center"></span>';
    const desk = document.querySelector('header .dnav');
    if (desk) desk.appendChild(bell);

    const panel = document.createElement('div');
    panel.id = 'nav-bell-panel'; panel.setAttribute('role', 'dialog'); panel.setAttribute('aria-label', 'الإشعارات');
    panel.style.cssText = 'display:none;position:fixed;top:76px;left:12px;z-index:80;width:min(92vw,380px);max-height:min(70vh,520px);overflow:auto;background:#15181D;border:1px solid #262A31;border-radius:16px;box-shadow:0 24px 48px -16px rgba(0,0,0,.85);flex-direction:column';
    document.body.appendChild(panel);

    const mob = document.querySelector('header .mnav-panel a[href$="account.html"]');
    let mobLink = null;
    if (mob) {
      mobLink = document.createElement('a');
      mobLink.href = '#'; mobLink.setAttribute('role', 'button');
      mobLink.innerHTML = 'الإشعارات <span class="mono" data-bell-count style="display:none;margin-inline-start:8px;min-width:20px;padding:0 6px;border-radius:99px;background:var(--accent);color:#0D0F12;font-size:12px;font-weight:700;text-align:center"></span>';
      mob.parentNode.insertBefore(mobLink, mob);
    }

    function ago(iso) {
      const m = Math.max(0, Math.round((Date.now() - new Date(iso).getTime()) / 60000));
      if (m < 1) return 'الحين';
      if (m < 60) return 'قبل ' + m + ' د';
      const h = Math.round(m / 60);
      if (h < 24) return 'قبل ' + h + ' س';
      return 'قبل ' + Math.round(h / 24) + ' يوم';
    }
    function updateCount() {
      const fresh = rows.filter(function (r) { return !r.is_read; }).length;
      document.querySelectorAll('[data-bell-count]').forEach(function (b) {
        if (fresh) { b.textContent = fresh > 99 ? '99+' : String(fresh); b.style.display = 'inline-block'; } else { b.style.display = 'none'; }
      });
      bell.setAttribute('aria-label', fresh ? 'الإشعارات: ' + fresh + ' طلب جديد' : 'الإشعارات');
      return fresh;
    }
    function render() {
      const fresh = updateCount();
      let html = '<div style="display:flex;align-items:center;justify-content:space-between;gap:10px;padding:14px 16px;border-bottom:1px solid #262A31;position:sticky;top:0;background:#15181D"><span style="font-size:15px;font-weight:600">الإشعارات</span>' +
        (fresh ? '<button type="button" data-readall style="min-height:30px;padding:0 11px;border-radius:8px;border:1px solid #333943;background:transparent;color:#D7DBE1;font-size:12px;font-family:inherit;cursor:pointer">تحديد الكل كمقروء</button>' : '') + '</div>';
      if (!rows.length) html += '<p style="margin:0;padding:28px 16px;text-align:center;color:#9AA1AC;font-size:13.5px">ما فيه إشعارات للحين.</p>';
      html += rows.slice(0, 15).map(function (r) {
        const snip = r.message.length > 90 ? r.message.slice(0, 90) + '…' : r.message;
        return '<div data-item="' + r.id + '" tabindex="0" role="button" style="display:flex;flex-direction:column;gap:6px;padding:12px 16px;border-bottom:1px solid #1E2228;cursor:pointer;' + (r.is_read ? '' : 'background:rgba(184,243,74,.06)') + '">' +
          '<div style="display:flex;align-items:center;gap:8px"><span style="width:8px;height:8px;border-radius:50%;flex:none;background:' + (r.is_read ? 'transparent' : 'var(--accent)') + '"></span>' +
          '<span style="font-size:14px;font-weight:600;flex:1;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap">' + esc(r.name) + '</span>' +
          '<span style="font-size:11.5px;padding:2px 8px;border-radius:99px;background:#1E2228;color:#C9CED6">' + esc(TYPE[r.kind] || r.kind) + '</span>' +
          '<span style="font-size:11.5px;color:#9AA1AC">' + ago(r.created_at) + '</span></div>' +
          '<p data-msg style="margin:0;padding-inline-start:16px;font-size:13px;line-height:1.7;color:#B4BAC4;white-space:pre-wrap">' + esc(snip) + '</p>' +
          '<div data-full hidden style="padding-inline-start:16px;font-size:13px;line-height:1.7;color:#F2F3F5;white-space:pre-wrap">' + esc(r.message) + (r.contact ? '\n\nللتواصل: ' + esc(r.contact) : '') + '</div></div>';
      }).join('');
      panel.innerHTML = html;
    }
    function markRead(id) {
      const r = rows.find(function (x) { return x.id === id; });
      if (!r || r.is_read) return;
      r.is_read = true;
      Auth.request('/api/contact/' + id + '/read', { method: 'PATCH' }).catch(function () { r.is_read = false; updateCount(); });
    }
    panel.addEventListener('click', function (e) {
      if (e.target.closest('[data-readall]')) {
        rows.filter(function (r) { return !r.is_read; }).forEach(function (r) { markRead(r.id); });
        render(); return;
      }
      const it = e.target.closest('[data-item]');
      if (!it) return;
      const id = Number(it.getAttribute('data-item'));
      const full = it.querySelector('[data-full]'), msg = it.querySelector('[data-msg]');
      const open = !full.hidden;
      full.hidden = open; msg.style.display = open ? '' : 'none';
      if (!open) { markRead(id); it.style.background = ''; const dot = it.querySelector('span'); if (dot) dot.style.background = 'transparent'; updateCount(); }
    });
    // يوضع تحت الجرس مباشرة (وعلى الجوال، الجرس مخفي فيوضع بنص الشاشة تحت الهيدر)
    function place() {
      const r = bell.getBoundingClientRect();
      const w = panel.offsetWidth || 380;
      if (r.width > 0) {
        panel.style.top = (r.bottom + 10) + 'px';
        panel.style.left = Math.max(12, Math.min(r.left + r.width - w, window.innerWidth - w - 12)) + 'px';
      } else {
        panel.style.top = '70px';
        panel.style.left = Math.max(12, (window.innerWidth - w) / 2) + 'px';
      }
    }
    window.addEventListener('resize', function () { if (panel.style.display === 'flex') place(); });
    function toggle(e) {
      if (e) { e.preventDefault(); e.stopPropagation(); }
      const open = panel.style.display === 'flex';
      panel.style.display = open ? 'none' : 'flex';
      bell.setAttribute('aria-expanded', open ? 'false' : 'true');
      if (!open) { render(); place(); }
    }
    bell.addEventListener('click', toggle);
    if (mobLink) mobLink.addEventListener('click', toggle);
    document.addEventListener('click', function (e) { if (!panel.contains(e.target) && !bell.contains(e.target)) { panel.style.display = 'none'; bell.setAttribute('aria-expanded', 'false'); } });
    document.addEventListener('keydown', function (e) { if (e.key === 'Escape') { panel.style.display = 'none'; bell.setAttribute('aria-expanded', 'false'); } });

    Auth.request('/api/contact/admin/all').then(function (d) { rows = d; updateCount(); }).catch(function () {});
  }
})();
