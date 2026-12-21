const $ = s => document.querySelector(s);
let state, monthOffset = 0, duel = null, timer = null, noticeTimer;
const titles = {home:'Overview',chat:'Campus chat',calendar:'Calendar',study:'Study studio',duel:'Cosmo training',sources:'Campus sources',profile:'Student profile',room:"Cosmo's room",career:'Career studio',appearance:'Appearance',organizer:'To Do & notes',missions:'Cosmo training',missionplay:'Mission session',missionpick:'Choose a mission topic'};
let currentPage = 'home';
let profileDirty = false, editingEvent = null, refreshVersion = 0;
let duelClock = null;
let selectedCalendarDay = null;
let studioGroup = 'robot', studioSlot = 'paint';
const studioSlots = {
  robot:[['paint','Body paint'],['hat','Headwear'],['visor','Display'],['antenna','Antenna'],['chest','Chest badge']],
  room:[['wall','Walls'],['floor','Floor'],['window','Window'],['shelf','Shelf object'],['rug','Rug']]
};
function el(tag, text, cls) {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  if (cls) node.className = cls;
  return node;
}
function rawEl(tag,text,cls) {
  const node = el(tag,text,cls); node.dataset.i18nSkip = ''; return node;
}
function deckCover(topic) {
  const ns = 'http://www.w3.org/2000/svg', svg = document.createElementNS(ns,'svg');
  svg.setAttribute('viewBox','0 0 220 104'); svg.setAttribute('aria-hidden','true');
  const symbols = [
    'M110 27l14 8v16l-14 8-14-8V35z M96 35l14 8 14-8 M110 43v16',
    'M110 26l5 13 14 4-14 5-5 14-5-14-14-5 14-4z',
    'M96 30h12l3 3 3-3h12v25h-12l-3 3-3-3H96z M111 33v25',
    'M98 54l12-25 12 25z M103 45h14'
  ];
  let hash = 0; for (const c of topic) hash = (hash * 31 + c.codePointAt(0)) >>> 0;
  const path = (d,cls) => { const p = document.createElementNS(ns,'path'); p.setAttribute('d',d); p.setAttribute('class',cls); svg.append(p); };
  path('M17 79h186 M25 26h26 M37 19v14 M171 70h24 M184 62v16','cover-grid');
  path('M68 35l70-13 22 12v45L90 92 68 80z','cover-shadow');
  path('M62 28l70-13 22 12-70 14z','cover-top');
  path('M62 28l22 13v43L62 71z','cover-spine');
  path('M84 41l70-14v43L84 84z','cover-front');
  path('M92 48l54-11v25L92 73z M69 37l10 6 M69 61l10 6','cover-detail');
  const emblem = document.createElementNS(ns,'g');
  emblem.setAttribute('transform','translate(5 4) rotate(-11 110 43)'); svg.append(emblem);
  const mark = document.createElementNS(ns,'path'); mark.setAttribute('d',symbols[hash % symbols.length]); mark.setAttribute('class','cover-mark'); emblem.append(mark);
  const art = el('div',undefined,'deck-art cover-tone-' + hash % 4); art.append(svg); return art;
}
async function removeResource(path) {
  const response = await fetch('/api/' + path,{method:'DELETE'});
  const result = await response.json();
  if (!response.ok) throw new Error(result.error || 'Could not remove item.');
}
function notify(message, tone) {
  if (tone) window.CosmoAudio?.play(tone);
  $('#notice').textContent = message;
  $('#notice').style.display = 'block';
  clearTimeout(noticeTimer);
  noticeTimer = setTimeout(() => $('#notice').style.display = 'none', 3500);
}
async function api(path, data) {
  const opts = data === undefined ? {} : {method:'POST'};
  if (data instanceof FormData) opts.body = data;
  else if (data !== undefined) {
    opts.headers = {'Content-Type':'application/json'};
    opts.body = JSON.stringify(data);
  }
  let response;
  try { response = await fetch('/api/' + path, opts); }
  catch (_) { throw new Error('Connection lost. Check the connection and try again.'); }
  let result;
  try { result = await response.json(); }
  catch (_) { throw new Error('The server could not complete the request. Please try again.'); }
  if (!response.ok) {
    const error = new Error(result.error || 'Something went wrong.');
    error.code = result.code; throw error;
  }
  return result;
}
function openCampusSources() {
  const editor = $('#campus-source-editor');
  if (!editor) return;
  editor.open = true;
  requestAnimationFrame(() => editor.scrollIntoView({behavior:'smooth',block:'start'}));
}
function page(name, push = true) {
  const openSources = name === 'sources';
  if (openSources) {
    name = 'chat';
    if (!push && location.hash === '#sources') history.replaceState({page:'chat'},'','#chat');
  }
  if (!Object.hasOwn(titles,name)) return;
  if (name === currentPage) { if (openSources) openCampusSources(); return; }
  if (currentPage === 'duel') pauseCountdown();
  document.dispatchEvent(new CustomEvent('workspace-before-page', {detail:name}));
  currentPage = name;
  if (name === 'duel' && !document.hidden) resumeCountdown();
  document.querySelectorAll('.page').forEach(p => p.classList.toggle('hidden', p.id !== name));
  document.querySelectorAll('.nav,.profile-button').forEach(b => {
    const active = b.dataset.page === (['duel','missionplay','missionpick'].includes(name) ? 'missions' : name);
    b.classList.toggle('active', active);
    if (active) b.setAttribute('aria-current','page');
    else b.removeAttribute('aria-current');
  });
  $('#page-title').textContent = titles[name];
  if (push) history.pushState({page:name},'', '#' + name);
  if (name === 'calendar' && state) renderCalendar();
  window.scrollTo(0,0);
  document.dispatchEvent(new CustomEvent('workspace-page', {detail:name}));
  if (openSources) openCampusSources();
}
window.addEventListener('popstate',() => page(location.hash.slice(1) || 'home',false));
function closeMobileMenu() {
  $('.sidebar').classList.remove('mobile-open');
  $('#mobile-menu').setAttribute('aria-expanded','false');
}
$('#mobile-menu').onclick = () => {
  const open = $('.sidebar').classList.toggle('mobile-open');
  $('#mobile-menu').setAttribute('aria-expanded',String(open));
};
document.addEventListener('keydown',e => {
  if (e.key === 'Escape' && $('.sidebar').classList.contains('mobile-open')) {
    closeMobileMenu(); $('#mobile-menu').focus();
  }
});
document.addEventListener('DOMContentLoaded',() => {
  let initial = location.hash.slice(1);
  if (['missionplay','missionpick'].includes(initial)) { initial = 'missions'; history.replaceState({page:'missions'},'','#missions'); }
  if (initial) page(initial,false);
  else document.querySelector('.nav[data-page="home"]').setAttribute('aria-current','page');
  document.documentElement.removeAttribute('data-initial-page');
  $('#manage-sources')?.addEventListener('click',openCampusSources);
});
document.addEventListener('click', e => {
  const target = e.target.closest('[data-page]');
  if (target) { closeMobileMenu(); page(target.dataset.page); }
});
function localDay(d) {
  return d.getFullYear() + '-' + String(d.getMonth()+1).padStart(2,'0') + '-' + String(d.getDate()).padStart(2,'0');
}
function upcoming() { return state.events.filter(e => e.day >= localDay(new Date())); }
function eventNode(e, details = false) {
  const row = el('div', undefined, 'event');
  const d = new Date(e.day + 'T12:00:00');
  const box = el('div', undefined, 'date-box');
  box.append(el('small', d.toLocaleString(uiLocale(), {month:'short'})), el('span', d.getDate()));
  const info = el('div');
  const days = Math.round((Date.parse(e.day) - Date.parse(localDay(new Date()))) / 86400000);
  info.append(localizedEl('b', e.title), el('small', days === 0 ? 'Cosmo: Due today!' : days > 0 ? 'Cosmo: In ' + days + ' day' + (days === 1 ? '' : 's') : 'Past deadline'));
  const categories = {exam:['◆','Exam'],quiz:['◈','Quiz'],scholarship:['★','Scholarship'],task:['✓','Task'],admin:['▣','Administration'],other:['•','Other']};
  const category = categories[e.type] || categories.other;
  const badge = el('span',undefined,'event-category category-' + (categories[e.type] ? e.type : 'other'));
  const mark = el('i',category[0]); mark.setAttribute('aria-hidden','true');
  badge.append(mark,el('span',category[1])); info.append(badge);
  if (details && e.source_excerpt) {
    info.append(localizedEl('small', e.source_excerpt));
    const link = el('a','View source'); link.href = e.source; link.target = '_blank'; link.rel = 'noopener';
    info.append(link);
  }
  if (details) {
    const actions = el('div',undefined,'item-actions');
    if (['exam','quiz'].includes(e.type)) {
      const plan = el('button','Create study plan','link'); plan.type = 'button';
      plan.onclick = () => window.openExamPlan?.(e);
      actions.append(plan);
    }
    if (e.source === 'manual') {
      const edit = el('button','Edit','link'); edit.type = 'button';
      edit.onclick = () => {
        editingEvent = e.id;
        $('#event-editor').open = true;
        const form = $('#event-form');
        form.elements.title.value = e.title; form.elements.day.value = e.day;
        form.elements.type.value = e.type || 'other';
        $('#event-form-title').textContent = 'Edit deadline';
        form.querySelector('[type="submit"]').textContent = 'Save changes';
        $('#cancel-event').classList.remove('hidden');
        form.scrollIntoView({block:'center',behavior:'smooth'}); form.elements.title.focus({preventScroll:true});
      };
      actions.append(edit);
    }
    const remove = el('button','Delete','link'); remove.type = 'button';
    remove.onclick = async () => {
      if (!confirm(tr('Delete this deadline?'))) return;
      remove.disabled = true;
      try {
        await removeResource('events/' + e.id);
        if (editingEvent === e.id) resetEventForm();
        await refresh(); notify('Deadline deleted.','success');
      } catch (err) { notify(err.message); remove.disabled = false; }
    };
    actions.append(remove); info.append(actions);
  }
  row.append(box, info);
  return row;
}
function clearCalendarSelection() {
  selectedCalendarDay = null;
  const form = $('#event-form');
  if (editingEvent === null && !form.elements.title.value.trim()) {
    form.reset(); $('#event-editor').open = false;
  }
}
function renderCalendar() {
  const grid = $('#calendar-grid'); grid.replaceChildren();
  const now = new Date();
  const first = new Date(now.getFullYear(), now.getMonth() + monthOffset, 1);
  const head = el('div', undefined, 'panel-head');
  const prev = el('button', '←', 'link'), next = el('button', '→', 'link');
  prev.setAttribute('aria-label','Previous month'); next.setAttribute('aria-label','Next month');
  prev.onclick = () => { monthOffset--; clearCalendarSelection(); renderCalendar(); };
  next.onclick = () => { monthOffset++; clearCalendarSelection(); renderCalendar(); };
  head.append(prev, el('h2', first.toLocaleString(uiLocale(), {month:'long',year:'numeric'})), next);
  const days = el('div', undefined, 'calendar-month');
  const mondayFirst = uiLanguage() === 'pl';
  (mondayFirst ? ['Mon','Tue','Wed','Thu','Fri','Sat','Sun'] : ['Sun','Mon','Tue','Wed','Thu','Fri','Sat']).forEach(d => days.append(el('div', d, 'day label')));
  for (let i=0;i<(first.getDay() + (mondayFirst ? 6 : 0))%7;i++) days.append(el('div'));
  const count = new Date(first.getFullYear(), first.getMonth()+1, 0).getDate();
  for (let i=1;i<=count;i++) {
    const key = localDay(new Date(first.getFullYear(),first.getMonth(),i));
    const found = state.events.filter(e => e.day === key);
    const cell = el('button', i, 'day' + (found.length ? ' marked' : ''));
    if (found.length) {
      const dots = el('span',undefined,'day-markers'); dots.setAttribute('aria-hidden','true');
      [...new Set(found.map(e => e.type || 'other'))].slice(0,4).forEach(type => {
        const dot = el('i'); dot.dataset.kind = ['exam','quiz','scholarship','task','admin'].includes(type) ? type : 'other'; dots.append(dot);
      });
      cell.append(dots);
    }
    cell.type = 'button'; cell.dataset.calendarDay = key;
    cell.setAttribute('aria-pressed',String(key === selectedCalendarDay));
    if (key === localDay(now)) { cell.classList.add('today'); cell.setAttribute('aria-current','date'); }
    const dateLabel = new Date(key + 'T12:00:00').toLocaleDateString(uiLocale(),{dateStyle:'full'});
    cell.setAttribute('aria-label',dateLabel + (found.length ? ' · ' + found.map(e => e.title).join(', ') : ''));
    if (key === selectedCalendarDay) { cell.classList.add('selected'); cell.setAttribute('aria-pressed','true'); }
    cell.title = found.map(e => e.title).join(', ');
    cell.onclick = () => {
      if (selectedCalendarDay === key) clearCalendarSelection();
      else {
        selectedCalendarDay = key;
        if (editingEvent === null) {
          $('#event-form').elements.day.value = key;
          $('#event-editor').open = true;
        }
      }
      renderCalendar();
      grid.querySelector('[data-calendar-day="' + key + '"]')?.focus({preventScroll:true});
    };
    days.append(cell);
  }
  grid.append(head, days);
  const controls = el('div',undefined,'calendar-controls');
  const today = el('button','Today','link');
  today.onclick = () => { monthOffset = 0; clearCalendarSelection(); renderCalendar(); };
  controls.append(today); grid.append(controls);
  const visibleEvents = state.events.filter(e => !selectedCalendarDay || e.day === selectedCalendarDay);
  const timeline = el('div', undefined, 'deadline-timeline');
  timeline.append(...visibleEvents.map(e => eventNode(e, true)));
  if (!visibleEvents.length) timeline.append(el('p','No deadlines in this view.','muted'));
  const heading = el('div',undefined,'calendar-controls');
  const title = selectedCalendarDay
    ? new Date(selectedCalendarDay + 'T12:00:00').toLocaleDateString(uiLocale(),{dateStyle:'long'})
    : 'All events';
  heading.append(el('h2',title));
  if (selectedCalendarDay) {
    const scope = el('button','Show all events','link');
    scope.onclick = () => { clearCalendarSelection(); renderCalendar(); };
    heading.append(scope);
  }
  $('#event-list').replaceChildren(heading,timeline);
}
async function refresh() {
  const version = ++refreshVersion;
  let next;
  try { next = await api('state'); }
  catch (err) {
    if (version === refreshVersion) $('#connection-warning').classList.remove('hidden');
    throw err;
  }
  if (version !== refreshVersion) return;
  $('#connection-warning').classList.add('hidden');
  const previousUniversity = state?.profile?.university;
  state = next;
  if (previousUniversity && previousUniversity.toLowerCase() !== state.profile.university.toLowerCase()) {
    $('#messages').append(el('p','University changed. New questions use your current university sources.','muted'));
  }
  const p = state.profile;
  renderPet(state.pet);
  renderCosmetics(state.cosmetics);
  $('#profile-mini').textContent = p.major + ' · Year ' + p.year;
  const weak = state.weak[0];
  const soon = upcoming().some(e => (Date.parse(e.day) - Date.parse(localDay(new Date()))) / 86400000 <= 5);
  const urgent = upcoming().some(e => (Date.parse(e.day) - Date.parse(localDay(new Date()))) / 86400000 <= 2);
  $('#cosmo-pet').classList.toggle('is-worried', urgent);
  $('#calendar-avatar').className = 'buddy-avatar ' + (soon ? 'worried' : 'happy');
  $('#calendar-status').textContent = soon ? 'Cosmo · A deadline is coming up!' : 'Cosmo · Deadline reminders';
  $('#greeting').textContent = weak ? 'Last time, ' + weak.topic + ' needed a little practice. Want to give it another go?' : 'Your friendly campus buddy for deadlines, questions and study sessions.';
  $('#event-count').textContent = upcoming().length;
  $('#source-count').textContent = state.sources.length;
  $('#study-count').textContent = state.activity.filter(a => a.kind === 'deck' || a.kind === 'quiz').length;
  $('#home-events').replaceChildren(...upcoming().slice(0,3).map(e => eventNode(e)));
  if (!upcoming().length) $('#home-events').append(el('p','No upcoming deadlines.','muted'));
  const sourceList = $('#source-list'); sourceList.replaceChildren();
  const chatSources = $('#chat-source-summary'); chatSources.replaceChildren();
  state.sources.slice(0,5).forEach(s => chatSources.append(localizedEl('p',s.title,'source-summary')));
  $('#chat-web-notice').classList.toggle('hidden',!!state.sources.length);
  if (!state.sources.length) chatSources.append(el('p','No campus sources added yet.','muted'));
  state.sources.forEach(s => {
    const item = el('div', undefined, 'item'), a = localizedEl('a', s.title);
    a.href = s.url; a.target = '_blank'; a.rel = 'noopener';
    item.append(a, s.demo ? el('small','Fictional demo source') : rawEl('small',s.url));
    const actions = el('div',undefined,'item-actions');
    if (!s.demo) {
      const reload = el('button','Refresh source','link'); reload.type = 'button';
      reload.onclick = async () => {
        reload.disabled = true;
        try { await api('sources',{url:s.url}); await refresh(); notify('Source updated.'); }
        catch (err) { notify(err.message); reload.disabled = false; }
      };
      actions.append(reload);
    }
    const remove = el('button','Remove source','link'); remove.type = 'button';
    remove.onclick = async () => {
      if (!confirm(tr('Remove this source and its imported deadlines?'))) return;
      remove.disabled = true;
      try { await removeResource('sources/' + s.id); await refresh(); notify('Source removed.'); }
      catch (err) { notify(err.message); remove.disabled = false; }
    };
    actions.append(remove); item.append(actions);
    sourceList.append(item);
  });
  if (!state.sources.length) sourceList.append(el('p','No sources yet. Add a university page above.','muted'));
  const select = $('#deck-select'), previousDuelDeck = select.value; select.replaceChildren();
  const duelCards = $('#duel-deck-cards'); duelCards.replaceChildren();
  const decks = [...state.decks].sort((a,b) => Number(state.weak.some(w=>w.topic===b.topic)) - Number(state.weak.some(w=>w.topic===a.topic)));
  decks.forEach(d => {
    const option = localizedEl('option', d.topic + ' · ' + tr(d.difficulty));
    option.dataset.deckLabel = d.topic; option.dataset.difficulty = d.difficulty;
    option.dataset.deckLabel = d.topic; option.dataset.difficulty = d.difficulty;
    option.value = d.id; select.append(option);
    const tile = el('button',undefined,'idea-card topic-choice'); tile.type = 'button'; tile.dataset.deckId = d.id;
    tile.append(deckCover(d.topic),localizedEl('strong',d.topic),el('small',d.difficulty));
    tile.onclick = () => {
      select.value = String(d.id);
      duelCards.querySelectorAll('button').forEach(b => b.setAttribute('aria-pressed',String(b === tile)));
    };
    duelCards.append(tile);
  });
  if ([...select.options].some(o => o.value === previousDuelDeck)) select.value = previousDuelDeck;
  duelCards.querySelectorAll('button').forEach(b => b.setAttribute('aria-pressed',String(b.dataset.deckId === select.value)));
  $('#start-duel').disabled = !decks.length;
  window.renderStudent?.(state.student);
  const saved = $('#saved-decks'); saved.replaceChildren();
  state.decks.forEach(d => {
    const row = el('article',undefined,'saved-deck');
    row.dataset.topic = d.topic;
    const b = el('button',undefined,'deck-card-open'); b.type = 'button';
    const caption = el('span',undefined,'deck-caption');
    caption.append(localizedEl('strong',d.topic),el('small',d.difficulty),el('span','Open deck →','deck-open-label'));
    b.append(deckCover(d.topic),caption);
    b.onclick = async () => {
      try { displayCards(await api('decks/' + d.id)); $('#cards').scrollIntoView({behavior:'smooth',block:'start'}); }
      catch (err) { notify(err.message); }
    };
    const remove = el('button','Delete','link'); remove.type = 'button';
    remove.onclick = async () => {
      if (!confirm(tr('Delete this deck?'))) return;
      remove.disabled = true;
      try {
        await removeResource('decks/' + d.id);
        if ($('#cards').dataset.deckId === String(d.id)) { $('#cards').replaceChildren(); delete $('#cards').dataset.deckId; }
        if (duel && duel.deckId === d.id) {
          clearInterval(timer); duelClock = null; duel = null;
          $('#duel-play').replaceChildren(); $('#duel-setup').style.display = '';
        }
        await refresh(); notify('Deck deleted.');
      } catch (err) { notify(err.message); remove.disabled = false; }
    };
    row.append(b,remove); saved.append(row);
  });
  if (!state.decks.length) saved.append(el('p','No saved decks yet. Create your first deck above.','muted'));
  filterDecks();
  renderCalendar();
  document.dispatchEvent(new CustomEvent('workspace-state'));
}
function renderCosmetics(shop) {
  const root = document.documentElement;
  const find = id => shop.items.find(item => item.id === id);
  const paint = find(shop.equipped.paint), visor = find(shop.equipped.visor);
  root.style.setProperty('--cosmo-paint',paint.color);
  root.style.setProperty('--cosmo-visor',visor.color);
  root.dataset.cosmoHat = shop.equipped.hat;
  root.style.setProperty('--cosmo-hat-color',find(shop.equipped.hat).color);
  root.dataset.cosmoAntenna = shop.equipped.antenna;
  root.dataset.cosmoChest = shop.equipped.chest;
  for (const slot of ['wall','floor','window','shelf','rug']) {
    root.setAttribute('data-room-' + slot,shop.equipped[slot]);
    root.style.setProperty('--room-' + slot,find(shop.equipped[slot]).color);
  }
  document.querySelectorAll('[data-decor]').forEach(n => n.classList.toggle('selected',n.dataset.decor === shop.equipped.shelf));
  document.querySelectorAll('[data-window]').forEach(n => n.classList.toggle('selected',n.dataset.window === shop.equipped.window));
  $('#home-points').textContent = 'Free';
  $('#shop-balance').textContent = 'Free testing';
  for (const group of ['robot','room']) {
    const tab = $('#studio-' + group);
    tab.setAttribute('aria-pressed',String(studioGroup === group));
    tab.onclick = () => {
      studioGroup = group; studioSlot = studioSlots[group][0][0]; renderCosmetics(shop);
    };
  }
  const categories = $('#studio-categories'); categories.replaceChildren();
  for (const [slot,label] of studioSlots[studioGroup]) {
    const button = el('button',label,'category-button');
    button.setAttribute('aria-pressed',String(studioSlot === slot));
    button.onclick = () => { studioSlot = slot; renderCosmetics(shop); };
    categories.append(button);
  }
  const container = $('#cosmetic-shop'); container.replaceChildren();
  for (const [slot,label] of studioSlots[studioGroup].filter(([key]) => key === studioSlot)) {
    const section = el('div',undefined,'shop-section');
    section.append(el('h3',label));
    const grid = el('div',undefined,'shop-grid');
    for (const item of shop.items.filter(i => i.slot === slot)) {
      const card = el('div',undefined,'cosmetic-card');
      const swatch = el('div',undefined,'cosmetic-swatch swatch-' + slot);
      swatch.style.setProperty('--swatch',item.color);
      swatch.setAttribute('aria-hidden','true');
      swatch.append(makeCosmeticPreview(item,shop));
      card.append(swatch,el('b',item.name),el('small','Free'));
      const equipped = shop.equipped[slot] === item.id;
      const button = el('button',equipped ? 'Equipped' : 'Equip','duel-option');
      button.disabled = equipped;
      button.onclick = async () => {
        button.disabled = true;
        try {
          await api('cosmetics',{action:'equip',item:item.id});
          await refresh(); notify('Customization saved.','success');
        } catch (err) { notify(err.message); button.disabled = false; }
      };
      card.append(button); grid.append(card);
    }
    section.append(grid); container.append(section);
  }
}
function makeCosmeticPreview(item,shop) {
  const isRoom = studioGroup === 'room';
  const svg = document.querySelector(isRoom ? '.room-preview .room-art' : '#cosmo-pet .cosmo-character').cloneNode(true);
  const equipped = {...shop.equipped,[item.slot]:item.id};
  const color = id => shop.items.find(i => i.id === id).color;
  if (isRoom) {
    for (const slot of ['wall','floor','rug']) svg.style.setProperty('--room-' + slot,color(equipped[slot]));
    svg.querySelectorAll('[data-window]').forEach(n => n.style.display = n.dataset.window === equipped.window ? 'block' : 'none');
    svg.querySelectorAll('[data-decor]').forEach(n => n.style.display = n.dataset.decor === equipped.shelf ? 'block' : 'none');
  } else {
    svg.style.setProperty('--cosmo-paint',color(equipped.paint));
    svg.style.setProperty('--cosmo-visor',color(equipped.visor));
    svg.style.setProperty('--cosmo-hat-color',color(equipped.hat));
    svg.querySelectorAll('.nv-cosmetic-hat').forEach(n => n.style.display = n.classList.contains('hat-' + equipped.hat) ? 'block' : 'none');
    svg.querySelectorAll('.nv-accessory').forEach(n => {
      const form = document.documentElement.dataset.cosmoForm;
      n.style.display = equipped.hat === 'auto' && n.classList.contains('nv-' + form) ? 'block' : 'none';
    });
    svg.querySelectorAll('.signal-tip').forEach(n => n.style.display = n.classList.contains('signal-' + equipped.antenna) ? 'block' : 'none');
    svg.querySelector('.nv-tail').style.display = equipped.antenna === 'antenna_default' ? 'block' : 'none';
    svg.querySelectorAll('.chest-symbol').forEach(n => n.style.display = n.classList.contains('chest-' + equipped.chest) ? 'block' : 'none');
    svg.querySelector('.chest-lines').style.display = equipped.chest === 'chest_default' ? 'block' : 'none';
  }
  return svg;
}
function renderPet(pet) {
  const form = pet.form;
  const formKey = form.split(' ')[0].toLowerCase();
  document.documentElement.dataset.cosmoForm = formKey;
  const progress = (pet.xp % 50) * 2;
  $('#cosmo-form').textContent = form + ' / ' + String(pet.level).padStart(2,'0');
  $('#pet-level').textContent = 'Level ' + pet.level;
  $('#pet-mood').textContent = 'Cosmo · ' + (state.events.some(e => { const days = (Date.parse(e.day)-Date.parse(localDay(new Date())))/86400000; return days >= 0 && days <= 2; }) ? 'Watching a deadline' : state.weak.length ? 'Ready to practice' : 'Content');
  $('#xp-fill').style.width = progress + '%';
  $('#room-xp').style.width = progress + '%';
  $('#xp-label').textContent = $('#room-xp-label').textContent = (pet.xp % 50) + ' / 50 XP';
  $('#room-form').textContent = form + ' · Level ' + pet.level;
  $('#room-mood').textContent = state.weak.length ? 'Cosmo remembers ' + state.weak[0].topic + ' and is ready to practice.' : 'Cosmo is enjoying the room.';
}
function bindForm(selector, handler) {
  $(selector).addEventListener('submit', async e => {
    e.preventDefault();
    const button = e.currentTarget.querySelector('button');
    button.disabled = true;
    try { await handler(e.currentTarget); } catch (err) { notify(err.message); }
    finally { button.disabled = false; }
  });
}
function formObject(form) { return Object.fromEntries(new FormData(form)); }
function bubble(text, cls) {
  const node = cls === 'student' ? rawEl('div',text,'bubble ' + cls) : el('div', text, 'bubble ' + cls);
  $('#messages').append(node);
  $('#messages').scrollTop = $('#messages').scrollHeight;
  return node;
}
bindForm('#chat-form', async form => {
  const question = form.elements.question.value.trim();
  if (!question) return;
  bubble(question,'student'); form.reset();
  const waiting = bubble('Cosmo is thinking…','buddy');
  $('#chat-avatar').className = 'buddy-avatar thinking';
  $('#buddy-status').textContent = 'Cosmo · Thinking';
  try {
    const r = await api('chat',{question,language:uiLanguage()});
    waiting.replaceChildren(localizedEl('span',r.answer));
    const modes = {'AI':'AI answer','demo':'Demo source search','source search':'Source search · offline','source search (API unavailable)':'Source search · AI unavailable',
      'web AI':'Web search · AI summary','web search':'Web search · snippets','web unavailable':'Web search unavailable'};
    waiting.append(el('small',modes[r.mode] || 'Source search · offline','answer-mode'));
    if (r.warning) waiting.append(rawEl('p',r.warning,'web-notice'));
    r.sources.forEach(s => {
      const a = localizedEl('a', s.title);
      a.href = s.url; a.target = '_blank'; a.rel = 'noopener';
      waiting.append(el('br'), a);
    });
    const found = r.sources.length && r.mode !== 'web unavailable';
    $('#chat-avatar').className = 'buddy-avatar ' + (found ? 'happy' : 'worried');
    $('#buddy-status').textContent = found ? 'Cosmo · Found a source' : 'Cosmo · No matching source';
    $('#messages').scrollTop = $('#messages').scrollHeight;
  } catch (err) {
    waiting.textContent = 'Could not search sources. Please try again.';
    $('#chat-avatar').className = 'buddy-avatar worried';
    $('#buddy-status').textContent = 'Cosmo · Ready to help';
    throw err;
  }
});
function resetEventForm() {
  editingEvent = null;
  const form = $('#event-form'); form.reset();
  $('#event-form-title').textContent = 'Add a deadline';
  form.querySelector('[type="submit"]').textContent = 'Add';
  $('#cancel-event').classList.add('hidden');
  $('#event-editor').open = false;
}
$('#cancel-event').onclick = resetEventForm;
$('#event-editor').addEventListener('toggle',() => {
  if ($('#event-editor').open && editingEvent === null && !$('#event-form').elements.day.value) {
    $('#event-form').elements.day.value = selectedCalendarDay || localDay(new Date());
  }
});
bindForm('#event-form', async form => {
  const editing = editingEvent !== null;
  const values = formObject(form);
  const result = await api(editing ? 'events/' + editingEvent : 'events', values);
  const day = new Date(values.day + 'T12:00:00'), now = new Date();
  monthOffset = (day.getFullYear() - now.getFullYear()) * 12 + day.getMonth() - now.getMonth();
  selectedCalendarDay = values.day;
  resetEventForm(); await refresh();
  notify(result.duplicate ? 'This deadline already exists.' : editing ? 'Deadline updated.' : 'Deadline added.');
});
bindForm('#source-form', async form => {
  const result = await api('sources', formObject(form));
  form.reset(); await refresh(); notify(result.updated ? 'Source updated.' : 'Source indexed.');
});
function filterDecks() {
  const query = $('#deck-filter')?.value.trim().toLocaleLowerCase() || '';
  document.querySelectorAll('#saved-decks .saved-deck').forEach(row => {
    row.hidden = !(row.dataset.topic + ' ' + row.textContent).toLocaleLowerCase().includes(query);
  });
}
$('#deck-filter')?.addEventListener('input',filterDecks);
window.openKnowledgeShelf = async topic => {
  window.openStudySection?.('library');
  $('#deck-filter').value = topic; filterDecks();
  const matching = (state?.decks || []).filter(d => d.topic === topic);
  if (matching.length === 1) {
    try { displayCards(await api('decks/' + matching[0].id)); } catch (error) { notify(error.message); }
  } else $('#saved-decks').scrollIntoView({behavior:'smooth',block:'start'});
};
function displayCards(deck) {
  window.openStudySection?.('library');
  const cards = $('#cards'); cards.dataset.deckId = deck.id;
  const meta = el('p',undefined,'muted');
  meta.append(el('span',deck.origin),document.createTextNode(' · '),el('span',deck.difficulty));
  cards.replaceChildren(localizedEl('h2', deck.topic),meta);
  if (deck.origin !== 'Lecture material') cards.append(el('p','Illustrative material. Check against your lecturer’s notes.','muted'));
  const opened = new Set();
  const complete = el('button',deck.reviewed ? 'Review completed' : 'Complete review · +10 SP','primary review-complete');
  complete.disabled = true;
  let index = 0;
  const browser = el('div',undefined,'flashcard-browser');
  function drawCard() {
    if (!deck.cards.length) return;
    const card = deck.cards[index], face = el('div',undefined,'flashcard-face');
    face.append(el('small','Question'),localizedEl('h3',card.question));
    const flip = el('button','Reveal answer','primary'); flip.type = 'button';
    flip.onclick = () => {
      face.classList.add('is-revealed'); face.replaceChildren(el('small','Answer'),localizedEl('p',card.answer,'flashcard-answer'));
      opened.add(index); complete.disabled = deck.reviewed || opened.size !== deck.cards.length;
      flip.disabled = true;
    };
    const nav = el('div',undefined,'flashcard-navigation');
    const prev = el('button','Previous','link'), next = el('button','Next','link');
    prev.type = next.type = 'button'; prev.disabled = index === 0; next.disabled = index === deck.cards.length-1;
    prev.onclick = () => { index--; drawCard(); }; next.onclick = () => { index++; drawCard(); };
    nav.append(prev,rawEl('b',(index+1) + ' / ' + deck.cards.length),next);
    browser.replaceChildren(face,flip,nav);
  }
  drawCard(); cards.append(browser);
  complete.onclick = async () => {
    complete.disabled = true;
    try {
      const r = await api('decks/' + deck.id + '/review',{});
      deck.reviewed = true; complete.textContent = 'Review completed';
      await refresh(); notify(r.earned ? 'Review complete. +' + r.earned + ' SP' : 'Review already rewarded.',r.earned ? 'success' : null);
    } catch (err) { complete.disabled = false; notify(err.message); }
  };
  cards.append(complete);
  const tools = el('div',undefined,'deck-tools');
  const edit = el('button','Edit deck','link'); edit.type = 'button';
  edit.onclick = () => window.openDeckEditor?.(deck,true);
  const share = el('a','Download shared deck'); share.href = '/api/decks/' + deck.id + '/export';
  const rating = el('select'); rating.setAttribute('aria-label','Rate this deck');
  const empty = el('option','Rate this deck'); empty.value = ''; rating.append(empty);
  for (let i=1;i<=5;i++) { const option = el('option',i + ' / 5'); option.value = i; rating.append(option); }
  rating.value = deck.rating || '';
  rating.onchange = async () => {
    try { await api('decks/' + deck.id + '/rating',{rating:Number(rating.value)}); notify('Rating saved.'); }
    catch (error) { notify(error.message); }
  };
  const group = el('button','Group practice','link'); group.type = 'button';
  group.onclick = () => window.openGroupPractice?.(deck);
  const challenge = el('button','Challenge a friend','link'); challenge.type = 'button';
  challenge.onclick = () => window.shareChallenge?.(deck);
  tools.append(edit,share,rating,group,challenge);
  if (deck.shared_rating) tools.append(el('small','Shared rating · ' + deck.shared_rating + ' / 5'));
  cards.append(tools);
  const history = el('div',undefined,'group-history'); cards.append(history);
  api('decks/' + deck.id + '/group-practice').then(data => {
    if (!history.isConnected || !data.results.length) return;
    history.append(el('small','Recent group practice'));
    for (const result of data.results) history.append(el('p',result.created.slice(0,10) + ' · ' + result.scores.join(' / '),'muted'));
  }).catch(() => {});
  cards.scrollIntoView({behavior:'smooth',block:'start'});
}
bindForm('#deck-form', async form => {
  const files = [...form.elements.file.files,...form.elements.photo.files];
  if (files.length > 20 || files.some(file => file.size > 12*1024*1024)) throw new Error('Choose up to 20 files, each under 12 MB.');
  const button = form.querySelector('button'), label = 'Generate flashcards →';
  button.textContent = 'Generating draft...';
  try {
    const data = new FormData(form); data.set('language',uiLanguage());
    const deck = await api('decks/preview',data); window.openDeckEditor(deck,false);
  }
  finally { button.textContent = label; }
});
function shuffle(items) {
  const a = [...items];
  for (let i=a.length-1;i>0;i--) {
    const j = Math.floor(Math.random()*(i+1)); [a[i],a[j]] = [a[j],a[i]];
  }
  return a;
}
$('#start-duel').onclick = async () => {
  const start = $('#start-duel'); start.disabled = true;
  try {
    const deck = await api('decks/' + $('#deck-select').value);
    if (!deck.cards.length) return;
    clearInterval(timer);
    const missed = new Set(state.mistakes.filter(m => m.topic === deck.topic).map(m => m.question));
    const shuffled = shuffle(deck.cards).sort((a,b) => Number(missed.has(b.question)) - Number(missed.has(a.question)));
    duel = {sessionId:globalThis.crypto?.randomUUID?.() || Date.now() + '-' + Math.random(),
      deckId:deck.id,topic:deck.topic, cards:shuffled, index:0, correct:0, missed:[], streak:0, bestStreak:0};
    $('#duel-setup').style.display = 'none'; showQuestion();
  } catch (err) { notify(err.message); }
  finally { start.disabled = false; }
};
function pauseCountdown() {
  if (!duelClock || duelClock.deadline === null) return;
  duelClock.remaining = Math.max(0,duelClock.deadline - Date.now());
  duelClock.deadline = null; clearInterval(timer);
}
function resumeCountdown() {
  if (!duelClock || duelClock.deadline !== null) return;
  duelClock.deadline = Date.now() + duelClock.remaining;
  duelClock.tick();
  if (duelClock) timer = setInterval(() => duelClock && duelClock.tick(),250);
}
document.addEventListener('visibilitychange',() => {
  if (document.hidden) pauseCountdown();
  else if (currentPage === 'duel') resumeCountdown();
});
function showQuestion() {
  clearInterval(timer);
  const area = $('#duel-play'); area.replaceChildren();
  const card = duel.cards[duel.index];
  area.append(el('p','Round ' + (duel.index+1) + ' / ' + duel.cards.length + ' · Streak ' + duel.streak, 'muted'), localizedEl('h2',card.question));
  const meter = el('div',undefined,'duel-meter'), fill = el('i');
  fill.style.width = '100%'; meter.append(fill); area.append(meter);
  const clock = el('p','30 seconds remaining','muted'); area.append(clock);
  const others = [...new Set(duel.cards.map(c => c.answer).filter(a => a !== card.answer))];
  const choices = shuffle([card.answer, ...shuffle(others).slice(0,3)]);
  let answered = false;
  function answer(value) {
    if (answered) return;
    answered = true; clearInterval(timer); duelClock = null;
    window.CosmoAudio?.play(value === card.answer ? 'correct' : 'wrong');
    document.dispatchEvent(new CustomEvent('cosmo-feedback',{detail:value === card.answer ? 'quiet-good' : 'bad'}));
    if (value === card.answer) {
      duel.correct++; duel.streak++; duel.bestStreak = Math.max(duel.bestStreak,duel.streak);
    } else { duel.missed.push(card.question); duel.streak = 0; }
    const feedback = el('div',undefined,'answer-feedback ' + (value === card.answer ? 'correct' : 'incorrect'));
    feedback.setAttribute('role','status');
    const reference = el('p'); reference.append(el('span','Answer:'),document.createTextNode(' '),localizedEl('span',card.answer));
    if (value !== card.answer) feedback.append(el('p','Cosmo: We’ll practice that one again.','muted'));
    feedback.append(reference);
    area.replaceChildren(feedback);
    const next = el('button', duel.index+1 === duel.cards.length ? 'See results' : 'Next question →','primary');
    next.onclick = () => { duel.index++; if (duel.index < duel.cards.length) showQuestion(); else finishDuel(); };
    area.append(next);
  }
  if (choices.length === 1) {
    const reveal = el('button','Reveal answer','duel-option');
    reveal.onclick = () => {
      area.append(localizedEl('p',card.answer));
      const yes = el('button','I knew it','duel-option'), no = el('button','Needs practice','duel-option');
      yes.dataset.sfx = no.dataset.sfx = 'silent';
      yes.onclick = () => answer(card.answer); no.onclick = () => answer(null);
      reveal.remove(); area.append(yes,no);
    };
    area.append(reveal);
  } else choices.forEach(c => {
    const b = localizedEl('button',c,'duel-option'); b.dataset.sfx = 'silent'; b.onclick = () => answer(c); area.append(b);
  });
  duelClock = {remaining:30000,deadline:null,tick:() => {
    const remaining = Math.max(0, Math.ceil((duelClock.deadline-Date.now())/1000));
    clock.textContent = remaining + ' seconds remaining';
    fill.style.width = (remaining / 30 * 100) + '%';
    if (!remaining) answer(null);
  }};
  if (!document.hidden && currentPage === 'duel') resumeCountdown();
}
async function finishDuel() {
  const finished = duel, score = finished.correct / finished.cards.length;
  const area = $('#duel-play');
  const grade = score >= .95 ? 'S' : score >= .8 ? 'A' : score >= .6 ? 'B' : 'C';
  const result = el('div',undefined,'duel-result' + (score >= .8 ? ' victory' : ''));
  result.append(el('div',grade,'duel-grade'),el('h2','Score: ' + duel.correct + ' / ' + duel.cards.length),
    el('p','Best streak: ' + duel.bestStreak,'muted'));
  if (score >= .8) {
    const sparks = el('div',undefined,'victory-sparks'); sparks.setAttribute('aria-hidden','true');
    for (let i=0;i<12;i++) { const bit = el('i'); bit.style.setProperty('--i',i); sparks.append(bit); }
    result.append(sparks);
  }
  area.replaceChildren(result);
  const retry = el('button','Retry saving result','link'); retry.hidden = true;
  result.append(retry);
  const saveResult = async () => {
    retry.disabled = true;
    try {
      const r = await api('duel',{session_id:finished.sessionId,deck_id:finished.deckId,topic:finished.topic,score,missed:finished.missed});
      retry.remove();
      result.append(el('p',r.comment,'muted'),el('b','+' + r.earned + ' SP earned'));
      try { await refresh(); } catch (err) { notify(err.message); }
    } catch (err) { retry.hidden = false; retry.disabled = false; notify(err.message); }
  };
  retry.onclick = saveResult;
  saveResult();
  const again = el('button','Back to decks','primary');
  again.onclick = () => { area.replaceChildren(); $('#duel-setup').style.display = ''; };
  area.append(again);
}
refresh().catch(err => notify(err.message));
$('#retry-workspace').onclick = async () => {
  const button = $('#retry-workspace'); button.disabled = true;
  try { await refresh(); } catch (err) { notify(err.message); }
  finally { button.disabled = false; }
};
document.addEventListener('language-change',() => {
  document.querySelectorAll('[data-deck-label]').forEach(node => {
    node.textContent = node.dataset.deckLabel + ' · ' + tr(node.dataset.difficulty) + (node.tagName === 'BUTTON' ? ' →' : '');
  });
  if (!state) return;
  renderCalendar();
  $('#home-events').replaceChildren(...upcoming().slice(0,3).map(e => eventNode(e)));
  if (!upcoming().length) $('#home-events').append(el('p','No upcoming deadlines.','muted'));
});
