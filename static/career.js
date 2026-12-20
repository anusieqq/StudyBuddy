(() => {
  const profileForm = $('#career-profile'), entryForm = $('#career-entry-form');
  if (!profileForm || !entryForm) return;
  let library = [], kinds = {}, loaded = false, loading, editing = null, documentKind = 'cv', output = '', lastRequest, aiAvailable = false;
  let revision = 0, aiPending = false;
  let education = [], student = null;
  let tags = [], tagKind = 'language', editingTag = null;
  const dirtyProfileKeys = new Set();
  const drafts = {
    cv:{intro:'',ids:new Set(),education:new Set(),tags:new Set(),photo:false,autoIntro:true,style:'classic',language:uiLanguage()},
    portfolio:{intro:'',ids:new Set(),education:new Set(),tags:new Set(),photo:false,autoIntro:true,style:'classic',language:uiLanguage()}
  };
  const profileKeys = ['name','headline','email','location'];
  const entryKeys = ['kind','title','organization','period','description','url'];

  function invalidate() {
    revision++;
    output = ''; lastRequest = null; $('#career-output').classList.add('hidden');
    $('#career-preview').removeAttribute('srcdoc');
  }
  async function load() {
    if (loading) return loading;
    loading = (async () => {
      const data = await api('career');
      const initial = !loaded;
      student = data.student; education = student.education; tags = data.tags || [];
      for (const key of profileKeys) if (!dirtyProfileKeys.has(key)) profileForm.elements[key].value = data.profile[key] || '';
      const portrait = $('#career-student-photo');
      portrait.classList.toggle('hidden', !student.has_photo);
      if (student.has_photo) portrait.src = '/api/student/photo?v=' + student.photo_version;
      if (!initial) {
        const valid = new Set(education.map(s => s.id));
        const validTags = new Set(tags.map(t => t.id));
        for (const draft of Object.values(drafts)) {
          draft.education = new Set([...draft.education].filter(id => valid.has(id)));
          draft.tags = new Set([...draft.tags].filter(id => validTags.has(id)));
          if (draft.autoIntro) draft.intro = student.bio || '';
          if (!student.has_photo) draft.photo = false;
        }
        aiAvailable = data.ai_available;
        invalidate(); renderTags(); renderBuilder(); return;
      }
      library = data.entries; kinds = data.kinds; aiAvailable = data.ai_available;
      for (const kind of ['cv','portfolio']) {
        const draft = data.drafts[kind];
        if (draft) {
          drafts[kind].intro = draft.intro; drafts[kind].ids = new Set(draft.entry_ids);
          drafts[kind].education = new Set(draft.education_ids || []); drafts[kind].photo = draft.include_photo;
          drafts[kind].tags = new Set(draft.tag_ids || []);
          drafts[kind].autoIntro = false;
          drafts[kind].style = draft.style || 'classic'; drafts[kind].language = draft.language || 'en';
        } else {
          drafts[kind].intro = student.bio || '';
          drafts[kind].education = new Set(education.map(s => s.id));
        }
      }
      loaded = true; renderLibrary(); renderTags(); renderBuilder();
    })();
    try { await loading; } finally { loading = null; }
  }
  const tagForm = $('#career-tag-form');
  const tagLevels = {language:['A1','A2','B1','B2','C1','C2','Native'],skill:['','Beginner','Intermediate','Advanced'],interest:['']};
  const suggestions = {
    en:{language:['Polish','English','German','Spanish','French'],skill:['Python','JavaScript','Teamwork','Data analysis','Project management'],interest:['Photography','Reading','Robotics','Hiking','Design']},
    pl:{language:['Polski','Angielski','Niemiecki','Hiszpański','Francuski'],skill:['Python','JavaScript','Praca zespołowa','Analiza danych','Zarządzanie projektami'],interest:['Fotografia','Czytanie','Robotyka','Wędrówki','Projektowanie']}
  };
  function renderTagForm() {
    document.querySelectorAll('#career-tag-tabs button').forEach(b => b.setAttribute('aria-pressed',String(b.dataset.kind === tagKind)));
    const level = tagForm.elements.level;
    level.replaceChildren();
    for (const value of tagLevels[tagKind]) {
      const option = el('option',value || 'No level'); option.value = value; level.append(option);
    }
    $('#career-tag-level').classList.toggle('hidden',tagKind === 'interest');
    $('#language-level-help').classList.toggle('hidden',tagKind !== 'language');
    $('#career-tag-cancel').classList.toggle('hidden',editingTag === null);
    const area = $('#career-tag-suggestions'); area.replaceChildren(el('small','Suggestions'));
    for (const suggestion of suggestions[uiLanguage()][tagKind]) {
      const button = rawEl('button',suggestion,'link'); button.type = 'button';
      button.onclick = () => { tagForm.elements.label.value = suggestion; tagForm.elements.label.focus(); };
      area.append(button);
    }
  }
  function resetTagForm() { editingTag = null; tagForm.reset(); renderTagForm(); }
  function renderTags() {
    const area = $('#career-tag-list'); area.replaceChildren();
    const items = tags.filter(t => t.kind === tagKind);
    if (!items.length) { area.append(el('p','No items yet.','muted')); return; }
    for (const tag of items) {
      const row = el('div',undefined,'career-entry');
      row.append(rawEl('span',tag.label + (tag.level ? ' · ' + tag.level : '')));
      const actions = el('div',undefined,'career-actions');
      const edit = el('button','Edit','link'), remove = el('button','Delete','link');
      edit.type = remove.type = 'button';
      edit.onclick = () => { editingTag = tag.id; renderTagForm(); tagForm.elements.label.value = tag.label; tagForm.elements.level.value = tag.level; };
      remove.onclick = async () => {
        if (!confirm(tr('Delete this item?'))) return;
        try {
          await removeResource('career/tags/' + tag.id); tags = tags.filter(t => t.id !== tag.id);
          for (const draft of Object.values(drafts)) draft.tags.delete(tag.id);
          if (editingTag === tag.id) resetTagForm();
          invalidate(); renderTags(); renderBuilder();
        } catch (error) { notify(error.message); }
      };
      actions.append(edit,remove); row.append(actions); area.append(row);
    }
  }
  document.querySelectorAll('#career-tag-tabs button').forEach(button => button.onclick = () => {
    tagKind = button.dataset.kind; resetTagForm(); renderTags();
  });
  $('#career-tag-cancel').onclick = resetTagForm;
  tagForm.addEventListener('submit',async event => {
    event.preventDefault();
    const data = {kind:tagKind,label:tagForm.elements.label.value.trim(),level:tagForm.elements.level.value};
    try {
      const result = await api('career/tags' + (editingTag === null ? '' : '/' + editingTag),data);
      const isNew = editingTag === null;
      tags = [...tags.filter(t => t.id !== result.id),result];
      if (isNew) drafts[documentKind].tags.add(result.id);
      resetTagForm(); invalidate(); renderTags(); renderBuilder(); notify('Item saved.','success');
    } catch (error) { notify(error.message); }
  });
  document.addEventListener('language-change',() => {
    const level = tagForm.elements.level.value; renderTagForm(); tagForm.elements.level.value = level;
  });
  renderTagForm();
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
      card.append(el('small',kinds[entry.kind]),rawEl('h3',entry.title));
      if (entry.organization || entry.period) card.append(rawEl('p',[entry.organization,entry.period].filter(Boolean).join(' · '),'muted'));
      if (entry.description) card.append(rawEl('p',entry.description,'career-description'));
      if (entry.has_image) {
        const image = el('img'); image.src = '/api/career/entries/' + entry.id + '/image';
        image.alt = entry.title; image.className = 'career-entry-image'; card.append(image);
      }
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
      actions.append(edit,remove);
      if (entry.has_image) window.mountMediaGallery(card,'career',entry.id);
      card.append(actions); list.append(card);
    }
  }
  function renderBuilder() {
    for (const kind of ['cv','portfolio']) $('#build-' + kind).setAttribute('aria-pressed',String(kind === documentKind));
    $('#career-intro').value = drafts[documentKind].intro;
    $('#document-style').value = drafts[documentKind].style;
    $('#document-language').value = drafts[documentKind].language;
    $('#career-ai').disabled = aiPending || !aiAvailable || !drafts[documentKind].ids.size;
    $('#career-ai-note').textContent = aiAvailable ? 'AI sends selected entry descriptions to your configured model. Review the draft before using it.' : 'Configure an API key to use AI writing.';
    $('#career-generate').textContent = 'Generate ' + (documentKind === 'cv' ? 'CV' : 'portfolio');
    $('#career-photo-choice').classList.toggle('hidden', !student?.has_photo);
    $('#career-include-photo').checked = drafts[documentKind].photo && !!student?.has_photo;
    const educationArea = $('#career-education'); educationArea.replaceChildren();
    if (!education.length) educationArea.append(el('p','Add education in your student profile.','muted'));
    for (const study of education) {
      const row = el('label',undefined,'career-choice'), check = el('input');
      check.type = 'checkbox'; check.checked = drafts[documentKind].education.has(study.id);
      check.onchange = () => {
        if (check.checked) drafts[documentKind].education.add(study.id); else drafts[documentKind].education.delete(study.id);
        invalidate();
      };
      row.append(check,rawEl('span',study.major + ' · ' + study.university)); educationArea.append(row);
    }
    const tagArea = $('#career-tag-selection'); tagArea.replaceChildren();
    if (!tags.length) tagArea.append(el('p','Add languages, skills or interests above.','muted'));
    for (const [kind,label] of [['language','Languages'],['skill','Skills'],['interest','Interests']]) {
      const items = tags.filter(t => t.kind === kind);
      if (!items.length) continue;
      tagArea.append(el('h4',label));
      for (const tag of items) {
        const row = el('label',undefined,'career-choice'), check = el('input');
        check.type = 'checkbox'; check.checked = drafts[documentKind].tags.has(tag.id);
        check.onchange = () => { if (check.checked) drafts[documentKind].tags.add(tag.id); else drafts[documentKind].tags.delete(tag.id); invalidate(); };
        row.append(check,rawEl('span',tag.label + (tag.level ? ' · ' + tag.level : ''))); tagArea.append(row);
      }
    }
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
          invalidate(); $('#career-ai').disabled = aiPending || !aiAvailable || !drafts[documentKind].ids.size;
        };
        row.append(check,rawEl('span',entry.title)); group.append(row);
      }
      area.append(group);
    }
  }
  document.addEventListener('media-changed',e => {
    if (e.detail.kind === 'career') load().catch(error => notify(error.message));
  });
  async function saveProfile() {
    await api('career/profile',formObject(profileForm));
    dirtyProfileKeys.clear();
  }
  profileForm.addEventListener('submit',async e => {
    e.preventDefault();
    try { await saveProfile(); invalidate(); notify('Career profile saved.'); }
    catch (err) { notify(err.message); }
  });
  $('#career-use-student').onclick = () => {
    if (!student) return;
    for (const key of ['name','headline','email']) {
      profileForm.elements[key].value = student[key] || '';
      dirtyProfileKeys.add(key);
    }
    invalidate(); notify('Student details copied. Save profile to apply.');
  };
  entryForm.addEventListener('submit',async e => {
    e.preventDefault();
    const button = $('#career-entry-save'); button.disabled = true;
    try {
      const data = formObject(entryForm), images = Array.from(entryForm.elements.image.files);
      if (images.length > 20 || images.some(image => image.size > 12*1024*1024)) throw new Error('Choose up to 20 files, each under 12 MB.');
      delete data.image;
      const result = await api('career/entries' + (editing === null ? '' : '/' + editing),data);
      const id = editing === null ? result.id : editing;
      const entry = {...library.find(e => e.id === id),...data,id};
      let imageError = '';
      if (images.length) {
        try { await uploadMedia('career',id,images); entry.has_image = true; }
        catch (err) { imageError = err.message; }
      }
      library = [entry,...library.filter(item => item.id !== entry.id)];
      resetEntry(); invalidate(); renderLibrary(); renderBuilder(); notify(imageError || 'Entry saved.');
    } catch (err) { notify(err.message); }
    finally { button.disabled = false; }
  });
  $('#career-cancel').onclick = resetEntry;
  for (const kind of ['cv','portfolio']) $('#build-' + kind).onclick = () => {
    documentKind = kind; invalidate(); renderBuilder();
  };
  $('#career-intro').oninput = e => { drafts[documentKind].intro = e.target.value; drafts[documentKind].autoIntro = false; invalidate(); };
  $('#career-include-photo').onchange = e => { drafts[documentKind].photo = e.target.checked; invalidate(); };
  $('#document-style').onchange = e => { drafts[documentKind].style = e.target.value; invalidate(); };
  $('#document-language').onchange = e => { drafts[documentKind].language = e.target.value; invalidate(); };
  $('#career-ai').onclick = async () => {
    const button = $('#career-ai'), kind = documentKind, previous = drafts[kind].intro;
    aiPending = true; button.disabled = true;
    try {
      const result = await api('career/intro',{kind,entry_ids:[...drafts[kind].ids],language:drafts[kind].language});
      if (drafts[kind].intro !== previous) { notify('Your introduction changed. AI draft was not applied.'); return; }
      drafts[kind].intro = result.intro;
      drafts[kind].autoIntro = false;
      if (kind === documentKind) { $('#career-intro').value = result.intro; invalidate(); }
      notify('AI draft ready. Review it before generating.');
    } catch (err) { notify(err.message); }
    finally { aiPending = false; button.disabled = !aiAvailable || !drafts[documentKind].ids.size; }
  };
  profileForm.addEventListener('input',event => { if (event.target.name) dirtyProfileKeys.add(event.target.name); invalidate(); });
  $('#career-generate').onclick = async () => {
    if (!profileForm.reportValidity()) { profileForm.scrollIntoView({block:'center'}); return; }
    const button = $('#career-generate'); button.disabled = true;
    const kind = documentKind, startedAt = revision;
    try {
      await saveProfile();
      const payload = {kind,intro:drafts[kind].intro,entry_ids:[...drafts[kind].ids],education_ids:[...drafts[kind].education],tag_ids:[...drafts[kind].tags],include_photo:drafts[kind].photo,style:drafts[kind].style,language:drafts[kind].language};
      const result = await api('career/render',payload);
      if (kind !== documentKind || revision !== startedAt) { notify('Your document changed. Generate it again to preview.'); return; }
      output = result.html; lastRequest = payload;
      $('#career-preview').srcdoc = output;
      $('#career-output').classList.remove('hidden');
      $('#career-output').scrollIntoView({block:'start',behavior:'smooth'});
      notify('Document generated.','success');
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
  $('#career-pdf').onclick = async () => {
    if (!lastRequest) return;
    const button = $('#career-pdf'); button.disabled = true;
    try {
      const response = await fetch('/api/career/pdf',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(lastRequest)});
      if (!response.ok) { const result = await response.json(); throw new Error(result.error || 'Could not create PDF.'); }
      const url = URL.createObjectURL(await response.blob()), link = el('a');
      link.href = url; link.download = documentKind + '.pdf'; document.body.append(link); link.click(); link.remove();
      setTimeout(() => URL.revokeObjectURL(url),1000);
    } catch (err) { notify(err.message); }
    finally { button.disabled = false; }
  };
  document.addEventListener('workspace-page',e => {
    if (e.detail === 'career') load().catch(err => notify(err.message));
  });
})();
