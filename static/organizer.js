(() => {
  const todoForm = $('#todo-form'), noteForm = $('#note-form');
  let items = [], notes = [], editingTodo = null, editingNote = null, loading = null;
  let todoDirty = false, noteDirty = false;
  let notesActive = false;

  async function load() {
    if (loading) return loading;
    loading = (async () => {
      const data = await api('organizer'); items = data.todos; notes = data.notes; render();
    })();
    try { await loading; } finally { loading = null; }
  }
  function setTab(notesTab) {
    notesActive = notesTab;
    $('#organizer-tasks').classList.toggle('hidden',notesTab);
    $('#organizer-notes').classList.toggle('hidden',!notesTab);
    for (const [id,selected] of [['organizer-tasks-tab',!notesTab],['organizer-notes-tab',notesTab]]) {
      const tab = $('#' + id);
      tab.setAttribute('aria-pressed',String(selected));
      tab.setAttribute('aria-selected',String(selected));
      tab.tabIndex = selected ? 0 : -1;
    }
    document.dispatchEvent(new CustomEvent('organizer-section',{detail:notesTab ? 'notes' : 'tasks'}));
  }
  function resetTodo() {
    editingTodo = null; todoDirty = false; todoForm.reset();
    $('#todo-form-title').textContent = 'Add task'; $('#todo-cancel').classList.add('hidden');
  }
  function resetNote() {
    editingNote = null; noteDirty = false; noteForm.reset();
    $('#note-form-title').textContent = 'Add note'; $('#note-cancel').classList.add('hidden');
  }
  function renderDaily() {
    const area = $('#daily-todos'); area.replaceChildren();
    const todos = state?.daily?.todos || [];
    if (!todos.length) return;
    area.append(el('h3','Your tasks'));
    for (const task of todos) area.append(todoRow(task,true));
  }
  function todoRow(task, daily = false) {
    const row = el('article',undefined,'organizer-card');
    row.dataset.priority = ['high','normal','low'].includes(task.priority) ? task.priority : 'normal';
    const label = el('label',undefined,'check-label'), check = el('input');
    check.type = 'checkbox'; check.checked = !!task.done;
    label.append(check,localizedEl('b',task.title)); row.append(label);
    if (task.detail && !daily) row.append(localizedEl('p',task.detail,'muted'));
    const meta = el('small',undefined,'muted');
    meta.append(el('span',task.priority === 'high' ? 'High' : task.priority === 'low' ? 'Low' : 'Normal'));
    if (task.due) meta.append(document.createTextNode(' · ' + task.due));
    row.append(meta);
    check.onchange = async () => {
      check.disabled = true;
      try {
        await api('organizer/todos/' + task.id,{title:task.title,detail:task.detail,due:task.due,priority:task.priority,done:check.checked});
        await Promise.all([load(),refresh()]);
      } catch (error) { check.checked = !check.checked; check.disabled = false; notify(error.message); }
    };
    if (!daily) {
      const actions = el('div',undefined,'career-actions');
      const edit = el('button','Edit','link'), remove = el('button','Delete','link');
      edit.type = remove.type = 'button';
      edit.onclick = () => {
        if (todoDirty && !confirm(tr('Discard unsaved changes?'))) return;
        editingTodo = task.id; todoDirty = false;
        for (const key of ['title','detail','due','priority']) todoForm.elements[key].value = task[key] || '';
        $('#todo-form-title').textContent = 'Edit task'; $('#todo-cancel').classList.remove('hidden');
        todoForm.scrollIntoView({block:'center',behavior:'smooth'}); todoForm.elements.title.focus({preventScroll:true});
      };
      remove.onclick = async () => {
        if (!confirm(tr('Delete this task?'))) return;
        try { await removeResource('organizer/todos/' + task.id); if (editingTodo === task.id) resetTodo(); await Promise.all([load(),refresh()]); }
        catch (error) { notify(error.message); }
      };
      actions.append(edit,remove); row.append(actions);
    }
    return row;
  }
  function noteRow(note) {
    const row = el('article',undefined,'organizer-card note-visual');
    if (note.pinned) row.classList.add('note-pinned');
    row.append(rawEl('h3',note.title));
    if (note.subject) row.append(rawEl('small',note.subject));
    if (note.body) row.append(rawEl('p',note.body,'note-body'));
    const actions = el('div',undefined,'career-actions');
    const edit = el('button','Edit','link'), remove = el('button','Delete','link'), cards = el('button','Make flashcards','link');
    edit.type = remove.type = cards.type = 'button'; cards.disabled = !note.body.trim();
    edit.onclick = () => {
      if (noteDirty && !confirm(tr('Discard unsaved changes?'))) return;
      editingNote = note.id; noteDirty = false;
      for (const key of ['title','subject','body']) noteForm.elements[key].value = note[key] || '';
      noteForm.elements.pinned.checked = !!note.pinned;
      $('#note-form-title').textContent = 'Edit note'; $('#note-cancel').classList.remove('hidden');
      noteForm.scrollIntoView({block:'center',behavior:'smooth'}); noteForm.elements.title.focus({preventScroll:true});
    };
    remove.onclick = async () => {
      if (!confirm(tr('Delete this note?'))) return;
      try { await removeResource('organizer/notes/' + note.id); if (editingNote === note.id) resetNote(); await load(); }
      catch (error) { notify(error.message); }
    };
    cards.onclick = () => {
      const form = $('#deck-form');
      if ((form.elements.text.value || form.elements.topic.value || form.elements.file.files.length || form.elements.photo.files.length) && !confirm(tr('Replace current flashcard inputs?'))) return;
      form.reset(); form.elements.text.value = note.body; form.elements.topic.value = note.subject || note.title;
      window.openStudySection?.('generate'); form.scrollIntoView({block:'start',behavior:'smooth'});
    };
    actions.append(edit,remove,cards); row.append(actions); return row;
  }
  function render() {
    const query = $('#organizer-search').value.trim().toLocaleLowerCase();
    const matches = values => values.join(' ').toLocaleLowerCase().includes(query);
    const filter = $('#todo-filter').value;
    const tasks = items.filter(t => (filter === 'all' || (filter === 'done') === !!t.done) && matches([t.title,t.detail]));
    const filteredNotes = notes.filter(n => matches([n.title,n.subject,n.body]));
    $('#todo-list').replaceChildren(...tasks.map(t => todoRow(t)));
    $('#note-list').replaceChildren(...filteredNotes.map(noteRow));
    if (!tasks.length) $('#todo-list').append(el('p','No matching tasks.','muted'));
    if (!filteredNotes.length) $('#note-list').append(el('p','No matching notes.','muted'));
    renderDaily();
  }
  $('#organizer-tasks-tab').onclick = () => setTab(false);
  $('#organizer-notes-tab').onclick = () => setTab(true);
  for (const id of ['organizer-tasks-tab','organizer-notes-tab']) {
    $('#' + id).addEventListener('keydown',e => {
      if (!['ArrowLeft','ArrowRight','Home','End'].includes(e.key)) return;
      e.preventDefault();
      const next = e.key === 'Home' ? false : e.key === 'End' ? true : !notesActive;
      setTab(next); $('#' + (next ? 'organizer-notes-tab' : 'organizer-tasks-tab')).focus();
    });
  }
  $('#organizer-search').oninput = render; $('#todo-filter').onchange = render;
  todoForm.addEventListener('input',() => todoDirty = true);
  noteForm.addEventListener('input',() => noteDirty = true);
  $('#todo-cancel').onclick = () => { if (!todoDirty || confirm(tr('Discard unsaved changes?'))) resetTodo(); };
  $('#note-cancel').onclick = () => { if (!noteDirty || confirm(tr('Discard unsaved changes?'))) resetNote(); };
  todoForm.addEventListener('submit',async e => {
    e.preventDefault(); const submit = todoForm.querySelector('[type=submit]'); if (submit.disabled) return;
    submit.disabled = true; const data = formObject(todoForm);
    data.done = !!items.find(t => t.id === editingTodo)?.done;
    try { await api('organizer/todos' + (editingTodo === null ? '' : '/' + editingTodo),data); resetTodo(); await Promise.all([load(),refresh()]); notify('Task saved.','success'); }
    catch (error) { notify(error.message); } finally { submit.disabled = false; }
  });
  noteForm.addEventListener('submit',async e => {
    e.preventDefault(); const submit = noteForm.querySelector('[type=submit]'); if (submit.disabled) return;
    submit.disabled = true; const data = formObject(noteForm); data.pinned = noteForm.elements.pinned.checked;
    try { await api('organizer/notes' + (editingNote === null ? '' : '/' + editingNote),data); resetNote(); await load(); notify('Note saved.','success'); }
    catch (error) { notify(error.message); } finally { submit.disabled = false; }
  });
  document.addEventListener('workspace-page',e => { if (e.detail === 'organizer') load().catch(error => notify(error.message)); });
  document.addEventListener('workspace-state',renderDaily);
  window.addEventListener('beforeunload',e => { if (todoDirty || noteDirty) { e.preventDefault(); e.returnValue = ''; } });
  if (state) renderDaily();
})();
