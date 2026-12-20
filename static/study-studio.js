// Study studio navigation. Each tool keeps its own form and session state.
(() => {
  const tabs = [...document.querySelectorAll('[data-study-tab]')];
  if (!tabs.length) return;
  const names = tabs.map(tab => tab.dataset.studyTab);
  let active = 'paths';
  try {
    const saved = sessionStorage.getItem('studybuddy-study-section');
    if (names.includes(saved)) active = saved;
  } catch (_) {}
  function select(name, focus = false) {
    if (!names.includes(name)) return;
    active = name;
    tabs.forEach(tab => {
      const selected = tab.dataset.studyTab === name;
      tab.setAttribute('aria-selected',String(selected)); tab.tabIndex = selected ? 0 : -1;
      document.getElementById('study-pane-' + tab.dataset.studyTab).hidden = !selected;
      if (selected && focus) tab.focus();
    });
    try { sessionStorage.setItem('studybuddy-study-section',name); } catch (_) {}
    document.dispatchEvent(new CustomEvent('study-section',{detail:name}));
  }
  tabs.forEach((tab,i) => {
    tab.addEventListener('click',() => select(tab.dataset.studyTab));
    tab.addEventListener('keydown',event => {
      let next;
      if (event.key === 'ArrowRight' || event.key === 'ArrowDown') next = (i+1)%tabs.length;
      else if (event.key === 'ArrowLeft' || event.key === 'ArrowUp') next = (i+tabs.length-1)%tabs.length;
      else if (event.key === 'Home') next = 0;
      else if (event.key === 'End') next = tabs.length-1;
      else return;
      event.preventDefault(); select(names[next],true);
    });
  });
  window.openStudySection = name => {
    if (!names.includes(name)) return;
    if (currentPage !== 'study') page('study');
    select(name);
  };
  document.addEventListener('click',event => {
    const shortcut = event.target.closest('[data-study-open]');
    if (shortcut) { window.openStudySection(shortcut.dataset.studyOpen); closeMobileMenu(); }
  });
  select(active);
})();
