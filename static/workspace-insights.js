(() => {
  let version = 0;
  const percent = n => n == null ? '—' : Math.round(n*100) + '%';
  const settings = $('.quick-settings');
  document.addEventListener('click',event => { if (!settings.contains(event.target)) settings.open = false; });
  document.addEventListener('keydown',event => {
    if (event.key === 'Escape' && settings.open) { settings.open = false; settings.querySelector('summary').focus(); }
  });
  function studyExam() {
    const exam = state?.events.find(e => ['exam','quiz'].includes(e.type) && e.day >= localDay(new Date()));
    page('calendar');
    if (exam) window.openExamPlan?.(exam);
    else { $('#event-editor').open = true; $('#event-form').elements.type.value = 'exam'; }
  }
  function review() { page('study'); window.startReview?.(5); }
  $('#start-exam').onclick = studyExam;
  $('#start-home-review').onclick = review;
  document.querySelectorAll('[data-question]').forEach(button => button.onclick = () => {
    const input = $('#chat-form').elements.question;
    input.value = tr(button.dataset.question); input.focus();
  });
  bindForm('#calendar-import', async form => {
    const result = await api('calendar/import',new FormData(form));
    form.reset(); await refresh();
    notify(tr('Calendar import complete.') + ' ' + result.imported + ' / ' + (result.imported+result.skipped),'success');
  });

  function recommendation(data) {
    const box = $('#home-recommendation'); box.replaceChildren();
    const exam = state.events.find(e => ['exam','quiz'].includes(e.type) && e.day >= localDay(new Date()) &&
      Date.parse(e.day)-Date.parse(localDay(new Date())) <= 7*86400000);
    const difficulty = data.tutor_due[0];
    let text, action, callback;
    if (exam) { text = 'Upcoming exam'; action = 'Open study plan'; callback = () => { page('calendar'); window.openExamPlan?.(exam); }; }
    else if (difficulty) { text = 'Tutor review'; action = 'Review with Cosmo'; callback = () => window.startTutor?.(difficulty.deck_id,difficulty.card_index); }
    else if (state.daily.due) { text = 'Cards due today'; action = 'Start review'; callback = review; }
    else { text = 'Explore your sources'; action = 'Open campus chat'; callback = () => page('chat'); }
    const info = el('div'); info.append(el('small','Cosmo recommends'),el('b',text));
    if (exam) info.append(rawEl('small',exam.title + ' · ' + exam.day));
    else if (difficulty) info.append(rawEl('small',difficulty.topic + ' · ' + difficulty.concept));
    const button = el('button',action,'primary'); button.onclick = callback; box.append(info,button);
  }
  function render(data) {
    recommendation(data);
    const mastered = data.topics.reduce((n,t) => n+t.mastered,0), total = data.topics.reduce((n,t) => n+t.total,0);
    $('#home-mastery').replaceChildren(document.createTextNode(mastered + ' / ' + total + ' · '),el('span','Mastered cards'));
    const mini = $('#home-weekly'); mini.replaceChildren(el('small','Last 7 days'),el('b',data.reviews + ' · ' + tr('Card reviews')),
      el('span',' · ' + percent(data.score) + ' · ' + tr('Duel accuracy')));
    const link = el('button','View weekly report','link'); link.onclick = () => { page('missions'); $('#weekly-report').scrollIntoView({block:'center'}); }; mini.append(link);
    const report = $('#weekly-report'); report.replaceChildren();
    const stats = el('div',undefined,'insight-stats');
    const change = data.change == null ? '—' : (data.change >= 0 ? '+' : '') + Math.round(data.change*100) + ' pp';
    for (const [label,value] of [['Card reviews',data.reviews],['Duel accuracy',percent(data.score)],['Change vs previous 7 days',change]]) {
      const card = el('div',undefined,'training-stat'); card.append(el('small',label),el('strong',value)); stats.append(card);
    }
    report.append(stats,el('small',data.start + ' – ' + data.end));
    report.append(el('h3','Topics to revisit'));
    if (!data.weak.length && !data.tutor_due.length) report.append(el('p','No weak topics recorded yet.','muted'));
    data.tutor_due.forEach(item => {
      const row = el('div',undefined,'item'); row.append(rawEl('b',item.topic),rawEl('small',item.concept));
      const b = el('button','Review with Cosmo','link'); b.onclick = () => window.startTutor?.(item.deck_id,item.card_index); row.append(b); report.append(row);
    });
    data.weak.forEach(item => report.append(rawEl('p',item.topic + ' · ' + percent(item.score),'item')));
    report.append(el('h3','Next week'),el('p',data.tutor_due.length || data.weak.length ? 'Revisit the topics above, then repeat due cards.' : 'Keep up short, regular reviews.','muted'));
  }
  async function load() {
    if (!state) return;
    const current = ++version;
    try { const data = await api('insights'); if (current === version) render(data); }
    catch (error) { notify(error.message); }
  }
  document.addEventListener('workspace-state',load);
  document.addEventListener('language-change',load);
  if (state) load();
})();
