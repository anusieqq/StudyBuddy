(() => {
  const dailyPanel = $('#daily-panel');
  if (dailyPanel) {
    try { dailyPanel.open = localStorage.getItem('studybuddy-daily-open') === 'yes'; } catch (_) {}
    dailyPanel.addEventListener('toggle',() => {
      try { localStorage.setItem('studybuddy-daily-open',dailyPanel.open ? 'yes' : 'no'); } catch (_) {}
    });
  }
  let session = null;
  const taskLabels = {
    review:'Review flashcards', create:'Create a flashcard deck',
    duel:'Play a buddy duel', calendar:'Check your calendar'
  };
  const ratings = [['again','I did not know it'],['good','I knew it']];

  function renderPlan() {
    if (!state?.daily) return;
    const plan = state.daily, area = $('#daily-tasks');
    const done = plan.tasks.filter(t => t.progress >= t.goal).length;
    $('#daily-progress').textContent = done + ' / ' + plan.tasks.length + ' · ' + (window.tr?.('Completed') || 'Completed');
    area.replaceChildren();
    for (const task of plan.tasks) {
      const row = el('div',undefined,'daily-task');
      row.dataset.task = task.id;
      row.classList.toggle('task-complete',task.progress >= task.goal);
      const info = el('div');
      info.append(el('b',taskLabels[task.id]),el('small',task.progress + ' / ' + task.goal));
      const meter = el('span',undefined,'task-meter'), fill = el('i');
      fill.style.width = Math.min(100,task.goal ? task.progress/task.goal*100 : 0) + '%';
      meter.setAttribute('aria-hidden','true'); meter.append(fill); info.append(meter);
      if (task.id === 'calendar') {
        const next = state.events.find(event => event.day >= plan.day);
        if (next) info.append(rawEl('small',next.title + ' · ' + next.day));
      }
      if (task.id === 'duel' && state.weak[0]) info.append(rawEl('small',state.weak[0].topic));
      const action = el('button',task.progress >= task.goal ? 'Done' : 'Open','duel-option');
      action.type = 'button'; action.disabled = task.progress >= task.goal;
      action.onclick = () => {
        if (task.id === 'review') { page('study'); startReview(5); }
        else if (task.id === 'create') { window.openStudySection?.('generate'); $('#deck-form').scrollIntoView({block:'start',behavior:'smooth'}); }
        else page(task.id === 'duel' ? 'duel' : 'calendar');
      };
      row.append(info,action); area.append(row);
    }
    $('#review-due-count').textContent = plan.due + ' · ' + (window.tr?.('Due') || 'Due');
    $('#start-review').disabled = (!plan.due && !$('#review-topic').value) || !!session;
    $('#review-topic').disabled = !!session;
    const checked = plan.tasks.some(t => t.id === 'calendar' && t.progress >= t.goal);
    $('#calendar-quest-check').disabled = checked;
    $('#calendar-quest-check').textContent = checked ? 'Calendar checked' : 'Mark calendar checked';
  }

  function showCard() {
    const area = $('#review-session'); area.replaceChildren();
    if (!session) return;
    if (session.index >= session.cards.length) {
      area.append(el('p','Review session complete.','muted'));
      session = null; renderPlan(); return;
    }
    const card = session.cards[session.index];
    const panel = el('div',undefined,'review-card visual-review');
    const face = el('div',undefined,'flashcard-face');
    face.append(window.gameWorldForTopic(card.topic,'flashcard-landscape'));
    face.append(el('small',tr('Material source') + ' · ' + window.materialLabel(card),'material-source'));
    face.append(localizedEl('small',card.topic),el('p',(session.index + 1) + ' / ' + session.cards.length,'muted'),localizedEl('h3',card.question));
    panel.append(face);
    const reveal = el('button','Reveal answer','primary'); reveal.type = 'button';
    reveal.onclick = () => {
      reveal.remove(); face.classList.add('is-revealed'); face.append(localizedEl('p',card.answer,'flashcard-answer'));
      const choices = el('div',undefined,'review-ratings');
      for (const [rating,label] of ratings) {
        const button = el('button',label,'duel-option'); button.type = 'button';
        button.onclick = async () => {
          choices.querySelectorAll('button').forEach(b => b.disabled = true);
          stop.disabled = true;
          try {
            const result = await api('reviews/' + card.deck_id + '/' + card.index,{rating,practice:!!session.topic,review_session:session.id});
            window.CosmoAudio?.play(rating === 'again' ? 'wrong' : 'correct');
            session.index++;
            panel.replaceChildren(el('p','Next review: ' + result.due,'muted'));
            const next = el('button','Continue','primary'); next.type = 'button';
            next.onclick = showCard; panel.append(next);
            try { await refresh(); } catch (error) { notify(error.message); }
          } catch (error) { notify(error.message); choices.querySelectorAll('button').forEach(b => b.disabled = false); }
          finally { stop.disabled = false; }
        };
        choices.append(button);
      }
      panel.append(choices);
    };
    panel.append(reveal); area.append(panel);
    const stop = el('button','End review','link'); stop.type = 'button';
    stop.onclick = () => { session = null; area.replaceChildren(); renderPlan(); };
    area.append(stop);
  }

  function reviewTopics() {
    const select = $('#review-topic'), chosen = select.value;
    select.replaceChildren();
    const all = el('option','All due topics'); all.value = ''; select.append(all);
    for (const topic of [...new Set((state?.decks || []).map(d => d.topic))].sort()) {
      const option = localizedEl('option',topic); option.value = topic; select.append(option);
    }
    if ([...select.options].some(o => o.value === chosen)) select.value = chosen;
  }
  async function startReview(limit = 10, topic = '') {
    window.openStudySection?.('reviews');
    if (session) { $('#review-session').scrollIntoView({block:'center'}); return; }
    try {
      const result = await api(topic ? 'reviews/topic?topic=' + encodeURIComponent(topic) : 'reviews/due');
      if (!result.cards.length) { notify('No cards due today.'); await refresh(); return; }
      session = {cards:result.cards.slice(0,limit),index:0,topic,
        id:globalThis.crypto?.randomUUID?.() || Date.now() + '-' + Math.random().toString(36).slice(2)};
      showCard(); renderPlan(); $('#review-session').scrollIntoView({block:'nearest'});
    } catch (error) { notify(error.message); }
  }
  $('#start-review').onclick = () => startReview(10,$('#review-topic').value);
  $('#review-topic').onchange = renderPlan;
  document.addEventListener('workspace-state',reviewTopics);
  reviewTopics();
  window.startReview = startReview;
  $('#calendar-quest-check').onclick = async () => {
    try { await api('quests/calendar',{}); await refresh(); notify('Calendar checked.','success'); }
    catch (error) { notify(error.message); }
  };
  document.addEventListener('workspace-state',renderPlan);
  document.addEventListener('language-change',renderPlan);
  if (state) renderPlan();
})();
