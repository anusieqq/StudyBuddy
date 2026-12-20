const $ = s => document.querySelector(s);
let state, monthOffset = 0, duel = null, timer = null, noticeTimer;
const titles = {home:'Overview',chat:'Campus chat',calendar:'Calendar',study:'Study studio',duel:'Buddy duel',sources:'Campus sources',profile:'Student profile',room:"Nova's room",career:'Career studio'};
let currentPage = 'home';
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
function notify(message) {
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
  const response = await fetch('/api/' + path, opts);
  const result = await response.json();
  if (!response.ok) throw new Error(result.error || 'Something went wrong.');
  return result;
}
function page(name) {
  if (name === currentPage) return;
  document.dispatchEvent(new CustomEvent('workspace-before-page', {detail:name}));
  currentPage = name;
  document.querySelectorAll('.page').forEach(p => p.classList.toggle('hidden', p.id !== name));
  document.querySelectorAll('.nav').forEach(b => b.classList.toggle('active', b.dataset.page === name));
  $('#page-title').textContent = titles[name];
  if (name === 'calendar' && state) renderCalendar();
  window.scrollTo(0,0);
  document.dispatchEvent(new CustomEvent('workspace-page', {detail:name}));
}
document.addEventListener('click', e => {
  const target = e.target.closest('[data-page]');
  if (target) page(target.dataset.page);
});
function localDay(d) {
  return d.getFullYear() + '-' + String(d.getMonth()+1).padStart(2,'0') + '-' + String(d.getDate()).padStart(2,'0');
}
function upcoming() { return state.events.filter(e => e.day >= localDay(new Date())); }
function eventNode(e, details = false) {
  const row = el('div', undefined, 'event');
  const d = new Date(e.day + 'T12:00:00');
  const box = el('div', undefined, 'date-box');
  box.append(el('small', d.toLocaleString('en', {month:'short'})), el('span', d.getDate()));
  const info = el('div');
  const days = Math.round((Date.parse(e.day) - Date.parse(localDay(new Date()))) / 86400000);
  info.append(el('b', e.title), el('small', days === 0 ? 'Nova: Due today!' : days > 0 ? 'Nova: In ' + days + ' day' + (days === 1 ? '' : 's') : 'Past deadline'));
  if (details && e.source_excerpt) {
    info.append(el('small', e.source_excerpt));
    const link = el('a','View source'); link.href = e.source; link.target = '_blank'; link.rel = 'noopener';
    info.append(link);
  }
  row.append(box, info);
  return row;
}
function renderCalendar() {
  const grid = $('#calendar-grid'); grid.replaceChildren();
  const now = new Date();
  const first = new Date(now.getFullYear(), now.getMonth() + monthOffset, 1);
  const head = el('div', undefined, 'panel-head');
  const prev = el('button', '←', 'link'), next = el('button', '→', 'link');
  prev.onclick = () => { monthOffset--; renderCalendar(); };
  next.onclick = () => { monthOffset++; renderCalendar(); };
  head.append(prev, el('h2', first.toLocaleString('en', {month:'long',year:'numeric'})), next);
  const days = el('div', undefined, 'calendar-month');
  ['Sun','Mon','Tue','Wed','Thu','Fri','Sat'].forEach(d => days.append(el('div', d, 'day label')));
  for (let i=0;i<first.getDay();i++) days.append(el('div'));
  const count = new Date(first.getFullYear(), first.getMonth()+1, 0).getDate();
  for (let i=1;i<=count;i++) {
    const key = localDay(new Date(first.getFullYear(),first.getMonth(),i));
    const found = state.events.filter(e => e.day === key);
    const cell = el(found.length ? 'button' : 'div', i, 'day' + (found.length ? ' marked' : ''));
    cell.title = found.map(e => e.title).join(', ');
    if (found.length) cell.onclick = () => {
      $('#event-list').replaceChildren(el('h2', first.toLocaleString('en',{month:'long'}) + ' ' + i), ...found.map(e => eventNode(e,true)));
    };
    days.append(cell);
  }
  grid.append(head, days);
  const timeline = el('div', undefined, 'deadline-timeline');
  timeline.append(...state.events.map(e => eventNode(e, true)));
  $('#event-list').replaceChildren(el('h2','Deadline timeline'),timeline);
}
async function refresh() {
  state = await api('state');
  const p = state.profile;
  renderPet(state.pet);
  renderCosmetics(state.cosmetics);
  $('#profile-mini').textContent = p.major + ' · Year ' + p.year;
  const weak = state.weak[0];
  const soon = upcoming().some(e => (Date.parse(e.day) - Date.parse(localDay(new Date()))) / 86400000 <= 5);
  const urgent = upcoming().some(e => (Date.parse(e.day) - Date.parse(localDay(new Date()))) / 86400000 <= 2);
  $('#nova-pet').classList.toggle('is-worried', urgent);
  $('#calendar-avatar').className = 'buddy-avatar ' + (soon ? 'worried' : 'happy');
  $('#calendar-status').textContent = soon ? 'Nova · A deadline is coming up!' : 'Nova · Deadline reminders';
  $('#greeting').textContent = weak ? 'Last time, ' + weak.topic + ' needed a little practice. Want to give it another go?' : 'Your friendly campus buddy for deadlines, questions and study sessions.';
  $('#event-count').textContent = upcoming().length;
  $('#source-count').textContent = state.sources.length;
  $('#study-count').textContent = state.activity.filter(a => a.kind === 'deck' || a.kind === 'quiz').length;
  const recent = $('#recent-activity'); recent.replaceChildren();
  state.activity.slice(0,4).forEach(a => {
    const row = el('div', undefined, 'item');
    row.append(el('b', (a.kind === 'quiz' ? 'Duel' : a.kind === 'deck' ? 'Flashcards' : 'Campus chat') + ' · ' + a.topic));
    if (a.score !== null) row.append(el('small', 'Nova remembers a score of ' + Math.round(a.score * 100) + '%'));
    recent.append(row);
  });
  $('#home-events').replaceChildren(...upcoming().slice(0,3).map(e => eventNode(e)));
  if (!upcoming().length) $('#home-events').append(el('p','No upcoming deadlines.','muted'));
  const sourceList = $('#source-list'); sourceList.replaceChildren();
  state.sources.forEach(s => {
    const item = el('div', undefined, 'item'), a = el('a', s.title);
    a.href = s.url; a.target = '_blank'; a.rel = 'noopener';
    item.append(a, el('small', s.demo ? 'Fictional demo source' : s.url));
    sourceList.append(item);
  });
  const select = $('#deck-select'); select.replaceChildren();
  const decks = [...state.decks].sort((a,b) => Number(state.weak.some(w=>w.topic===b.topic)) - Number(state.weak.some(w=>w.topic===a.topic)));
  decks.forEach(d => {
    const option = el('option', d.topic + ' · ' + d.difficulty);
    option.value = d.id; select.append(option);
  });
  $('#start-duel').disabled = !decks.length;
  const form = $('#profile-form');
  for (const key of ['university','major','year','subjects']) form.elements[key].value = p[key] || '';
  const saved = $('#saved-decks'); saved.replaceChildren();
  state.decks.forEach(d => {
    const b = el('button', d.topic + ' · ' + d.difficulty + ' →', 'duel-option');
    b.onclick = async () => {
      try { displayCards(await api('decks/' + d.id)); }
      catch (err) { notify(err.message); }
    };
    saved.append(b);
  });
  renderCalendar();
}
function renderCosmetics(shop) {
  const root = document.documentElement;
  const find = id => shop.items.find(item => item.id === id);
  const paint = find(shop.equipped.paint), visor = find(shop.equipped.visor);
  root.style.setProperty('--nova-paint',paint.color);
  root.style.setProperty('--nova-visor',visor.color);
  root.dataset.novaHat = shop.equipped.hat;
  root.style.setProperty('--nova-hat-color',find(shop.equipped.hat).color);
  root.dataset.novaAntenna = shop.equipped.antenna;
  root.dataset.novaChest = shop.equipped.chest;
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
          await refresh(); notify('Customization saved.');
        } catch (err) { notify(err.message); button.disabled = false; }
      };
      card.append(button); grid.append(card);
    }
    section.append(grid); container.append(section);
  }
}
function makeCosmeticPreview(item,shop) {
  const isRoom = studioGroup === 'room';
  const svg = document.querySelector(isRoom ? '.room-preview .room-art' : '#nova-pet .nova-character').cloneNode(true);
  const equipped = {...shop.equipped,[item.slot]:item.id};
  const color = id => shop.items.find(i => i.id === id).color;
  if (isRoom) {
    for (const slot of ['wall','floor','rug']) svg.style.setProperty('--room-' + slot,color(equipped[slot]));
    svg.querySelectorAll('[data-window]').forEach(n => n.style.display = n.dataset.window === equipped.window ? 'block' : 'none');
    svg.querySelectorAll('[data-decor]').forEach(n => n.style.display = n.dataset.decor === equipped.shelf ? 'block' : 'none');
  } else {
    svg.style.setProperty('--nova-paint',color(equipped.paint));
    svg.style.setProperty('--nova-visor',color(equipped.visor));
    svg.style.setProperty('--nova-hat-color',color(equipped.hat));
    svg.querySelectorAll('.nv-cosmetic-hat').forEach(n => n.style.display = n.classList.contains('hat-' + equipped.hat) ? 'block' : 'none');
    svg.querySelectorAll('.nv-accessory').forEach(n => {
      const form = document.documentElement.dataset.novaForm;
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
  document.documentElement.dataset.novaForm = formKey;
  const progress = (pet.xp % 50) * 2;
  $('#nova-form').textContent = form + ' / ' + String(pet.level).padStart(2,'0');
  $('#pet-level').textContent = 'Level ' + pet.level;
  $('#pet-mood').textContent = 'Nova · ' + (state.events.some(e => { const days = (Date.parse(e.day)-Date.parse(localDay(new Date())))/86400000; return days >= 0 && days <= 2; }) ? 'Watching a deadline' : state.weak.length ? 'Ready to practice' : 'Content');
  $('#xp-fill').style.width = progress + '%';
  $('#room-xp').style.width = progress + '%';
  $('#xp-label').textContent = $('#room-xp-label').textContent = (pet.xp % 50) + ' / 50 XP';
  $('#room-form').textContent = form + ' · Level ' + pet.level;
  $('#room-mood').textContent = state.weak.length ? 'Nova remembers ' + state.weak[0].topic + ' and is ready to practice.' : 'Nova is enjoying the room.';
  const journal = $('#pet-journal'); journal.replaceChildren();
  const entries = state.activity.filter(a => a.kind === 'quiz' || a.kind === 'deck').slice(0,5);
  if (!entries.length) journal.append(el('p','Your first study activity will appear here.','muted'));
  entries.forEach(a => journal.append(el('div', (a.kind === 'quiz' ? 'Duel' : 'Flashcards') + ' · ' + a.topic + (a.score !== null ? ' · ' + Math.round(a.score*100) + '%' : ''), 'item')));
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
  const node = el('div', text, 'bubble ' + cls);
  $('#messages').append(node);
  $('#messages').scrollTop = $('#messages').scrollHeight;
  return node;
}
bindForm('#chat-form', async form => {
  const question = form.elements.question.value.trim();
  if (!question) return;
  bubble(question,'student'); form.reset();
  const waiting = bubble('Nova is thinking…','buddy');
  $('#chat-avatar').className = 'buddy-avatar thinking';
  $('#buddy-status').textContent = 'Nova · Thinking';
  try {
    const r = await api('chat',{question});
    waiting.textContent = r.answer;
    waiting.append(el('small', 'Nova · ' + r.mode));
    r.sources.forEach(s => {
      const a = el('a', s.title);
      a.href = s.url; a.target = '_blank'; a.rel = 'noopener';
      waiting.append(el('br'), a);
    });
    $('#chat-avatar').className = 'buddy-avatar ' + (r.sources.length ? 'happy' : 'worried');
    $('#buddy-status').textContent = r.sources.length ? 'Nova · Found a source' : 'Nova · No matching source';
  } catch (err) { waiting.textContent = 'Could not search sources. Please try again.'; throw err; }
});
bindForm('#event-form', async form => {
  await api('events', formObject(form)); form.reset(); await refresh(); notify('Deadline added.');
});
bindForm('#source-form', async form => {
  await api('sources', formObject(form)); form.reset(); await refresh(); notify('Source indexed.');
});
bindForm('#profile-form', async form => {
  await api('profile', formObject(form)); await refresh(); notify('Profile saved.');
});
function displayCards(deck) {
  const cards = $('#cards'); cards.replaceChildren(el('h2', deck.topic), el('p', deck.origin + ' · ' + deck.difficulty, 'muted'));
  if (deck.origin !== 'Lecture material') cards.append(el('p','Illustrative material. Check against your lecturer’s notes.','muted'));
  const opened = new Set();
  const complete = el('button',deck.reviewed ? 'Review completed' : 'Complete review · +10 SP','primary review-complete');
  complete.disabled = true;
  deck.cards.forEach((c,index) => {
    const item = el('details', undefined, 'flashcard');
    item.append(el('summary', c.question), el('p', c.answer));
    item.addEventListener('toggle', () => {
      if (item.open) opened.add(index);
      if (!deck.reviewed) complete.disabled = opened.size !== deck.cards.length;
    });
    cards.append(item);
  });
  complete.onclick = async () => {
    complete.disabled = true;
    try {
      const r = await api('decks/' + deck.id + '/review',{});
      deck.reviewed = true; complete.textContent = 'Review completed';
      await refresh(); notify(r.earned ? 'Review complete. +' + r.earned + ' SP' : 'Review already rewarded.');
    } catch (err) { complete.disabled = false; notify(err.message); }
  };
  cards.append(complete);
}
bindForm('#deck-form', async form => {
  const deck = await api('decks', new FormData(form));
  displayCards(deck);
  await refresh(); notify('Flashcards saved. Open each card to complete the review.');
});
function shuffle(items) {
  const a = [...items];
  for (let i=a.length-1;i>0;i--) {
    const j = Math.floor(Math.random()*(i+1)); [a[i],a[j]] = [a[j],a[i]];
  }
  return a;
}
$('#start-duel').onclick = async () => {
  try {
    const deck = await api('decks/' + $('#deck-select').value);
    if (!deck.cards.length) return;
    clearInterval(timer);
    const missed = new Set(state.mistakes.filter(m => m.topic === deck.topic).map(m => m.question));
    const shuffled = shuffle(deck.cards).sort((a,b) => Number(missed.has(b.question)) - Number(missed.has(a.question)));
    duel = {topic:deck.topic, cards:shuffled, index:0, correct:0, missed:[], streak:0, bestStreak:0};
    $('#duel-setup').style.display = 'none'; showQuestion();
  } catch (err) { notify(err.message); }
};
function showQuestion() {
  clearInterval(timer);
  const area = $('#duel-play'); area.replaceChildren();
  const card = duel.cards[duel.index];
  area.append(el('p','Round ' + (duel.index+1) + ' / ' + duel.cards.length + ' · Streak ' + duel.streak, 'muted'), el('h2',card.question));
  const meter = el('div',undefined,'duel-meter'), fill = el('i');
  fill.style.width = '100%'; meter.append(fill); area.append(meter);
  const clock = el('p','30 seconds remaining','muted'); area.append(clock);
  const others = [...new Set(duel.cards.map(c => c.answer).filter(a => a !== card.answer))];
  const choices = shuffle([card.answer, ...shuffle(others).slice(0,3)]);
  let answered = false;
  function answer(value) {
    if (answered) return;
    answered = true; clearInterval(timer);
    if (value === card.answer) {
      duel.correct++; duel.streak++; duel.bestStreak = Math.max(duel.bestStreak,duel.streak);
    } else { duel.missed.push(card.question); duel.streak = 0; }
    area.replaceChildren(el('p', value === card.answer ? 'Nova: Nice work! ✦' : 'Nova: We’ll practice that one again.', 'muted'), el('p','Answer: ' + card.answer));
    const next = el('button', duel.index+1 === duel.cards.length ? 'See results' : 'Next question →','primary');
    next.onclick = () => { duel.index++; if (duel.index < duel.cards.length) showQuestion(); else finishDuel(); };
    area.append(next);
  }
  if (choices.length === 1) {
    const reveal = el('button','Reveal answer','duel-option');
    reveal.onclick = () => {
      clearInterval(timer); area.append(el('p',card.answer));
      const yes = el('button','I knew it','duel-option'), no = el('button','Needs practice','duel-option');
      yes.onclick = () => answer(card.answer); no.onclick = () => answer(null);
      reveal.remove(); area.append(yes,no);
    };
    area.append(reveal);
  } else choices.forEach(c => {
    const b = el('button',c,'duel-option'); b.onclick = () => answer(c); area.append(b);
  });
  const end = Date.now()+30000;
  timer = setInterval(() => {
    const remaining = Math.max(0, Math.ceil((end-Date.now())/1000));
    clock.textContent = remaining + ' seconds remaining';
    fill.style.width = (remaining / 30 * 100) + '%';
    if (!remaining) answer(null);
  }, 250);
}
async function finishDuel() {
  const score = duel.correct / duel.cards.length;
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
  try {
    const r = await api('duel',{topic:duel.topic,score,missed:duel.missed});
    result.append(el('p','Nova: ' + r.comment,'muted'),el('b','+' + r.earned + ' SP earned')); await refresh();
  } catch (err) { notify(err.message); }
  const again = el('button','Back to decks','primary');
  again.onclick = () => { area.replaceChildren(); $('#duel-setup').style.display = ''; };
  area.append(again);
}
refresh().catch(err => notify(err.message));
