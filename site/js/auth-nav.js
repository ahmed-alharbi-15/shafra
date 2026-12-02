/* شفرة — قائمة الموقع العام حسب الحساب:
   موظف/أدمن/Owner → «بوابة الفريق»، عميل → «حسابي»، غير داخل → «تسجيل الدخول». */
(function () {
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
    const desk = document.querySelector('header .dnav a[href$="team.html"]');
    if (desk) desk.parentNode.insertBefore(bell, desk);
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
