/* شفرة — Service Worker لإشعارات الشات على الجهاز (Web Push).
   يوصل الإشعار حتى لو الموقع مقفل. ما يخزّن أي صفحات (بدون كاش). */
self.addEventListener('install', function () { self.skipWaiting(); });
self.addEventListener('activate', function (e) { e.waitUntil(self.clients.claim()); });

self.addEventListener('push', function (e) {
  let d = {};
  try { d = e.data ? e.data.json() : {}; } catch (err) { d = { body: e.data ? e.data.text() : '' }; }
  const url = new URL(d.url || 'team.html#chat', self.registration.scope).href;
  e.waitUntil(self.clients.matchAll({ type: 'window', includeUncontrolled: true }).then(function (list) {
    // ما نعيد الإشعار بس لو هو فاتح الشات نفسه قدامه الحين؛ غير كذا يطلع دايم (حتى لو الموقع مفتوح على صفحة ثانية)
    if (String(d.tag || '').indexOf('chat-') === 0 && list.some(function (c) { return c.visibilityState === 'visible' && c.focused && /#chat$/.test(c.url); })) return;
    return self.registration.showNotification(d.title || 'شفرة', {
      body: d.body || 'رسالة جديدة',
      icon: 'icon-192.png',
      badge: 'icon-192.png',
      tag: d.tag || 'shafra',
      renotify: true,
      lang: 'ar',
      dir: 'rtl',
      data: { url: url }
    });
  }));
});

self.addEventListener('notificationclick', function (e) {
  e.notification.close();
  const url = (e.notification.data && e.notification.data.url) || new URL('team.html#chat', self.registration.scope).href;
  e.waitUntil(self.clients.matchAll({ type: 'window', includeUncontrolled: true }).then(function (list) {
    const open = list.find(function (c) { return new URL(c.url).pathname.endsWith('/team.html'); }) || list[0];
    if (open) return open.navigate(url).then(function (c) { return (c || open).focus(); }).catch(function () { return open.focus(); });
    return self.clients.openWindow(url);
  }));
});
