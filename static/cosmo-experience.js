// The home experience uses recorded study activity for recommendations and rewards.
(() => {
  let latest = null, worlds = [], missionAction = () => page('missions');
  const dialog = $('#share-dialog'), welcome = $('#welcome-dialog');
  const saved = key => { try { return localStorage.getItem(key); } catch (_) { return null; } };
  const save = (key,value) => { try { localStorage.setItem(key,value); } catch (_) {} };

  function renderMap(data) {
    const map = $('#knowledge-map'); map.replaceChildren();
    if (!worlds.length) {
      const empty = el('button','Make your first flashcards','primary');
      empty.onclick = () => window.openStudySection?.('generate'); map.append(empty); return;
    }
    function appendTopic(world) {
      const percent = world.total ? Math.round(world.practiced/world.total*100) : 0;
      const card = el('article',undefined,'knowledge-world');
      card.classList.toggle('is-unexplored',!world.practiced);
      card.append(window.worldIsland(world.topic,'world-map-art'));
      const body = el('div',undefined,'knowledge-world-body');
      body.append(rawEl('strong',world.topic),el('small',tr(world.practiced ? 'World explored' : 'Unexplored world')),
        el('small',world.practiced + ' / ' + world.total + ' · ' + tr('Cards practiced')));
      const meter = el('progress'); meter.max = 100; meter.value = percent;
      meter.setAttribute('aria-label',tr('World progress')); body.append(meter);
      const rewards = el('div',undefined,'world-rewards');
      world.rewards.forEach(reward => {
        const label = reward.claimed ? 'Claimed' : reward.available ? 'Claim chest' : 'Locked';
        const b = el('button',tr(label) + ' · ' + reward.threshold,'world-chest');
        b.type = 'button'; b.disabled = !reward.available || reward.claimed;
        if (reward.available && !reward.claimed) b.onclick = async () => {
          b.disabled = true;
          try {
            const result = await api('learning-worlds/claim',{topic:world.topic,threshold:reward.threshold});
            notify(tr('Chest claimed') + ' · +' + result.earned + ' SP','success');
            await refresh();
          } catch (e) { b.disabled = false; notify(e.message); }
        };
        rewards.append(b);
      });
      const practice = el('button','Explore world','link'); practice.type = 'button';
      practice.onclick = () => window.startFocusSession?.(world.topic);
      body.append(rewards,practice); card.append(body); map.append(card);
    }
    worlds.slice(0,4).forEach(appendTopic);
    if (worlds.length > 4) {
      const more = el('button','Show all topics','link map-more');
      more.onclick = () => { more.remove(); worlds.slice(4).forEach(appendTopic); };
      map.append(more);
    }
  }
  function renderMission(data) {
    const due = data.tutor_due[0], topic = [...data.topics].sort((a,b) => b.due-a.due)[0];
    if (due) {
      $('#mission-title').textContent = tr('Explain a tricky concept');
      $('#mission-reason').textContent = due.topic + ' · ' + due.concept;
      missionAction = () => window.startTutor?.(due.deck_id,due.card_index);
    } else if (topic?.due) {
      $('#mission-title').textContent = tr('Review a topic');
      $('#mission-reason').textContent = topic.topic + ' · ' + topic.due + ' · ' + tr('Due');
      missionAction = () => window.startReview?.(5,topic.topic);
    } else {
      $('#mission-title').textContent = tr('Explore a learning path');
      $('#mission-reason').textContent = tr('Choose a topic and start a short lesson.');
      missionAction = () => { page('study'); window.openStudySection?.('paths'); };
    }
  }
  async function load() {
    if (!state) return;
    try {
      const [insights, map] = await Promise.all([api('insights'),api('learning-worlds')]);
      latest = insights; worlds = map.worlds; renderMap(latest); renderMission(latest);
    }
    catch (error) { notify(error.message); }
  }
  $('#daily-mission-start').onclick = () => missionAction();
  document.addEventListener('workspace-state',() => {
    load();
    if (!saved('studybuddy-welcome-seen') && ['', '#home'].includes(location.hash)) {
      save('studybuddy-welcome-seen','yes'); welcome.showModal();
    }
    const level = state?.pet?.level;
    if (level != null) {
      const previous = Number(saved('studybuddy-celebrated-level') || level);
      save('studybuddy-celebrated-level',String(level));
      const crossed = [5,10,20].filter(n => previous < n && level >= n);
      if (crossed.length) {
        const celebration = $('#evolution-dialog');
        $('#evolution-level').textContent = tr('New Cosmo form') + ' · ' + level;
        loadCharacter().then(image => {
          if (image) { image.className = 'evolution-flash'; $('.evolution-art').replaceChildren(image); }
        });
        if (!celebration.open) celebration.showModal();
      }
    }
  });
  document.addEventListener('language-change',() => { if (latest) { renderMap(latest); renderMission(latest); } });
  const closeWelcome = () => welcome.close();
  $('#welcome-skip').onclick = closeWelcome;
  document.querySelectorAll('[data-welcome]').forEach(button => button.onclick = () => {
    closeWelcome();
    const action = button.dataset.welcome;
    if (action === 'focus') window.startFocusSession?.();
    if (action === 'exam') $('#start-exam').click();
    if (action === 'cards') window.openStudySection?.('generate');
    if (action === 'review') window.startReview?.(5);
    if (action === 'chat') page('chat');
  });
  $('#close-evolution').onclick = () => $('#evolution-dialog').close();
  $('#evolution-share').onclick = () => { $('#evolution-dialog').close(); openShare(); };

  function loadCharacter() {
    return new Promise(resolve => {
      const source = $('#cosmo-pet .cosmo-character');
      if (!source) return resolve(null);
      const copy = source.cloneNode(true);
      const from = [source,...source.querySelectorAll('*')], to = [copy,...copy.querySelectorAll('*')];
      from.forEach((node,i) => {
        const style = getComputedStyle(node);
        for (const property of ['fill','display','opacity','stroke','stroke-width']) {
          to[i].style.setProperty(property,style.getPropertyValue(property));
        }
      });
      copy.setAttribute('width','384'); copy.setAttribute('height','336');
      const url = URL.createObjectURL(new Blob([new XMLSerializer().serializeToString(copy)],{type:'image/svg+xml'}));
      const image = new Image();
      image.onload = () => { URL.revokeObjectURL(url); resolve(image); };
      image.onerror = () => { URL.revokeObjectURL(url); resolve(null); }; image.src = url;
    });
  }
  let shareCharacter = null;
  function drawShare() {
    const canvas = $('#cosmo-share-preview'), ctx = canvas.getContext('2d');
    const gradient = ctx.createLinearGradient(0,0,720,900);
    gradient.addColorStop(0,'#1c3446'); gradient.addColorStop(1,'#553b72');
    ctx.fillStyle = gradient; ctx.fillRect(0,0,720,900);
    ctx.strokeStyle = '#ffffff20'; ctx.lineWidth = 2;
    for (let x=0;x<720;x+=36) { ctx.beginPath(); ctx.moveTo(x,0); ctx.lineTo(x,900); ctx.stroke(); }
    for (let y=0;y<900;y+=36) { ctx.beginPath(); ctx.moveTo(0,y); ctx.lineTo(720,y); ctx.stroke(); }
    const pl = window.uiLanguage?.() === 'pl';
    ctx.fillStyle = '#e2e8c1'; ctx.font = 'bold 28px monospace'; ctx.fillText('STUDYBUDDY',50,65);
    ctx.fillStyle = '#ffffff'; ctx.font = 'bold 54px monospace'; ctx.fillText(pl ? 'MOJE COSMO' : 'MY COSMO',50,145);
    ctx.fillStyle = '#b7d4be'; ctx.fillRect(48,180,624,470);
    ctx.imageSmoothingEnabled = false;
    if (shareCharacter) ctx.drawImage(shareCharacter,105,205,510,420);
    ctx.fillStyle = '#fff'; ctx.font = 'bold 38px monospace'; ctx.fillText((pl ? 'POZIOM ' : 'LEVEL ') + (state?.pet?.level || 1),50,730);
    ctx.font = '24px monospace';
    const weekly = $('#share-weekly').checked;
    const subtitle = weekly && latest ? (pl ? 'Powtórki w tym tygodniu: ' + latest.reviews : latest.reviews + ' card reviews this week') : (pl ? 'Towarzysz nauki' : 'Study companion');
    ctx.fillText(subtitle,50,785,620);
    ctx.fillStyle = '#c1d9e8'; ctx.font = '20px monospace'; ctx.fillText('Made with StudyBuddy',50,855);
  }
  async function openShare() {
    shareCharacter = await loadCharacter(); drawShare();
    if (!dialog.open) dialog.showModal();
  }
  $('#share-weekly').onchange = drawShare;
  $('#share-cosmo').onclick = openShare;
  window.shareWeekly = () => { $('#share-weekly').checked = true; openShare(); };
  $('#close-share').onclick = () => dialog.close();
  $('#download-cosmo').onclick = () => {
    const a = document.createElement('a'); a.download = 'my-cosmo.png';
    a.href = $('#cosmo-share-preview').toDataURL('image/png'); a.click();
  };
  window.shareChallenge = deck => {
    try {
      const {fragment,count} = window.CosmoChallenge.encode(deck);
      const url = new URL('/static/challenge.html',location.origin);
      url.hash = fragment;
      $('#challenge-url').value = url.href;
      $('#challenge-status').textContent = count + ' · ' + tr('Questions') +
        (['localhost','127.0.0.1'].includes(location.hostname) ? ' · ' + tr('This link requires a publicly reachable StudyBuddy address for remote friends.') : '');
      $('#challenge-dialog').showModal();
    } catch (error) { notify(error.message); }
  };
  $('#close-challenge').onclick = () => $('#challenge-dialog').close();
  $('#copy-challenge').onclick = async () => {
    const input = $('#challenge-url');
    try { await navigator.clipboard.writeText(input.value); $('#challenge-status').textContent = tr('Link copied'); }
    catch (_) { input.focus(); input.select(); $('#challenge-status').textContent = tr('Select and copy the link.'); }
  };
})();
