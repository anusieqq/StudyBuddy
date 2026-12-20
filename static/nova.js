// One companion travels between her room and the workspace dock.
(() => {
  const pet = document.querySelector('#nova-pet');
  const toggle = document.querySelector('#motion-toggle');
  const status = document.querySelector('#nova-reaction');
  const prompt = document.querySelector('#study-prompt');
  if (!pet || !toggle) return;
  const gaze = pet.querySelector('.nv-gaze');
  const head = pet.querySelector('.nv-head');
  const reduced = window.matchMedia('(prefers-reduced-motion: reduce)');
  const read = key => { try { return localStorage.getItem(key); } catch (_) { return null; } };
  const save = (key,value) => { try { localStorage.setItem(key,value); } catch (_) {} };
  let paused = read('nova-motion') === 'paused' || (read('nova-motion') !== 'playing' && reduced.matches);
  let night = read('nova-night') === 'on', sound = read('nova-sound') === 'on';
  let reactionTimer, promptTimer, proposalTimer, sleepTimer, audio, taps = 0;
  let flight = null, departure = null, waveTimer, activityTimer, lastWake = 0;
  let lookFrame = 0, landingTimer, look = {x:0,y:0,turn:0,shift:0}, target = {...look};
  let idleTimer, idleEnd, idleAction = '', driveAnimation, lastActivity = Date.now();
  let idleBag = [['scratch',3400],['drive',6500]];
  const idleActions = [
    ['scratch',3400],['look',3300],['drive',6500],['stretch',2900],
    ['inspect',3400],['doze',4000],['bounce',2200],['signal',2600],['cheer',2400]
  ];
  let page = 'home';
  const home = document.querySelector('#home-scene');
  const room = document.querySelector('.room-preview');
  const dock = document.createElement('aside');
  dock.className = 'nova-dock'; dock.hidden = true;
  dock.setAttribute('aria-label','Nova companion');
  const dockLabel = document.createElement('div');
  dockLabel.className = 'dock-label'; dockLabel.textContent = 'Nova is watching';
  const dockStage = document.createElement('div'); dockStage.className = 'dock-stage';
  dock.append(dockLabel,dockStage); document.body.append(dock);
  const context = {
    chat:'Nova is listening', calendar:'Nova is checking dates', study:'Nova is studying',
    duel:'Nova is watching the duel', sources:'Nova is reading', profile:'Nova is observing',
    career:'Nova is reviewing your portfolio'
  };
  const randomDelay = (min,max) => min + Math.random()*(max-min);
  function stopIdle() {
    clearTimeout(idleEnd);
    if (driveAnimation) { driveAnimation.cancel(); driveAnimation = null; }
    if (idleAction) {
      pet.classList.remove('is-idle-' + idleAction);
      if (!paused) scheduleIdle();
    }
    idleAction = '';
  }
  function scheduleIdle(delay = randomDelay(6000,9500)) {
    clearTimeout(idleTimer);
    if (!paused) idleTimer = setTimeout(runIdle,delay);
  }
  function recordActivity() {
    lastActivity = Date.now();
    if (idleAction) { stopIdle(); scheduleIdle(); }
  }
  function runIdle() {
    const rect = pet.getBoundingClientRect();
    const visible = rect.width > 0 && rect.bottom > 0 && rect.top < window.innerHeight;
    if (paused || document.hidden || !visible || flight ||
        ['is-proposing','is-waving','is-happy','is-sleeping','is-curious'].some(c => pet.classList.contains(c))) {
      scheduleIdle(3500); return;
    }
    const quiet = Date.now()-lastActivity;
    if (quiet < 5500) { scheduleIdle(5500-quiet+500); return; }
    if (!idleBag.length) {
      idleBag = idleActions.filter(([name]) => name !== 'drive' || page === 'home' || page === 'room');
      for (let i=idleBag.length-1;i>0;i--) {
        const j = Math.floor(Math.random()*(i+1)); [idleBag[i],idleBag[j]] = [idleBag[j],idleBag[i]];
      }
    }
    const index = idleBag.findIndex(([name]) => name !== 'drive' || page === 'home' || page === 'room');
    if (index < 0) { idleBag = []; scheduleIdle(3500); return; }
    const [name,duration] = idleBag.splice(index,1)[0];
    idleAction = name; pet.classList.add('is-idle-' + name);
    if (name === 'look' || name === 'inspect' || name === 'scratch') resetLook();
    if (name === 'drive' && pet.animate) {
      driveAnimation = pet.animate([
        {transform:'translateX(0)',offset:0},
        {transform:'translateX(0)',offset:.1},
        {transform:'translateX(-34%)',offset:.36},
        {transform:'translateX(-34%)',offset:.46},
        {transform:'translateX(34%)',offset:.74},
        {transform:'translateX(34%)',offset:.82},
        {transform:'translateX(0)',offset:1}
      ],{duration,easing:'ease-in-out'});
    }
    idleEnd = setTimeout(() => { stopIdle(); scheduleIdle(randomDelay(8000,16000)); },duration);
  }
  function wave() {
    if (paused || document.hidden) return;
    stopIdle();
    clearTimeout(waveTimer);
    pet.classList.remove('is-waving');
    // Restart the short wave even when two interactions happen close together.
    void pet.offsetWidth;
    pet.classList.add('is-waving');
    waveTimer = setTimeout(() => pet.classList.remove('is-waving'),2200);
  }
  function endFlight() {
    if (!flight) return;
    const active = flight; flight = null;
    active.animation.cancel(); active.ghost.remove();
    pet.style.visibility = '';
  }
  function land() {
    if (paused) return;
    clearTimeout(landingTimer);
    pet.classList.remove('is-landing');
    void pet.offsetWidth;
    pet.classList.add('is-landing');
    landingTimer = setTimeout(() => pet.classList.remove('is-landing'),480);
  }
  function captureDeparture() {
    const source = flight ? flight.ghost : pet;
    departure = source.getBoundingClientRect();
    stopIdle();
    endFlight();
  }
  function travel(destination) {
    const start = departure; departure = null;
    if (pet.parentElement === destination) { wave(); return; }
    destination.append(pet);
    pet.classList.toggle('room-pet',destination === room);
    if (paused || !start || !start.width || !pet.animate) { wave(); return; }
    const finish = pet.getBoundingClientRect();
    if (!finish.width || !finish.height) return;
    const ghost = document.createElement('div');
    ghost.className = 'nova-flight';
    ghost.setAttribute('aria-hidden','true');
    ghost.append(pet.querySelector('svg').cloneNode(true));
    Object.assign(ghost.style,{left:start.left+'px',top:start.top+'px',width:start.width+'px',height:start.height+'px'});
    document.body.append(ghost);
    const dx = finish.left-start.left, dy = finish.top-start.top;
    const sx = finish.width/start.width, sy = finish.height/start.height;
    const arc = Math.min(185,Math.max(75,Math.abs(dx)*.23));
    ghost.dataset.direction = dx < 0 ? 'left' : 'right';
    ghost.style.setProperty('--jump-direction',dx < 0 ? -1 : 1);
    const trail = document.createElement('span'); trail.className = 'jump-trail'; ghost.append(trail);
    pet.style.visibility = 'hidden';
    // Scale around the tracks so the crouch and landing stay grounded.
    function pose(offset,t,arcHeight,squashX,squashY,rotation) {
      const baseX = 1+(sx-1)*t, baseY = 1+(sy-1)*t;
      const x = dx*t + start.width*baseX*(1-squashX)/2;
      const y = dy*t-arcHeight + start.height*baseY*(1-squashY);
      return {offset,transform:'translate('+x+'px,'+y+'px) scale('+baseX*squashX+','+baseY*squashY+') rotate('+rotation+'deg)'};
    }
    const animation = ghost.animate([
      pose(0,0,0,1,1,0), pose(.10,0,0,1.12,.86,0),
      pose(.20,.08,arc*.42,.94,1.08,-7),
      pose(.34,.27,arc*.86,1,1,-9), pose(.50,.5,arc,1,1,-2),
      pose(.67,.75,arc*.8,1,1,8), pose(.82,.94,arc*.28,.98,1.03,5),
      pose(.91,1,0,1.13,.85,0), pose(1,1,0,1,1,0)
    ],{duration:980,easing:'linear',fill:'forwards'});
    const active = {ghost,animation}; flight = active;
    animation.finished.then(() => {
      if (flight !== active) return;
      endFlight(); land(); wave();
    }).catch(() => {});
  }
  function applyMotion() {
    document.documentElement.classList.toggle('animations-paused', paused);
    toggle.textContent = paused ? 'Resume animations' : 'Pause animations';
    toggle.setAttribute('aria-pressed', String(paused));
    if (paused) resetLook();
    if (paused) { endFlight(); stopIdle(); clearTimeout(idleTimer); pet.classList.remove('is-waving'); }
    else scheduleIdle();
  }
  function settings() {
    document.documentElement.classList.toggle('night-mode', night);
    for (const [id,on] of [['#night-toggle',night],['#sound-toggle',sound]]) {
      document.querySelector(id).setAttribute('aria-pressed',String(on));
    }
  }
  function chirp() {
    if (!sound) return;
    try {
      const Audio = window.AudioContext || window.webkitAudioContext;
      audio = audio || new Audio();
      if (audio.state === 'suspended') audio.resume();
      const osc = audio.createOscillator(), gain = audio.createGain(), now = audio.currentTime;
      osc.type = 'square'; osc.frequency.setValueAtTime(520,now); osc.frequency.setValueAtTime(780,now+.06);
      gain.gain.setValueAtTime(.025,now); gain.gain.exponentialRampToValueAtTime(.001,now+.14);
      osc.connect(gain); gain.connect(audio.destination); osc.start(now); osc.stop(now+.15);
    } catch (_) {}
  }
  function hideProposal() {
    clearTimeout(promptTimer); pet.classList.remove('is-proposing'); prompt.classList.add('hidden');
  }
  function propose(manual = false) {
    if (page !== 'home' || (paused && !manual) || document.hidden) return;
    if (!manual && idleAction) { setTimeout(() => propose(),8000); return; }
    stopIdle(); pet.classList.remove('is-waving');
    pet.classList.remove('is-sleeping');
    pet.classList.add('is-proposing'); prompt.classList.remove('hidden');
    clearTimeout(promptTimer); promptTimer = setTimeout(hideProposal, 12000);
  }
  function scheduleProposal() {
    clearInterval(proposalTimer);
    proposalTimer = setInterval(() => propose(), 65000);
  }
  function wake() {
    pet.classList.remove('is-sleeping');
    clearTimeout(sleepTimer);
    sleepTimer = setTimeout(() => {
      if (pet.classList.contains('is-proposing')) { wake(); return; }
      stopIdle(); pet.classList.add('is-sleeping');
      sleepTimer = setTimeout(wake,5000);
    },90000);
  }
  applyMotion(); settings(); wake(); scheduleProposal();
  if (!paused) requestAnimationFrame(wave);
  setTimeout(() => propose(), 18000);
  document.querySelector('#ask-study').onclick = () => propose(true);
  toggle.addEventListener('click', () => {
    paused = !paused; save('nova-motion',paused ? 'paused' : 'playing'); applyMotion();
    if (paused) hideProposal();
  });
  reduced.addEventListener('change', e => {
    if (!read('nova-motion')) { paused = e.matches; applyMotion(); if (paused) hideProposal(); }
  });
  document.querySelector('#night-toggle').onclick = () => { night = !night; save('nova-night',night?'on':'off'); settings(); chirp(); };
  document.querySelector('#sound-toggle').onclick = () => { sound = !sound; save('nova-sound',sound?'on':'off'); settings(); chirp(); };
  document.querySelector('#dismiss-prompt').onclick = hideProposal;
  document.addEventListener('workspace-before-page', captureDeparture);
  document.addEventListener('workspace-page', e => {
    page = e.detail; hideProposal(); wake(); chirp();
    const inRoom = page === 'home' || page === 'room';
    dock.hidden = inRoom;
    document.body.classList.toggle('nova-docked',!inRoom);
    dockLabel.textContent = context[page] || 'Nova is watching';
    travel(page === 'home' ? home : page === 'room' ? room : dockStage);
    if (page === 'home') scheduleProposal();
  });
  function animateLook() {
    lookFrame = 0;
    if (paused) return;
    let moving = false;
    for (const key of Object.keys(look)) {
      const delta = target[key]-look[key];
      look[key] += delta*.22;
      if (Math.abs(delta) > .015) moving = true;
    }
    gaze.style.transform = 'translate('+look.x.toFixed(2)+'px,'+look.y.toFixed(2)+'px)';
    head.style.setProperty('--head-turn',look.turn.toFixed(2)+'deg');
    head.style.setProperty('--head-shift',look.shift.toFixed(2)+'px');
    if (moving) lookFrame = requestAnimationFrame(animateLook);
  }
  function resetLook() {
    target = {x:0,y:0,turn:0,shift:0};
    if (!lookFrame && !paused) lookFrame = requestAnimationFrame(animateLook);
    if (paused) {
      cancelAnimationFrame(lookFrame); lookFrame = 0;
      look = {...target}; gaze.style.transform = '';
      head.style.removeProperty('--head-turn'); head.style.removeProperty('--head-shift');
    }
  }
  document.addEventListener('pointermove', e => {
    recordActivity();
    if (Date.now()-lastWake > 1000) { wake(); lastWake = Date.now(); }
    if (paused || flight || e.pointerType === 'touch') return;
    const rect = pet.getBoundingClientRect();
    if (!rect.width || !rect.height) return;
    const clamp = n => Math.max(-1,Math.min(1,n));
    const x = clamp((e.clientX-(rect.left+rect.width*.48))/Math.max(55,rect.width*.7));
    const y = clamp((e.clientY-(rect.top+rect.height*.28))/Math.max(55,rect.height*.65));
    target = {x:x*3.1,y:y*1.8,turn:x*13+y*2,shift:x*1.8};
    if (!lookFrame) lookFrame = requestAnimationFrame(animateLook);
  });
  document.documentElement.addEventListener('pointerleave', resetLook);
  for (const event of ['pointerdown','keydown','wheel','touchstart']) {
    document.addEventListener(event,recordActivity,{passive:true});
  }
  document.addEventListener('visibilitychange', () => {
    stopIdle(); lastActivity = Date.now(); scheduleIdle();
  });
  // Small reactions to work in the active tab.
  for (const event of ['focusin','change','submit']) document.addEventListener(event, e => {
    if (!context[page] || dock.contains(e.target) || paused) return;
    clearTimeout(activityTimer);
    pet.classList.add('is-observing');
    activityTimer = setTimeout(() => pet.classList.remove('is-observing'),1100);
    if (event === 'submit') wave();
  });
  pet.addEventListener('pointerenter', () => { if (!paused && !flight) pet.classList.add('is-curious'); });
  pet.addEventListener('pointerleave', () => pet.classList.remove('is-curious'));
  pet.addEventListener('click', async () => {
    wake(); chirp(); clearTimeout(reactionTimer);
    taps++;
    if (taps === 5) {
      pet.classList.add('secret-spark');
      status.textContent = 'Nova found a secret sparkle!';
      if (typeof notify === 'function') notify('Nova found a secret sparkle!');
      setTimeout(() => pet.classList.remove('secret-spark'),10000);
    }
    pet.classList.add('is-happy'); status.textContent = 'Nova is delighted!';
    reactionTimer = setTimeout(() => { pet.classList.remove('is-happy'); status.textContent = ''; },1900);
    try { await api('pet',{action:'interact'}); await refresh(); } catch (_) {}
  });
})();
