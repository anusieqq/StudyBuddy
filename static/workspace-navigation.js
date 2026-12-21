// Search opens existing tools directly, including their common starting actions.
(() => {
  const dialog = $('#workspace-search'), input = $('#workspace-query');
  const results = $('#workspace-search-results'), trigger = $('#workspace-search-trigger');
  const entries = [
    ['Overview','Przegląd','home','home'],
    ['Study studio','Studio nauki','learning','study'],
    ['Make flashcards','Utwórz fiszki','cards notes','cards'],
    ['Review flashcards','Powtórz fiszki','review powtórka','review'],
    ['Study for an exam','Przygotuj się do egzaminu','exam plan egzamin','exam'],
    ['Cosmo training','Trening z Cosmo','missions quiz tutor','missions'],
    ['Calendar','Kalendarz','dates deadlines terminy','calendar'],
    ['To Do & notes','Zadania i notatki','tasks notes zadania','organizer'],
    ['Campus chat','Czat uczelniany','university sources uczelnia źródła','chat'],
    ["Cosmo's room",'Pokój Cosmo','customize robot wygląd','room'],
    ['Career studio','Studio kariery','CV portfolio','career'],
    ['Appearance','Wygląd','theme colors kolory motyw','appearance'],
    ['Student profile','Profil studenta','settings account profil','profile']
  ];
  let matches = [], selected = 0, returnFocus = null;
  const normalize = value => String(value).toLowerCase().normalize('NFD')
    .replace(/[\u0300-\u036f]/g,'').replaceAll('ł','l').trim();
  function run(action) {
    dialog.close();
    if (action === 'cards') window.openStudySection?.('generate');
    else if (action === 'review') window.startReview?.(5);
    else if (action === 'exam') $('#start-exam').click();
    else page(action);
  }
  function select(index, scroll = false) {
    if (!matches.length) return;
    selected = (index + matches.length) % matches.length;
    [...results.children].forEach((node,i) => {
      node.classList.toggle('selected',i === selected);
      node.setAttribute('aria-selected',String(i === selected));
    });
    input.setAttribute('aria-activedescendant','workspace-result-' + selected);
    if (scroll) results.children[selected]?.scrollIntoView({block:'nearest'});
  }
  function render() {
    const terms = normalize(input.value).split(/\s+/).filter(Boolean);
    matches = entries.filter(entry => terms.every(term => normalize(entry.slice(0,3).join(' ')).includes(term)));
    results.replaceChildren();
    if (!matches.length) {
      results.append(el('p','No matching tools. Try a different search.','search-empty'));
      input.removeAttribute('aria-activedescendant'); return;
    }
    matches.forEach(([en,pl,keywords,action],i) => {
      const option = el('button',uiLanguage() === 'pl' ? pl : en,'search-result');
      option.type = 'button'; option.id = 'workspace-result-' + i;
      option.setAttribute('role','option'); option.tabIndex = -1;
      option.append(el('span','↗','search-result-arrow'));
      option.onclick = () => run(action); results.append(option);
    });
    select(0);
  }
  function open() {
    if (dialog.open || document.querySelector('dialog[open]')) return;
    returnFocus = document.activeElement;
    input.value = ''; render(); input.setAttribute('aria-expanded','true'); dialog.showModal(); input.focus();
  }
  results.setAttribute('role','listbox'); results.id = 'workspace-search-results';
  input.setAttribute('role','combobox'); input.setAttribute('aria-expanded','false');
  input.setAttribute('aria-controls',results.id); input.setAttribute('aria-autocomplete','list');
  trigger.onclick = open;
  $('#close-workspace-search').onclick = () => dialog.close();
  dialog.addEventListener('close',() => {
    input.setAttribute('aria-expanded','false');
    if (returnFocus?.isConnected) returnFocus.focus();
  });
  input.addEventListener('input',render);
  input.addEventListener('keydown',event => {
    if (event.key === 'ArrowDown' || event.key === 'ArrowUp') {
      event.preventDefault(); select(selected + (event.key === 'ArrowDown' ? 1 : -1),true);
    } else if (event.key === 'Enter' && matches.length) {
      event.preventDefault(); run(matches[selected][3]);
    }
  });
  document.addEventListener('keydown',event => {
    if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === 'k') {
      event.preventDefault(); if (dialog.open) dialog.close(); else open();
    }
  });
  function markMobile() {
    document.querySelectorAll('.mobile-shortcuts [data-page]').forEach(button => {
      if (button.dataset.page === currentPage) button.setAttribute('aria-current','page');
      else button.removeAttribute('aria-current');
    });
  }
  document.addEventListener('workspace-page',markMobile); markMobile();
  document.addEventListener('language-change',() => { if (dialog.open) render(); });
})();
