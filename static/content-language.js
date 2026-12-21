// Translate displayed study content while retaining the original values for editing and grading.
(() => {
  window.materialLabel = card => {
    const origin = card.origin || 'Saved flashcard';
    const mode = card.generation_mode;
    return tr(origin) + (mode === 'ai' ? ' · ' + tr('AI-assisted material') :
      mode === 'offline' ? ' · ' + tr('Offline generation') : '');
  };
  const originals = new WeakMap(), cache = new Map(), pending = new Map();
  let timer = null, running = false;
  function apply(node) {
    const source = originals.get(node);
    if (source === undefined) return;
    if (uiLanguage() !== 'pl') { node.textContent = source; node.removeAttribute('data-translation-unavailable'); return; }
    if (cache.has(source)) { node.textContent = cache.get(source); return; }
    if (!source.trim() || source.length > 12000) return;
    if (!pending.has(source)) pending.set(source,new Set());
    pending.get(source).add(node);
    clearTimeout(timer); timer = setTimeout(flush,60);
  }
  async function flush() {
    if (running) return;
    running = true;
    try {
      while (pending.size) {
        const batch = []; let size = 0;
        for (const entry of pending.entries()) {
          if (batch.length && (batch.length >= 30 || size + entry[0].length > 14000)) break;
          batch.push(entry); size += entry[0].length;
        }
        batch.forEach(([source]) => pending.delete(source));
        try {
          const result = await api('localize',{target:'pl',texts:batch.map(([s]) => s)});
          batch.forEach(([source,nodes],i) => {
            const item = result.items[i];
            if (item?.translated) cache.set(source,item.text);
            nodes.forEach(node => {
              if (uiLanguage() !== 'pl') return;
              if (item?.translated) { node.textContent = item.text; node.removeAttribute('data-translation-unavailable'); }
              else {
                node.textContent = source; node.dataset.translationUnavailable = 'true';
                const notice = document.querySelector('#translation-notice'); if (notice) notice.hidden = false;
              }
            });
          });
        } catch (_) {
          if (uiLanguage() === 'pl') {
            const notice = document.querySelector('#translation-notice'); if (notice) notice.hidden = false;
          }
        }
      }
    } finally { running = false; }
  }
  window.localizedEl = (tag,text,cls) => {
    const node = document.createElement(tag); if (cls) node.className = cls;
    const source = String(text ?? ''); node.textContent = source;
    node.dataset.i18nSkip = ''; node.dataset.localized = ''; originals.set(node,source); apply(node); return node;
  };
  document.addEventListener('language-change',() => {
    const notice = document.querySelector('#translation-notice'); if (notice) notice.hidden = true;
    document.querySelectorAll('[data-localized]').forEach(apply);
  });
})();
