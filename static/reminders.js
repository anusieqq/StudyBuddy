// Browser reminders run while the workspace is open.
(() => {
  const button = document.querySelector('#notify-toggle'), status = document.querySelector('#notify-status');
  if (!button) return;
  const read = key => { try { return localStorage.getItem(key); } catch (_) { return null; } };
  const save = (key,value) => { try { localStorage.setItem(key,value); } catch (_) {} };
  let enabled = read('studybuddy-reminders') === 'on';
  function update() {
    const supported = 'Notification' in window;
    if (!supported || Notification.permission !== 'granted') enabled = false;
    button.disabled = !supported || Notification.permission === 'denied';
    button.textContent = enabled ? 'Disable browser reminders' : 'Enable browser reminders';
    button.setAttribute('aria-pressed',String(enabled));
    status.textContent = !supported ? 'Browser reminders are unavailable here.' :
      Notification.permission === 'denied' ? 'Notifications are blocked in browser settings.' :
      'Reminders work while StudyBuddy is open.';
  }
  let checking = false, registration;
  async function check() {
    if (!enabled || !state || Notification.permission !== 'granted') return;
    if (checking) return;
    checking = true;
    try {
      if (!registration && 'serviceWorker' in navigator) {
        try { registration = await navigator.serviceWorker.register('/static/reminder-sw.js'); } catch (_) {}
      }
    const today = localDay(new Date());
    for (const event of upcoming()) {
      const days = Math.round((Date.parse(event.day)-Date.parse(today))/86400000);
      if (days > 3) continue;
      const key = 'studybuddy-reminder-' + event.id + '-' + event.day + '-' + today;
      if (read(key)) continue;
      try {
        const options = {body:event.title + ' · ' + (days === 0 ? tr('Cosmo: Due today!') : tr('Cosmo: In ' + days + ' day' + (days === 1 ? '' : 's')))};
        if (registration) await registration.showNotification('StudyBuddy · Cosmo',options);
        else new Notification('StudyBuddy · Cosmo',options);
        save(key,'sent');
      } catch (_) { status.textContent = 'Browser reminders are unavailable here.'; }
    }
    } finally { checking = false; }
  }
  button.onclick = async () => {
    if (enabled) { enabled = false; save('studybuddy-reminders','off'); update(); return; }
    if (!('Notification' in window)) return;
    try {
      const permission = await Notification.requestPermission();
      enabled = permission === 'granted'; save('studybuddy-reminders',enabled ? 'on' : 'off');
      update(); if (enabled) check();
    } catch (_) { status.textContent = 'Browser reminders are unavailable here.'; }
  };
  update();
  setInterval(check,60000);
  document.addEventListener('workspace-state',check);
  document.addEventListener('visibilitychange',() => { if (!document.hidden) check(); });
  check();
})();
