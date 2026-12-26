/* شفرة — يضبط شريط البوابة (قائمة موحّدة لكل الصفحات) حسب رتبة الشخص الداخل: اسمه، رتبته، وإخفاء اللي ما له صلاحية فيه،
   وزر الخروج، وتنبيهات الشات والتنبيه العام من الـ Owner. */
(function () {
  const me = Auth.current();
  if (!me) return;
  const isStaff = Auth.isStaff(me);
  const canAcc = Auth.can('viewAccounts', me);
  const canReq = Auth.can('viewRequests', me);
  const canOb = Auth.can('viewObligations', me);
  const canDuet = Auth.can('useDuet', me);

  const prof = document.querySelector('a[aria-label="ملفي الشخصي"]');
  if (prof) {
    prof.href = 'profile.html?id=' + me.id;
    const first = prof.querySelector('span');
    if (first) first.textContent = (me.name || '؟').trim().charAt(0);
    const inner = prof.querySelectorAll('span > span');
    if (inner[0]) inner[0].textContent = me.name;
    if (inner[1]) inner[1].textContent = Auth.roleLabel(me.role) + ' · ملفي الشخصي';
  }

  /* ---------- القائمة الموحّدة ---------- */
  const IC = {
    tasks: '<path d="M9 6h11M9 12h11M9 18h11"></path><path d="M4 6l1 1 2-2M4 12l1 1 2-2M4 18l1 1 2-2"></path>',
    people: '<circle cx="9" cy="8" r="3.5"></circle><path d="M2.5 20c.8-3.5 3.4-5.5 6.5-5.5s5.7 2 6.5 5.5"></path><circle cx="17" cy="9" r="2.5"></circle><path d="M17 14.5c2.3.2 4 1.8 4.5 5"></path>',
    chat: '<path d="M4 5h16a1 1 0 011 1v9a1 1 0 01-1 1H10l-5 4v-4H4a1 1 0 01-1-1V6a1 1 0 011-1z"></path>',
    overview: '<rect x="3" y="3" width="7" height="9" rx="1.5"></rect><rect x="14" y="3" width="7" height="5" rx="1.5"></rect><rect x="14" y="12" width="7" height="9" rx="1.5"></rect><rect x="3" y="16" width="7" height="5" rx="1.5"></rect>',
    requests: '<rect x="3" y="5" width="18" height="14" rx="2"></rect><path d="M3 7l9 6 9-6"></path>',
    money: '<rect x="2.5" y="6" width="19" height="12" rx="2"></rect><circle cx="12" cy="12" r="2.5"></circle><path d="M6 9.5v5M18 9.5v5"></path>',
    works: '<rect x="3" y="4" width="18" height="14" rx="2"></rect><path d="M8 21h8M12 18v3"></path>',
    duet: '<path d="M12 3l1.8 4.7L18.5 9.5l-4.7 1.8L12 16l-1.8-4.7L5.5 9.5l4.7-1.8z"></path><path d="M19 15l.8 2.2L22 18l-2.2.8L19 21l-.8-2.2L16 18l2.2-.8z"></path>',
    obligations: '<rect x="5" y="3" width="14" height="18" rx="2"></rect><path d="M9 8h6M9 12h6M9 16h4"></path>',
    activity: '<path d="M3 12h4l3-8 4 16 3-8h4"></path>',
    agents: '<rect x="5" y="7" width="14" height="11" rx="3"></rect><path d="M12 3v4M9 12h.01M15 12h.01M9.5 15.5h5"></path><path d="M3 11v3M21 11v3"></path>',
    user: '<circle cx="12" cy="8" r="4"></circle><path d="M4 21c1-4 4-6 8-6s7 2 8 6"></path>'
  };
  const ITEMS = [
    { g: 'الفريق' },
    { k: 'tasks', label: 'المهام', href: 'team.html#tasks', count: 'count-tasks' },
    { k: 'people', label: 'الموظفين', href: 'team.html#people', count: 'count-people' },
    { k: 'chat', label: 'الشات', href: 'team.html#chat', count: 'count-chat' },
    { g: canAcc ? 'الإدارة' : 'العملاء' },
    { k: 'overview', label: 'نظرة عامة', href: 'accounts.html#overview', tab: 'overview', need: canAcc },
    { k: 'requests', label: 'طلبات العملاء', href: 'accounts.html#requests-admin', tab: 'requests-admin', count: 'count-requests', need: canReq },
    { k: 'money', label: 'الحسابات والدخل', href: 'accounts.html#income-admin', tab: 'income-admin', count: 'count-money', need: canAcc },
    { k: 'agents', label: 'الوكلاء', href: 'accounts.html#agents-admin', tab: 'agents-admin', need: canDuet },
    { k: 'duet', label: 'Claude Duet', href: 'accounts.html#duet-admin', tab: 'duet-admin', need: canDuet },
    { k: 'obligations', label: 'الالتزامات', href: 'accounts.html#obligations-admin', tab: 'obligations-admin', need: canOb },
    { k: 'works', label: 'الأعمال المعروضة', href: 'accounts.html#works-admin', tab: 'works-admin', need: canAcc },
    { k: 'activity', label: 'سجل النشاط', href: 'accounts.html#activity-admin', tab: 'activity-admin', need: canAcc }
  ];
  const svg = (k) => '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' + IC[k] + '</svg>';
  const css = document.createElement('style');
  css.textContent = '.side-btn{display:flex;align-items:center;gap:12px;width:100%;min-height:46px;padding:0 12px;border-radius:10px;font-size:15px;background:transparent;color:#B4BAC4;font-weight:500;text-decoration:none;box-sizing:border-box}' +
    '.side-btn[aria-current="page"]{background:#1E2228;color:#F2F3F5;font-weight:600}' +
    '.side-grp{margin:14px 12px 4px;font-size:12px;color:#6E7681;font-weight:500}.side-grp:first-child{margin-top:0}' +
    '.nav-badge{color:#0D0F12!important;background:var(--accent);padding:1px 7px;border-radius:99px;opacity:1!important;font-weight:600}';
  document.head.appendChild(css);

  const nav = document.querySelector('nav[aria-label="أقسام البوابة"]');
  if (nav && isStaff) {
    let html = '', pendingGroup = '';
    ITEMS.forEach(function (it) {
      if (it.g) { pendingGroup = '<p class="side-grp">' + it.g + '</p>'; return; }
      if (it.need === false) return;
      if (pendingGroup) { html += pendingGroup; pendingGroup = ''; }
      html += '<a href="' + it.href + '" class="side-btn" data-nav="' + it.k + '"' + (it.tab ? ' data-acc-tab="' + it.tab + '"' : '') + '>' + svg(it.k) +
        '<span style="flex: 1; text-align: right">' + it.label + '</span>' + (it.count ? '<span class="mono" id="' + it.count + '" style="font-size: 12px; opacity: .8"></span>' : '') + '</a>';
    });
    nav.innerHTML = html;
  }
  // شريط الجوال السفلي
  const bn = document.querySelector('.portal-bottomnav');
  if (bn && isStaff) {
    const b = [['tasks', 'المهام', 'team.html#tasks'], ['people', 'الموظفين', 'team.html#people'], ['chat', 'الشات', 'team.html#chat']];
    b.push(canAcc ? ['money', 'الإدارة', 'accounts.html#overview'] : ['requests', 'الطلبات', 'accounts.html#requests-admin']);
    b.push(['user', 'ملفي', 'profile.html?id=' + me.id]);
    bn.innerHTML = b.map(function (x) { return '<a href="' + x[2] + '" data-nav="' + (x[0] === 'user' ? 'profile' : x[0] === 'money' ? 'overview' : x[0]) + '" aria-current="false">' + svg(x[0]) + '<span>' + x[1] + '</span></a>'; }).join('');
  }
  function setActive() {
    const page = (location.pathname.split('/').pop() || '').replace(/\.html$/, '');
    const h = location.hash.slice(1);
    let k = '';
    if (page === 'team') k = h === 'people' ? 'people' : h === 'chat' ? 'chat' : 'tasks';
    else if (page === 'accounts') k = { 'overview': 'overview', 'requests-admin': 'requests', 'income-admin': 'money', 'obligations-admin': 'obligations', 'duet-admin': 'duet', 'works-admin': 'works', 'activity-admin': 'activity' }[h] || (canAcc ? 'overview' : 'requests');
    else if (page === 'profile') k = 'profile';
    document.querySelectorAll('[data-nav]').forEach(function (a) {
      if (a.getAttribute('data-nav') === k) a.setAttribute('aria-current', 'page'); else a.removeAttribute('aria-current');
    });
  }
  setActive();
  window.addEventListener('hashchange', setActive);
  window.addEventListener('shafra-nav', setActive);

  const badgeStyle = (el, n) => { if (!el) return; el.textContent = n ? String(n) : ''; el.classList.toggle('nav-badge', !!n); };
  // طلبات العملاء: عدد غير المقروء
  if (canReq) {
    Auth.request('/api/contact/admin/all').then(function (rows) { badgeStyle(document.getElementById('count-requests'), rows.filter(function (r) { return !r.is_read; }).length); }).catch(function () {});
  }

  /* ---------- إشعارات الجهاز (Web Push): توصل حتى لو الموقع مقفل ---------- */
  const Push = window.PortalPush = (function () {
    const ok = 'serviceWorker' in navigator && 'PushManager' in window && 'Notification' in window;
    const ios = /iPhone|iPad|iPod/.test(navigator.userAgent) || (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1);
    const standalone = window.matchMedia('(display-mode: standalone)').matches || navigator.standalone === true;
    let reg = null, active = false;
    const b64 = (s) => { const p = '='.repeat((4 - s.length % 4) % 4), r = atob((s + p).replace(/-/g, '+').replace(/_/g, '/')); return Uint8Array.from(r, (c) => c.charCodeAt(0)); };
    function ready() { if (!ok) return Promise.resolve(null); if (!reg) reg = navigator.serviceWorker.register('sw.js').then(function () { return navigator.serviceWorker.ready; }); return reg; }
    async function sync() { // يربط الجهاز بالحساب لو الإذن موجود
      if (!ok || Notification.permission !== 'granted') { active = false; return false; }
      const r = await ready(); let sub = await r.pushManager.getSubscription();
      if (!sub) { const k = await Auth.request('/api/push/key'); sub = await r.pushManager.subscribe({ userVisibleOnly: true, applicationServerKey: b64(k.key) }); }
      await Auth.request('/api/push/subscribe', { method: 'POST', body: sub.toJSON() });
      active = true; window.dispatchEvent(new CustomEvent('push-state')); return true;
    }
    return {
      supported: ok, ios: ios, standalone: standalone,
      active: () => active,
      needsInstall: () => ios && !standalone, // الآيفون: لازم يضاف للشاشة الرئيسية أول
      async enable() {
        if (!ok) return false;
        const p = await Notification.requestPermission();
        window.dispatchEvent(new CustomEvent('push-state'));
        if (p !== 'granted') return false;
        try { return await sync(); } catch (e) {
          // Brave يقفل خدمة إشعارات قوقل افتراضيًا، فالاشتراك يفشل
          if (navigator.brave) alert('متصفح Brave قافل خدمة الإشعارات. افتح brave://settings/privacy وشغّل «Use Google services for push messaging»، وبعدها أعد تشغيل Brave واضغط «فعّل إشعارات الجهاز» مرة ثانية.');
          return false;
        }
      },
      async off() { // عند تسجيل الخروج: الجهاز ما يوصله إشعارات الحساب
        try { const r = await ready(); const sub = r && await r.pushManager.getSubscription(); if (sub) { await Auth.request('/api/push/unsubscribe', { method: 'POST', body: { endpoint: sub.endpoint } }); await sub.unsubscribe(); } } catch (e) {}
        active = false;
      },
      sync: function () { return sync().catch(function () { return false; }); }
    };
  })();
  // فتح المحادثة من الإشعار: team.html?ch=<القناة>#chat
  (function () {
    const ch = new URLSearchParams(location.search).get('ch');
    if (!ch) return;
    try { sessionStorage.setItem('shafra_open_ch', ch); } catch (e) {}
    history.replaceState(null, '', location.pathname + location.hash);
  })();

  /* ---------- الشات: غير المقروء + تنبيهات الجهاز، والتنبيه العام من الـ Owner ---------- */
  if (isStaff) {
    Push.sync();
    const SEEN = 'shafra_chat_seen_' + me.id, ANN = 'shafra_ann_seen_' + me.id;
    const rd = (k, d) => { try { return JSON.parse(localStorage.getItem(k)) || d; } catch (e) { return d; } };
    const wr = (k, v) => { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) {} };
    const mine = Number(me.apiId || me.id);
    const state = { rows: [], prev: null };
    window.PortalChat = {
      me: me, mine: mine,
      seen: () => rd(SEEN, {}),
      markSeen: function (channel, id) { const s = rd(SEEN, {}); if ((s[channel] || 0) < id) { s[channel] = id; wr(SEEN, s); } recount(); },
      unread: function (channel) { const r = state.rows.filter((x) => x.channel === channel)[0]; return !!r && r.last_user_id !== mine && r.last_id > (rd(SEEN, {})[channel] || 0); },
      rows: () => state.rows, poll: pollSummary
    };
    function recount() {
      const s = rd(SEEN, {});
      const n = state.rows.filter((r) => r.last_user_id !== mine && r.last_id > (s[r.channel] || 0)).length;
      badgeStyle(document.getElementById('count-chat'), n);
      document.querySelectorAll('.portal-bottomnav a[data-nav="chat"]').forEach(function (a) {
        let d = a.querySelector('.bn-dot');
        if (n && !d) { d = document.createElement('i'); d.className = 'bn-dot'; d.setAttribute('aria-label', n + ' محادثات فيها رسائل جديدة'); d.style.cssText = 'position:absolute;top:6px;left:50%;margin-left:6px;width:9px;height:9px;border-radius:50%;background:#B8F34A;box-shadow:0 0 0 2px #0D0F12'; a.style.position = 'relative'; a.appendChild(d); }
        if (!n && d) d.remove();
      });
      document.title = (n ? '(' + n + ') ' : '') + document.title.replace(/^\(\d+\)\s*/, '');
      window.dispatchEvent(new CustomEvent('chat-summary'));
    }
    function pollSummary() {
      return Auth.request('/api/chat/summary').then(function (rows) {
        const s = rd(SEEN, {});
        if (state.prev) {
          rows.forEach(function (r) {
            const before = state.prev[r.channel] || 0;
            if (!(r.last_id > before && r.last_user_id !== mine && r.last_id > (s[r.channel] || 0))) return;
            // لو هو فاتح نفس المحادثة الحين، ما نزعجه
            if (!document.hidden && window.PortalChat.viewing && window.PortalChat.viewing() === r.channel) return;
            const where = r.channel === 'general' ? 'الشات العام' : r.channel === 'admins' ? 'شات الإدارة' : 'رسالة خاصة';
            if (document.hidden && !Push.active() && 'Notification' in window && Notification.permission === 'granted') {
              try { new Notification(where + (r.last_user_name ? ' · ' + r.last_user_name : ''), { body: r.last_text || 'رسالة جديدة', icon: 'icon-192.png', tag: 'chat-' + r.channel }); } catch (e) {}
            }
            chatToast(r, where);
          });
        }
        state.prev = {}; rows.forEach(function (r) { state.prev[r.channel] = r.last_id; });
        state.rows = rows; recount();
      }).catch(function () {});
    }
    // تنبيه فوق الشاشة لما توصل رسالة جديدة
    function openChannel(ch) {
      if (window.ChatUI && window.ChatUI.select) { if (location.hash !== '#chat') location.hash = '#chat'; window.ChatUI.select(ch); return; }
      try { sessionStorage.setItem('shafra_open_ch', ch); } catch (e) {}
      location.href = 'team.html#chat';
    }
    function chatToast(r, where) {
      let box = document.getElementById('chat-toasts');
      if (!box) {
        box = document.createElement('div'); box.id = 'chat-toasts'; box.setAttribute('aria-live', 'polite');
        box.style.cssText = 'position:fixed;top:12px;left:50%;transform:translateX(-50%);z-index:10001;display:flex;flex-direction:column;gap:8px;width:min(420px,94vw);pointer-events:none';
        document.body.appendChild(box);
      }
      const old = box.querySelector('[data-ch="' + r.channel + '"]'); if (old) old.remove();
      const el = document.createElement('div');
      el.setAttribute('data-ch', r.channel); el.setAttribute('role', 'status');
      el.style.cssText = 'pointer-events:auto;display:flex;align-items:center;gap:12px;padding:12px 14px;border-radius:14px;background:#15181D;border:1px solid #3A4A1C;box-shadow:0 14px 34px rgba(0,0,0,.55);color:#F2F3F5;cursor:pointer;transition:opacity .25s,transform .25s;opacity:0;transform:translateY(-8px)';
      const av = document.createElement('span');
      av.textContent = (r.last_user_name || '؟').trim().charAt(0);
      av.style.cssText = 'flex:none;position:relative;width:38px;height:38px;border-radius:11px;background:#1E2228;color:#B8F34A;display:inline-flex;align-items:center;justify-content:center;font-weight:700;font-size:16px';
      const dot = document.createElement('i'); dot.style.cssText = 'position:absolute;top:-3px;left:-3px;width:11px;height:11px;border-radius:50%;background:#B8F34A;border:2px solid #15181D'; av.appendChild(dot);
      const tx = document.createElement('div'); tx.style.cssText = 'flex:1;min-width:0;display:flex;flex-direction:column;gap:2px';
      const h = document.createElement('div'); h.style.cssText = 'font-size:13px;color:#9AA1AC'; h.textContent = where;
      const who = document.createElement('b'); who.style.cssText = 'color:#F2F3F5;font-weight:700;margin-inline-end:6px'; who.textContent = r.last_user_name || '';
      const body = document.createElement('div'); body.style.cssText = 'font-size:14px;line-height:1.6;overflow:hidden;text-overflow:ellipsis;white-space:nowrap';
      body.appendChild(who); body.appendChild(document.createTextNode(r.last_text || 'رسالة جديدة'));
      tx.appendChild(h); tx.appendChild(body);
      const x = document.createElement('button'); x.type = 'button'; x.setAttribute('aria-label', 'إغلاق'); x.textContent = '✕';
      x.style.cssText = 'flex:none;width:32px;height:32px;border-radius:8px;border:0;background:transparent;color:#9AA1AC;font-size:14px;cursor:pointer';
      el.appendChild(av); el.appendChild(tx); el.appendChild(x);
      const close = function () { el.style.opacity = '0'; el.style.transform = 'translateY(-8px)'; setTimeout(function () { el.remove(); }, 260); };
      x.addEventListener('click', function (e) { e.stopPropagation(); close(); });
      el.addEventListener('click', function () { close(); openChannel(r.channel); });
      box.appendChild(el);
      requestAnimationFrame(function () { el.style.opacity = '1'; el.style.transform = 'none'; });
      setTimeout(close, 7000);
    }
    function banner(a) {
      let box = document.getElementById('ann-box');
      if (!box) {
        box = document.createElement('div'); box.id = 'ann-box'; box.setAttribute('role', 'alert');
        box.style.cssText = 'position:fixed;top:12px;left:50%;transform:translateX(-50%);z-index:10000;display:flex;flex-direction:column;gap:8px;width:min(560px,94vw)';
        document.body.appendChild(box);
      }
      const el = document.createElement('div');
      el.style.cssText = 'display:flex;align-items:flex-start;gap:12px;padding:14px 16px;border-radius:14px;background:#B8F34A;color:#0D0F12;box-shadow:0 10px 30px rgba(0,0,0,.45);font-size:15px;line-height:1.7';
      const t = document.createElement('div'); t.style.cssText = 'flex:1;min-width:0';
      const who = document.createElement('b'); who.textContent = 'تنبيه من ' + a.user_name + ': ';
      t.appendChild(who); t.appendChild(document.createTextNode(a.text));
      const x = document.createElement('button'); x.type = 'button'; x.textContent = 'تمام';
      x.style.cssText = 'flex:none;min-height:44px;padding:0 16px;border-radius:10px;border:0;background:#0D0F12;color:#B8F34A;font-family:inherit;font-size:14px;font-weight:600;cursor:pointer';
      x.addEventListener('click', function () { el.remove(); });
      el.appendChild(t); el.appendChild(x); box.appendChild(el);
      if (!Push.active() && 'Notification' in window && Notification.permission === 'granted' && document.hidden) { try { new Notification('تنبيه من ' + a.user_name, { body: a.text, icon: 'icon-192.png' }); } catch (e) {} }
    }
    function pollAnn() {
      const last = rd(ANN, null);
      Auth.request('/api/announcements' + (last ? '?after=' + last : '')).then(function (rows) {
        if (!rows.length) return;
        const top = rows[rows.length - 1].id;
        rows.forEach(function (a) { if (a.user_name !== me.name && (last || Date.now() - new Date(a.created_at).getTime() < 600000)) banner(a); });
        wr(ANN, top);
      }).catch(function () {});
    }
    window.PortalAnnounce = { refresh: pollAnn };
    setTimeout(function () { pollSummary(); pollAnn(); }, 1200);
    setInterval(function () { pollSummary(); }, 8000); // يشتغل حتى لو الصفحة بالخلفية عشان تنبيه الجهاز
    setInterval(function () { if (!document.hidden) pollAnn(); }, 15000);
    document.addEventListener('visibilitychange', function () { if (!document.hidden) { pollSummary(); pollAnn(); } });
  }

  const side = document.querySelector('[data-portal-sidebar]');
  if (side && isStaff && (Push.supported || Push.needsInstall())) {
    // زر تفعيل إشعارات الجهاز — يختفي أول ما تشتغل
    const nb = document.createElement('button');
    nb.type = 'button'; nb.className = 'push-enable';
    nb.style.cssText = 'display:none;align-items:center;justify-content:center;gap:8px;width:100%;min-height:44px;margin-bottom:8px;border-radius:10px;border:1px solid #3A4A1C;background:#171C12;color:#B8F34A;font-family:inherit;font-size:14px;font-weight:600;cursor:pointer';
    nb.innerHTML = '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M6 8a6 6 0 0112 0c0 7 3 9 3 9H3s3-2 3-9"></path><path d="M10.3 21a1.94 1.94 0 003.4 0"></path></svg><span>فعّل إشعارات الجهاز</span>';
    side.appendChild(nb);
    window.PortalPush.button = nb;
    const tb = document.createElement('button'); // تجربة: يوصل الإشعار بعد 10 ثواني
    tb.type = 'button'; tb.className = 'push-test';
    tb.style.cssText = 'display:none;width:100%;min-height:44px;margin-bottom:8px;border-radius:10px;border:1px dashed #333943;background:transparent;color:#9AA1AC;font-family:inherit;font-size:13px;cursor:pointer';
    tb.textContent = 'جرّب إشعار الجهاز';
    side.appendChild(tb);
  }
  function pushUi() {
    document.querySelectorAll('.push-test').forEach(function (b) { b.style.display = Push.active() ? 'block' : 'none'; });
    document.querySelectorAll('.push-enable, #chat-notify').forEach(function (b) {
      const denied = Push.supported && Notification.permission === 'denied';
      b.style.display = (Push.active() || denied || (!Push.supported && !Push.needsInstall())) ? 'none' : (b.id === 'chat-notify' ? '' : 'flex');
    });
  }
  window.addEventListener('push-state', pushUi);
  setTimeout(pushUi, 0); setTimeout(pushUi, 2500);
  document.addEventListener('click', function (e) {
    const t = e.target.closest('.push-test');
    if (t) {
      t.disabled = true;
      Auth.request('/api/push/test', { method: 'POST' }).then(function () {
        t.textContent = 'قفّل الموقع الحين… يوصلك إشعار بعد 10 ثواني';
      }).catch(function () { t.textContent = 'ما قدرنا نرسل التجربة'; }).finally(function () {
        setTimeout(function () { t.disabled = false; t.textContent = 'جرّب إشعار الجهاز'; }, 15000);
      });
      return;
    }
    if (!e.target.closest('.push-enable, #chat-notify')) return;
    if (Push.needsInstall()) { alert('على الآيفون: افتح الموقع من Safari، اضغط زر المشاركة ثم «إضافة إلى الشاشة الرئيسية». افتح البوابة من الأيقونة الجديدة واضغط «فعّل إشعارات الجهاز».'); return; }
    Push.enable().then(function (on) { pushUi(); if (!on && Notification.permission === 'denied') alert('الإشعارات مقفلة لهذا الموقع. فعّلها من إعدادات المتصفح ثم ارجع اضغط الزر.'); });
  });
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
    if (!e.target.closest('#logout-btn, #logout-btn-m')) return;
    Promise.race([Push.off(), new Promise(function (r) { setTimeout(r, 1500); })]).then(function () { Auth.logout('login.html'); });
  });
})();
