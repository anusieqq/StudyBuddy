(() => {
  const list = $('#idea-list'), major = $('#major-ideas'), saved = $('#saved-ideas'), status = $('#ideas-status'), refreshButton = $('#refresh-ideas');
  if (!list) return;
  let busy = false, entryTimer = null;
  function useTopic(topic) {
    window.openStudySection?.('paths');
    const form = $('#course-form'); form.elements.topic.value = topic;
    $('#course-create').open = true; form.scrollIntoView({behavior:'smooth',block:'center'});
    form.elements.topic.focus({preventScroll:true});
  }
  function card(idea) {
    const item = el('article',undefined,'idea-card');
    item.append(localizedEl('small',idea.interest),localizedEl('h3',idea.topic),localizedEl('p',idea.description));
    item.append(el('small',idea.mode === 'ai' ? 'AI suggestion' : 'Offline suggestion','muted'));
    const actions = el('div',undefined,'course-actions'), study = el('button','Study this topic','primary');
    study.type = 'button'; study.onclick = () => useTopic(idea.topic);
    const pin = el('button',idea.saved ? 'Remove from saved' : 'Save for later','link'); pin.type = 'button';
    pin.onclick = async () => {
      pin.disabled = true;
      try { render(await api('study-ideas/' + idea.id,{saved:!idea.saved})); }
      catch (error) { notify(error.message); pin.disabled = false; }
    };
    actions.append(study,pin); item.append(actions); return item;
  }
  function render(data) {
    list.replaceChildren(...data.ideas.filter(i => i.category !== 'major').map(card));
    major.replaceChildren(...data.ideas.filter(i => i.category === 'major').map(card));
    if (!data.interests.length) list.append(el('p','Add interests to your student profile to get suggestions.','muted'));
    if (!data.major) major.append(el('p','Add a study programme to your profile.','muted'));
    saved.replaceChildren(...data.saved.map(card));
    if (!data.saved.length) saved.append(el('p','No saved topics yet.','muted'));
    status.textContent = '';
    refreshButton.disabled = !data.interests.length && !data.major;
  }
  async function load() {
    if (busy) return;
    busy = true; refreshButton.disabled = true;
    status.textContent = 'Generating suggestions...';
    try {
      const data = await api('study-ideas',{language:uiLanguage()});
      render(data);
    } catch (error) { status.textContent = error.message; }
    finally { busy = false; refreshButton.disabled = false; }
  }
  // Generate only on request, or when the first set has not been created yet.
  async function enter(fresh = false) {
    if (busy) return;
    try {
      const data = await api('study-ideas');
      render(data);
      if ((data.interests.length || data.major) && (fresh || !data.ideas.length || JSON.stringify(data.interests) !== JSON.stringify(data.batch_interests) || data.major !== data.batch_major || data.language !== uiLanguage())) await load();
    } catch (error) { status.textContent = error.message; }
  }
  function scheduleFresh() {
    clearTimeout(entryTimer);
    entryTimer = setTimeout(() => {
      if (currentPage === 'study' && !$('#study-pane-paths').hidden) enter(true);
    },250);
  }
  refreshButton.onclick = load;
  $('#ideas-profile').onclick = () => page('profile');
  document.addEventListener('study-section',e => { if (e.detail === 'paths' && currentPage === 'study') scheduleFresh(); });
  document.addEventListener('workspace-page',e => { if (e.detail === 'study' && !$('#study-pane-paths').hidden) scheduleFresh(); });
  document.addEventListener('workspace-state',() => {
    if (currentPage === 'study' && !$('#study-pane-paths').hidden) enter();
  });
  document.addEventListener('language-change',() => { if (currentPage === 'study') enter(); });
})();
