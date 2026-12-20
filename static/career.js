(() => {
  const profileForm = $('#career-profile'), entryForm = $('#career-entry-form');
  if (!profileForm || !entryForm) return;
  let library = [], kinds = {}, loaded = false, loading, editing = null, documentKind = 'cv', output = '';
  const drafts = {cv:{intro:'',ids:new Set()}, portfolio:{intro:'',ids:new Set()}};
  const profileKeys = ['name','headline','email','location'];
  const entryKeys = ['kind','title','organization','period','description','url'];

  function invalidate() {
    output = ''; $('#career-output').classList.add('hidden');
    $('#career-preview').removeAttribute('srcdoc');
  }
  async function load() {
    if (loaded) return;
    if (loading) return loading;
    loading = (async () => {
      const data = await api('career');
      library = data.entries; kinds = data.kinds;
      for (const key of profileKeys) profileForm.elements[key].value = data.profile[key] || '';
      for (const kind of ['cv','portfolio']) {
        const draft = data.drafts[kind];
        if (draft) { drafts[kind].intro = draft.intro; drafts[kind].ids = new Set(draft.entry_ids); }
      }
      loaded = true; renderLibrary(); renderBuilder();
    })();
    try { await loading; } finally { loading = null; }
  }
  function resetEntry() {
    editing = null; entryForm.reset();
    $('#career-entry-save').textContent = 'Add entry';
    $('#career-cancel').classList.add('hidden');
  }
  function editEntry(entry) {
    editing = entry.id;
    for (const key of entryKeys) entryForm.elements[key].value = entry[key] || '';
    $('#career-entry-save').textContent = 'Save changes';
    $('#career-cancel').classList.remove('hidden');
    entryForm.scrollIntoView({block:'center',behavior:'smooth'});
    entryForm.elements.title.focus({preventScroll:true});
  }
  function renderLibrary() {
    const list = $('#career-library'); list.replaceChildren();
    if (!library.length) { list.append(el('p','Your library is empty. Add your first entry above.','muted')); return; }
    for (const entry of library) {
      const card = el('article',undefined,'career-entry');
      card.append(el('small',kinds[entry.kind]),el('h3',entry.title));
      if (entry.organization || entry.period) card.append(el('p',[entry.organization,entry.period].filter(Boolean).join(' · '),'muted'));
      if (entry.description) card.append(el('p',entry.description,'career-description'));
      const actions = el('div',undefined,'career-actions');
      const edit = el('button','Edit','link'), remove = el('button','Delete','link');
      edit.onclick = () => editEntry(entry);
      remove.onclick = async () => {
        if (!window.confirm('Delete this library entry?')) return;
        try {
          const response = await fetch('/api/career/entries/' + entry.id,{method:'DELETE'});
          const result = await response.json();
          if (!response.ok) throw new Error(result.error || 'Could not delete entry.');
          library = library.filter(e => e.id !== entry.id);
          for (const draft of Object.values(drafts)) draft.ids.delete(entry.id);
          if (editing === entry.id) resetEntry();
          invalidate(); renderLibrary(); renderBuilder(); notify('Entry deleted.');
        } catch (err) { notify(err.message); }
      };
      actions.append(edit,remove); card.append(actions); list.append(card);
    }
  }
  function renderBuilder() {
    for (const kind of ['cv','portfolio']) $('#build-' + kind).setAttribute('aria-pressed',String(kind === documentKind));
    $('#career-intro').value = drafts[documentKind].intro;
    $('#career-generate').textContent = 'Generate ' + (documentKind === 'cv' ? 'CV' : 'portfolio');
    const area = $('#career-selection'); area.replaceChildren();
    if (!library.length) { area.append(el('p','Add entries to the library to include them here.','muted')); return; }
    const actions = el('div',undefined,'career-actions');
    const all = el('button','Select all','link'), none = el('button','Clear','link');
    all.onclick = () => { drafts[documentKind].ids = new Set(library.map(e => e.id)); invalidate(); renderBuilder(); };
    none.onclick = () => { drafts[documentKind].ids.clear(); invalidate(); renderBuilder(); };
    actions.append(all,none); area.append(actions);
    for (const [kind,label] of Object.entries(kinds)) {
      const entries = library.filter(e => e.kind === kind);
      if (!entries.length) continue;
      const group = el('fieldset',undefined,'career-choice-group');
      group.append(el('legend',label));
      for (const entry of entries) {
        const row = el('label',undefined,'career-choice'), check = el('input');
        check.type = 'checkbox'; check.checked = drafts[documentKind].ids.has(entry.id);
        check.onchange = () => {
          if (check.checked) drafts[documentKind].ids.add(entry.id); else drafts[documentKind].ids.delete(entry.id);
          invalidate();
        };
        row.append(check,el('span',entry.title)); group.append(row);
      }
      area.append(group);
    }
  }
  async function saveProfile() {
    await api('career/profile',formObject(profileForm));
  }
  profileForm.addEventListener('submit',async e => {
    e.preventDefault();
    try { await saveProfile(); invalidate(); notify('Career profile saved.'); }
    catch (err) { notify(err.message); }
  });
  entryForm.addEventListener('submit',async e => {
    e.preventDefault();
    const button = $('#career-entry-save'); button.disabled = true;
    try {
      const data = formObject(entryForm);
      const result = await api('career/entries' + (editing === null ? '' : '/' + editing),data);
      const entry = {...data,id:editing === null ? result.id : editing};
      library = [entry,...library.filter(item => item.id !== entry.id)];
      resetEntry(); invalidate(); renderLibrary(); renderBuilder(); notify('Entry saved.');
    } catch (err) { notify(err.message); }
    finally { button.disabled = false; }
  });
  $('#career-cancel').onclick = resetEntry;
  for (const kind of ['cv','portfolio']) $('#build-' + kind).onclick = () => {
    documentKind = kind; invalidate(); renderBuilder();
  };
  $('#career-intro').oninput = e => { drafts[documentKind].intro = e.target.value; invalidate(); };
  profileForm.addEventListener('input',invalidate);
  $('#career-generate').onclick = async () => {
    if (!profileForm.reportValidity()) { profileForm.scrollIntoView({block:'center'}); return; }
    const button = $('#career-generate'); button.disabled = true;
    const kind = documentKind;
    try {
      await saveProfile();
      const result = await api('career/render',{kind,intro:drafts[kind].intro,entry_ids:[...drafts[kind].ids]});
      if (kind !== documentKind) return;
      output = result.html;
      $('#career-preview').srcdoc = output;
      $('#career-output').classList.remove('hidden');
      $('#career-output').scrollIntoView({block:'start',behavior:'smooth'});
      notify('Document generated.');
    } catch (err) { notify(err.message); }
    finally { button.disabled = false; }
  };
  $('#career-download').onclick = () => {
    if (!output) return;
    const url = URL.createObjectURL(new Blob([output],{type:'text/html;charset=utf-8'}));
    const link = el('a'); link.href = url; link.download = documentKind + '.html';
    document.body.append(link); link.click(); link.remove(); setTimeout(() => URL.revokeObjectURL(url),1000);
  };
  $('#career-print').onclick = () => {
    if (!output) return;
    const frame = $('#career-preview'); frame.contentWindow.focus(); frame.contentWindow.print();
  };
  document.addEventListener('workspace-page',e => {
    if (e.detail === 'career') load().catch(err => notify(err.message));
  });
})();
