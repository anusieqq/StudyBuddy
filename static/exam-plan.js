(() => {
  const dialog = $('#exam-plan-dialog'), form = $('#exam-plan-form'), view = $('#exam-plan-view'), message = $('#exam-plan-message');
  let event = null, plan = null, busy = false;
  const sourceChoice = $('#plan-source-choice'), noteList = $('#plan-note-list');
  let notesLoaded = false, notesLoading = false;
  let minutesEdited = false, recommendationBusy = false;

  async function updateSource() {
    const materials = form.elements.source.value === 'materials';
    $('#plan-ai-options').classList.toggle('hidden',materials);
    $('#plan-material-options').classList.toggle('hidden',!materials);
    if (!materials || notesLoaded || notesLoading) return;
    notesLoading = true; noteList.replaceChildren(el('p','Loading study notes...','muted'));
    try {
      const {notes} = await api('organizer');
      noteList.replaceChildren();
      if (!notes.length) noteList.append(el('p','No saved notes yet.','muted'));
      for (const note of notes) {
        const label = el('label',undefined,'check-label'), check = el('input');
        check.type = 'checkbox'; check.value = note.id; check.name = 'selected_note';
        label.append(check,rawEl('span',note.title + (note.subject ? ' · ' + note.subject : '')));
        noteList.append(label);
      }
      notesLoaded = true;
    } catch (error) {
      noteList.replaceChildren(el('p',error.message,'muted'));
      const retry = el('button','Retry','link'); retry.type = 'button'; retry.onclick = updateSource; noteList.append(retry);
    } finally { notesLoading = false; }
  }
  form.elements.topics.addEventListener('input',updateSource);
  form.addEventListener('change',e => { if (e.target.name === 'source') updateSource(); });
  form.elements.minutes.addEventListener('input',() => { minutesEdited = true; });

  function planFields() {
    const fields = new FormData(form);
    if (fields.get('source') === 'materials') {
      fields.set('note_ids',JSON.stringify(fields.getAll('selected_note')));
      fields.delete('selected_note'); fields.set('language',uiLanguage());
      return fields;
    }
    return {minutes:Number(fields.get('minutes')), topics:fields.get('topics'),
      difficulty:fields.get('difficulty'), scope:fields.get('scope'), source:'ai', language:uiLanguage()};
  }
  function showRecommendation(result) {
    $('#plan-recommendation').textContent = tr('Days until exam') + ': ' + result.days + ' · ' +
      tr('Suggested daily study') + ': ' + result.minutes + ' min · ' +
      tr(result.mode === 'ai' ? 'AI recommendation' : 'Estimated starting point');
    if (!minutesEdited) form.elements.minutes.value = result.minutes;
  }
  $('#ask-plan-cosmo').onclick = async () => {
    if (!event || recommendationBusy) return;
    const current = event.id, button = $('#ask-plan-cosmo');
    recommendationBusy = true; button.disabled = true;
    try {
      const result = await api('exam-plans/' + current + '/recommendation',planFields());
      if (event?.id === current) { showRecommendation(result); message.textContent = ''; }
    } catch (error) { message.textContent = error.message; }
    finally { recommendationBusy = false; button.disabled = false; }
  };

  function renderDailyExams() {
    const area = $('#daily-exam-tasks'); area.replaceChildren();
    const tasks = state?.daily?.exam_tasks || [];
    if (tasks.length) {
      const done = tasks.filter(t => t.done).length;
      area.append(el('h3','Exam preparation'),el('small',done + ' / ' + tasks.length + ' · Completed'));
      for (const task of tasks) {
        const label = el('label',undefined,'exam-task'), check = el('input');
        check.type = 'checkbox'; check.checked = !!task.done;
        check.onchange = async () => {
          check.disabled = true;
          try { await api('exam-tasks/' + task.id,{done:check.checked}); await refresh(); }
          catch (error) { check.checked = !check.checked; check.disabled = false; notify(error.message); }
        };
        const text = el('span');
        text.append(rawEl('b',task.topic + ' · ' + task.minutes + ' min'),rawEl('small',task.exam_title + ' · ' + task.activity));
        label.append(check,text); area.append(label);
      }
    }
    for (const missed of state?.daily?.missed_plans || []) {
      const button = el('button','Reschedule missed plan','link'); button.type = 'button';
      button.onclick = () => openPlan(missed);
      const row = el('div',undefined,'daily-task'); row.append(rawEl('span',missed.title),button); area.append(row);
    }
  }

  function dailyQuiz(day, content) {
    const box = el('details',undefined,'plan-quiz');
    const summary = el('summary','Daily quiz' + (content.score == null ? '' : ' · ' + Math.round(content.score * 100) + '%'));
    box.append(summary);
    const body = el('div',undefined,'stack'); box.append(body);
    const questions = content.questions || [], controls = [];
    for (const [index,q] of questions.entries()) {
      const field = el('fieldset',undefined,'plan-quiz-question');
      field.append(rawEl('legend',q.question));
      if (q.kind === 'choice') {
        const radios = [];
        for (const [i,option] of q.options.entries()) {
          const label = el('label',undefined,'check-label'), input = el('input');
          input.type = 'radio'; input.name = 'exam-quiz-' + day + '-' + index; input.value = i;
          label.append(input,rawEl('span',option)); field.append(label); radios.push(input);
        }
        controls.push(() => { const selected = radios.find(r => r.checked); return selected ? Number(selected.value) : null; });
      } else {
        const response = document.createElement('textarea'); response.rows = 2;
        response.placeholder = 'Write your answer from memory'; field.append(response);
        const reveal = el('button','Reveal reference','link'); reveal.type = 'button';
        const feedback = el('div',undefined,'muted');
        const rating = document.createElement('select'); rating.classList.add('hidden');
        for (const [value,text] of [['','Self-assess your answer'],['yes','I knew it'],['no','I need practice']]) {
          const option = el('option',text); option.value = value; rating.append(option);
        }
        reveal.onclick = async () => {
          if (!response.value.trim()) { response.focus(); return; }
          reveal.disabled = true;
          try {
            const result = await api('exam-plans/' + event.id + '/quiz',{day,action:'reveal'});
            const reference = result.questions[index].reference;
            feedback.textContent = reference || tr('Compare with your study material and assess your answer.');
            rating.classList.remove('hidden');
          } catch (error) { feedback.textContent = error.message; reveal.disabled = false; }
        };
        field.append(reveal,feedback,rating);
        controls.push(() => rating.value === 'yes' ? true : rating.value === 'no' ? false : null);
      }
      body.append(field);
    }
    const submit = el('button','Check quiz','secondary'); submit.type = 'button';
    const result = el('p',undefined,'muted'); result.setAttribute('role','status');
    submit.onclick = async () => {
      const answers = controls.map(read => read());
      if (answers.some(a => a === null)) { result.textContent = tr('Answer every question.'); return; }
      submit.disabled = true;
      try {
        const response = await api('exam-plans/' + event.id + '/quiz',{day,answers});
        content.score = response.score;
        summary.textContent = tr('Daily quiz') + ' · ' + Math.round(response.score * 100) + '%';
        result.replaceChildren(el('strong',Math.round(response.score * 100) + '%'));
        response.questions.forEach((q,i) => {
          if (q.kind === 'choice') result.append(rawEl('p',(response.correct[i] ? '✓ ' : '✗ ') + q.explanation));
        });
        refresh().catch(error => notify(error.message));
      } catch (error) { result.textContent = error.message; }
      finally { submit.disabled = false; }
    };
    body.append(submit,result); return box;
  }

  function showPlan() {
    form.classList.toggle('hidden',!!plan); view.classList.toggle('hidden',!plan); view.replaceChildren();
    if (!plan) return;
    view.append(el('p',plan.mode === 'materials' ? 'Based on your materials' : plan.mode === 'ai' ? 'Generated with AI' : 'Rule-based demo plan','muted'));
    if (plan.material_labels?.length) view.append(rawEl('p',plan.material_labels.join(' · '),'muted'));
    const done = plan.tasks.filter(t => t.done).length;
    view.append(el('p',done + ' / ' + plan.tasks.length + ' · ' + (window.tr?.('Completed') || 'Completed'),'muted'));
    const meter = el('div',undefined,'plan-meter'), fill = el('i');
    fill.style.width = (plan.tasks.length ? done/plan.tasks.length*100 : 0) + '%';
    meter.setAttribute('aria-hidden','true'); meter.append(fill); view.append(meter);
    const days = new Map();
    for (const task of plan.tasks) {
      if (!days.has(task.day)) days.set(task.day,[]);
      days.get(task.day).push(task);
    }
    for (const [day,tasks] of days) {
      const group = el('div',undefined,'exam-day');
      const heading = el('h3',undefined,'plan-day-heading');
      const date = new Date(day + 'T12:00:00');
      const stamp = el('span',String(date.getDate()),'plan-day-stamp');
      heading.append(stamp,rawEl('span',date.toLocaleDateString(uiLocale(),{month:'long',weekday:'long'}))); group.append(heading);
      const content = plan.daily_content?.[day];
      if (content) group.append(rawEl('p',content.focus,'plan-focus'));
      for (const task of tasks) {
        const label = el('label',undefined,'exam-task'), check = el('input');
        label.classList.toggle('task-complete',!!task.done);
        check.type = 'checkbox'; check.checked = !!task.done;
        check.onchange = async () => {
          check.disabled = true;
          try { await api('exam-tasks/' + task.id,{done:check.checked}); plan = (await api('exam-plans/' + event.id)).plan; showPlan(); await refresh(); }
          catch (error) { check.checked = !check.checked; check.disabled = false; message.textContent = error.message; }
        };
        label.append(check,rawEl('span',task.topic + ' · ' + task.minutes + ' min · ' + task.activity)); group.append(label);
      }
      if (content) group.append(dailyQuiz(day,content));
      view.append(group);
    }
    if (plan.needs_reschedule) view.append(el('p','Some study days were missed. Reschedule the remaining tasks.','muted'));
    const controls = el('div',undefined,'review-ratings');
    const label = el('label','Minutes available per day'), minutes = document.createElement('input');
    minutes.type = 'number'; minutes.min = '5'; minutes.max = '480'; minutes.value = plan.minutes; label.append(minutes);
    const reschedule = el('button','Reschedule remaining plan','duel-option'); reschedule.type = 'button';
    reschedule.onclick = async () => {
      if (!minutes.reportValidity()) return;
      reschedule.disabled = true;
      try {
        plan = (await api('exam-plans/' + event.id + '/reschedule',{minutes:Number(minutes.value)})).plan;
        message.textContent = 'Plan rescheduled.'; showPlan(); await refresh();
      } catch (error) { message.textContent = error.message; reschedule.disabled = false; }
    };
    controls.append(label,reschedule); view.append(controls);
  }

  async function openPlan(deadline) {
    if (busy) return;
    event = deadline; plan = null; message.textContent = ''; form.reset(); minutesEdited = false;
    notesLoaded = false; noteList.replaceChildren(); updateSource();
    $('#exam-plan-title').textContent = deadline.title;
    form.classList.add('hidden'); view.replaceChildren(); view.classList.remove('hidden');
    view.append(el('p','Loading study plan...','muted'));
    if (!dialog.open) dialog.showModal();
    busy = true;
    try {
      plan = (await api('exam-plans/' + deadline.id)).plan; showPlan();
      if (!plan) {
        try { const rec = await api('exam-plans/' + deadline.id + '/recommendation');
          if (event?.id === deadline.id) showRecommendation(rec);
        } catch (error) { message.textContent = error.message; }
      }
    }
    catch (error) { message.textContent = error.message; view.replaceChildren(); }
    finally { busy = false; }
  }
  window.openExamPlan = openPlan;
  $('#close-exam-plan').onclick = () => { if (!busy) dialog.close(); };
  dialog.addEventListener('cancel',e => { if (busy) e.preventDefault(); });
  form.addEventListener('submit',async e => {
    e.preventDefault(); if (busy || !event) return;
    busy = true; const button = form.querySelector('button[type="submit"]'); button.disabled = true;
    message.textContent = 'Generating study plan...';
    try {
      const files = Array.from(form.elements.material_pdf.files);
      if (files.length > 20 || files.some(file => file.size > 12*1024*1024)) throw new Error('Choose up to 20 files, each under 12 MB.');
      const data = planFields();
      plan = (await api('exam-plans/' + event.id,data)).plan;
      message.textContent = 'Study plan saved.'; showPlan(); await refresh();
    } catch (error) { message.textContent = error.message; }
    finally { busy = false; button.disabled = false; }
  });
  document.addEventListener('workspace-state',renderDailyExams);
  document.addEventListener('language-change',renderDailyExams);
  if (state) renderDailyExams();
})();
