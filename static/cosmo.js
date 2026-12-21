// One companion travels between her room and the workspace dock.
(() => {
  const pet = document.querySelector('#cosmo-pet');
  const toggle = document.querySelector('#motion-toggle');
  const status = document.querySelector('#cosmo-reaction');
  const prompt = document.querySelector('#cosmo-speech');
  const speechText = document.querySelector('#cosmo-speech-text');
  const speechAction = document.querySelector('#cosmo-speech-action');
  if (!pet || !toggle) return;
  const gaze = pet.querySelector('.nv-gaze');
  const head = pet.querySelector('.nv-head');
  const reduced = window.matchMedia('(prefers-reduced-motion: reduce)');
  const read = key => { try { return localStorage.getItem(key); } catch (_) { return null; } };
  const save = (key,value) => { try { localStorage.setItem(key,value); } catch (_) {} };
  let paused = read('cosmo-motion') === 'paused' || (read('cosmo-motion') !== 'playing' && reduced.matches);
  let night = read('cosmo-night') === 'on';
  let reactionTimer, promptTimer, proposalTimer, sleepTimer, taps = 0;
  let feedbackTimer, lastCurious = 0;
  let flight = null, departure = null, waveTimer, activityTimer, lastWake = 0;
  let lookFrame = 0, landingTimer, look = {x:0,y:0,turn:0,shift:0}, target = {...look};
  let idleTimer, idleEnd, idleAction = '', driveAnimation, lastActivity = Date.now();
  let grab = null, carry = null, suppressClick = false;
  let normalWidth = Number(read('cosmo-normal-width')) || 0, grabFrame = 0;
  let idleBag = [['scratch',3400],['drive',6500]];
  const idleActions = [
    ['scratch',3400],['look',3300],['drive',6500],['stretch',2900],
    ['inspect',3400],['doze',4000],['bounce',2200],['signal',2600],['cheer',2400]
  ];
  let page = 'home';
  const home = document.querySelector('#home-scene');
  const room = document.querySelector('.room-preview');
  const dock = document.createElement('aside');
  dock.className = 'cosmo-dock'; dock.hidden = true;
  dock.setAttribute('aria-label','Cosmo companion');
  const dockLabel = document.createElement('div');
  dockLabel.className = 'dock-label'; dockLabel.textContent = 'Cosmo is watching';
  const dockStage = document.createElement('div'); dockStage.className = 'dock-stage';
  dock.append(dockLabel,dockStage); document.body.append(dock);
  const context = {
    chat:'Cosmo is listening', calendar:'Cosmo is checking dates', study:'Cosmo is studying',
    duel:'Cosmo is watching the duel', missions:'Cosmo is learning with you', sources:'Cosmo is reading', profile:'Cosmo is observing',
    career:'Cosmo is reviewing your portfolio', appearance:'Cosmo is observing', organizer:'Cosmo is organizing with you'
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
    if (paused || document.hidden || !visible || flight || grab || carry ||
        ['is-proposing','is-waving','is-happy','is-sleeping','is-curious','is-feature-playing'].some(c => pet.classList.contains(c))) {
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
    cancelCarry();
    const source = flight ? flight.ghost : pet;
    departure = source.getBoundingClientRect();
    if ((pet.parentElement === home || pet.parentElement === room) && pet.offsetWidth) {
      normalWidth = pet.offsetWidth; save('cosmo-normal-width',String(normalWidth));
    }
    stopIdle();
    endFlight();
  }
  function travel(destination, quiet = false) {
    const start = departure; departure = null;
    if (pet.parentElement === destination) { if (!quiet) wave(); return; }
    if (destination === dockStage && normalWidth) {
      document.documentElement.style.setProperty('--cosmo-dock-width',normalWidth + 'px');
      document.documentElement.style.setProperty('--cosmo-dock-height',(normalWidth * 84 / 96 + 32) + 'px');
    }
    destination.append(pet);
    pet.classList.toggle('room-pet',destination === room);
    applyRoomPosition(destination);
    if (quiet) return;
    if (paused || !start || !start.width || !pet.animate) { wave(); return; }
    const finish = pet.getBoundingClientRect();
    if (!finish.width || !finish.height) return;
    const ghost = document.createElement('div');
    ghost.className = 'cosmo-flight';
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
    toggle.querySelector('span').textContent = paused ? 'Resume animations' : 'Pause animations';
    toggle.querySelector('use').setAttribute('href',paused ? '#i-play' : '#i-pause');
    toggle.setAttribute('aria-pressed', String(paused));
    if (paused) resetLook();
    if (paused) { cancelCarry(); endFlight(); stopIdle(); clearTimeout(idleTimer); pet.classList.remove('is-waving'); }
    else scheduleIdle();
    document.dispatchEvent(new CustomEvent('device-settings-change'));
  }
  function settings() {
    document.documentElement.classList.toggle('night-mode', night);
    document.querySelector('#night-toggle').setAttribute('aria-pressed',String(night));
    document.dispatchEvent(new CustomEvent('device-settings-change'));
  }
  function hideProposal() {
    clearTimeout(promptTimer); pet.classList.remove('is-proposing'); prompt.hidden = true;
  }
  function positionSpeech() {
    if (prompt.hidden) return;
    const anchor = pet.getBoundingClientRect();
    if (!anchor.width || anchor.bottom < 0 || anchor.top > window.innerHeight || flight) {
      hideProposal(); return;
    }
    const gap = 12, margin = 10;
    prompt.style.width = '';
    const rightRoom = window.innerWidth - anchor.right - gap - margin;
    const leftRoom = anchor.left - gap - margin;
    const sideRoom = Math.max(rightRoom,leftRoom);
    if (sideRoom >= 150) prompt.style.width = Math.min(280,sideRoom) + 'px';
    const box = prompt.getBoundingClientRect();
    let left, top = anchor.top + (anchor.height - box.height) * .35, side;
    if (rightRoom >= box.width && rightRoom >= leftRoom) {
      left = anchor.right + gap; side = 'right';
    } else if (anchor.left - gap - box.width >= margin) {
      left = anchor.left - gap - box.width; side = 'left';
    } else {
      left = anchor.left + (anchor.width - box.width) / 2;
      top = anchor.top - box.height - gap; side = 'above';
      if (top < margin) { top = anchor.bottom + gap; side = 'below'; }
    }
    left = Math.max(margin,Math.min(left,window.innerWidth-box.width-margin));
    top = Math.max(margin,Math.min(top,window.innerHeight-box.height-margin));
    prompt.style.left = left + 'px'; prompt.style.top = top + 'px'; prompt.dataset.side = side;
    prompt.style.setProperty('--tail-x',Math.max(14,Math.min(box.width-20,anchor.left+anchor.width/2-left)) + 'px');
  }
  const speechDay = () => localDay(new Date());
  const recentlyShown = key => Date.now() - Number(read(key) || 0) < 4 * 60 * 60 * 1000;
  function suggestion() {
    if (!state) return null;
    const today = Date.parse(speechDay());
    const deadlines = upcoming().map(item => ({item, days:Math.round((Date.parse(item.day)-today)/86400000)}))
      .filter(x => x.days <= 7).sort((a,b) => a.days-b.days);
    for (const {item,days} of deadlines) {
      const key = 'cosmo-speech-' + speechDay() + '-' + item.id + '-' + item.day;
      if (recentlyShown(key)) continue;
      const exam = (item.type === 'exam' || item.type === 'quiz') && days > 0;
      return {
        key, title:item.title, day:item.day,
        message:exam ? 'Your exam is coming up. Shall we plan your study?' :
          days === 0 ? 'This deadline is today.' : days === 1 ? 'This deadline is tomorrow.' : 'This deadline is coming up in ' + days + ' days.',
        action:exam ? 'Open study plan' : 'View calendar',
        run:() => exam && window.openExamPlan ? window.openExamPlan(item) : window.page('calendar')
      };
    }
    for (const task of state.daily?.exam_tasks || []) {
      if (task.done) continue;
      const key = 'cosmo-speech-task-' + speechDay() + '-' + task.id;
      if (recentlyShown(key)) continue;
      return {key,title:task.exam_title,message:'A study task is ready for today.',action:'View daily plan',run:() => window.page('home')};
    }
    const weak = state.weak?.[0];
    if (weak && !recentlyShown('cosmo-speech-review-' + speechDay())) return {
      key:'cosmo-speech-review-' + speechDay(), title:weak.topic,
      message:'Want to revisit this tricky topic?',action:'Open study studio',run:() => window.page('study')
    };
    return null;
  }
  function propose(manual = false) {
    if (document.hidden || document.querySelector('dialog[open]')) return;
    if (!manual) {
      const focused = document.activeElement;
      if (!prompt.hidden || flight || grab || carry || idleAction || focused?.matches('textarea,input,select,[contenteditable="true"]')) return;
      const last = Number(read('cosmo-speech-last') || 0);
      if (Date.now() - last < 120000) return;
    }
    const tip = manual ? {
      message:'Cosmo suggests a study break.',action:'Open study studio',run:() => window.page('study')
    } : suggestion();
    if (!tip) return;
    stopIdle(); pet.classList.remove('is-waving');
    pet.classList.remove('is-sleeping');
    pet.classList.add('is-proposing'); prompt.hidden = false;
    speechText.replaceChildren(document.createTextNode(tip.message));
    if (tip.title) {
      const title = document.createElement('strong'); title.dataset.i18nSkip = ''; title.textContent = tip.title;
      speechText.prepend(title,document.createElement('br'));
    }
    if (tip.day) {
      const date = document.createElement('small'); date.className = 'cosmo-speech-date';
      date.textContent = new Date(tip.day + 'T12:00:00').toLocaleDateString(uiLocale(),{day:'numeric',month:'short'});
      speechText.append(date);
    }
    speechAction.textContent = tip.action;
    speechAction.onclick = () => { hideProposal(); tip.run(); };
    positionSpeech();
    requestAnimationFrame(positionSpeech);
    if (tip.key) save(tip.key,String(Date.now()));
    save('cosmo-speech-last',String(Date.now()));
    window.CosmoAudio?.play('ask');
    clearTimeout(promptTimer); promptTimer = setTimeout(hideProposal, 18000);
  }
  function scheduleProposal() {
    clearInterval(proposalTimer);
    proposalTimer = setInterval(() => propose(), 45000);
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

  function applyRoomPosition(destination) {
    const key = destination === home ? 'home' : destination === room ? 'room' : null;
    const stored = key ? read('cosmo-position-' + key) : null;
    const position = stored === null ? NaN : Number(stored);
    pet.classList.toggle('is-room-placed',Number.isFinite(position));
    if (Number.isFinite(position)) pet.style.setProperty('--cosmo-room-left',Math.max(0,Math.min(1,position))*46 + '%');
    else pet.style.removeProperty('--cosmo-room-left');
  }
  function cancelCarry() {
    cancelAnimationFrame(grabFrame); grabFrame = 0;
    if (grab) {
      const current = grab; grab = null;
      current.ghost?.remove();
      if (pet.hasPointerCapture?.(current.id)) pet.releasePointerCapture(current.id);
    }
    if (carry) {
      const current = carry; carry = null;
      current.animation?.cancel(); current.ghost.remove(); current.extra?.remove(); current.stars?.remove();
    }
    pet.style.opacity = ''; pet.classList.remove('is-being-held','is-grab-prepared');
  }
  function grabPoint(e) {
    const svg = pet.querySelector('svg'), matrix = svg.getScreenCTM();
    const point = svg.createSVGPoint();
    point.x = e.clientX; point.y = e.clientY;
    return matrix ? point.matrixTransform(matrix.inverse()) : {x:48,y:50};
  }
  function grabPart({x,y}) {
    if (y < 36) return 'head';
    if (y >= 70) return x < 48 ? 'left-foot' : 'right-foot';
    if (x < 34 && y < 62) return 'left-hand';
    if (x > 63 && y < 62) return 'right-hand';
    return 'belly';
  }
  function handOutsideRoom(x,y) {
    const scene = page === 'home' ? home : page === 'room' ? room : null;
    if (!scene) return 1;
    const r = scene.getBoundingClientRect();
    return x >= r.left && x <= r.right && y >= r.top && y <= r.bottom ? 0 : 1;
  }
  function roomBounds() {
    const scene = page === 'home' ? home : page === 'room' ? room : null;
    return scene?.getBoundingClientRect() || null;
  }
  function updateGroundTarget() {
    const r = roomBounds();
    if (!r) return;
    const scale = Math.min(grab.rect.width/96,grab.rect.height/84);
    let target;
    if (grab.hand) {
      // Move the tracks only once the arm reaches its comfortable extension.
      const shoulder = (grab.part === 'left-hand' ? 30 : 63)*scale;
      const shoulderY = pet.getBoundingClientRect().top + 42*scale;
      const vertical = Math.min(25*scale,Math.abs(grab.cursorY-shoulderY));
      const reach = Math.sqrt(Math.max(0,(25*scale)**2-vertical**2));
      const handOffset = grab.cursorX-(grab.groundX+shoulder);
      target = grab.groundX + Math.sign(handOffset)*Math.max(0,Math.abs(handOffset)-reach);
    } else target = grab.cursorX-grab.freePivotX;
    grab.groundTarget = Math.max(r.left,Math.min(r.right-grab.rect.width,target));
  }
  function rollTracks(ghost, distance) {
    if (!distance) return;
    const scale = Math.min(grab.rect.width/96,grab.rect.height/84) || 1;
    grab.trackPhase = (grab.trackPhase-distance/scale) % 8;
    ghost.querySelector('.track-treads')?.setAttribute('transform','translate('+grab.trackPhase+' 0)');
  }
  function pixelArmPaths(shoulder, elbow, hand) {
    function distance(x,y,a,b) {
      const dx = b[0]-a[0], dy = b[1]-a[1];
      const t = Math.max(0,Math.min(1,((x-a[0])*dx+(y-a[1])*dy)/(dx*dx+dy*dy || 1)));
      return Math.hypot(x-a[0]-t*dx,y-a[1]-t*dy);
    }
    function raster(radius) {
      let path = '';
      const points = [shoulder,elbow,hand];
      const minX = Math.floor((Math.min(...points.map(p => p[0]))-radius)/2)*2;
      const maxX = Math.ceil((Math.max(...points.map(p => p[0]))+radius)/2)*2;
      const minY = Math.floor((Math.min(...points.map(p => p[1]))-radius)/2)*2;
      const maxY = Math.ceil((Math.max(...points.map(p => p[1]))+radius)/2)*2;
      for (let y=minY; y<maxY; y+=2) {
        let run = null;
        for (let x=minX; x<=maxX; x+=2) {
          const filled = x < maxX && Math.min(distance(x+1,y+1,shoulder,elbow),distance(x+1,y+1,elbow,hand)) <= radius;
          if (filled && run === null) run = x;
          if (!filled && run !== null) {
            const width = x-run; path += 'M'+run+' '+y+'h'+width+'v2h-'+width+'z'; run = null;
          }
        }
      }
      return path;
    }
    return [raster(4),raster(2)];
  }
  function prepareGripArt(ghost, part) {
    if (part !== 'left-hand' && part !== 'right-hand') return;
    const side = part === 'left-hand' ? 'left' : 'right';
    const ns = 'http://www.w3.org/2000/svg';
    let group = ghost.querySelector('.nv-grip-' + side);
    if (!group) {
      group = document.createElementNS(ns,'g');
      group.setAttribute('class','nv-grip-arm nv-grip-' + side);
      ghost.querySelector('.nv-sit').append(group);
    }
    for (const name of ['grip-outline','grip-fill','grip-palm','grip-hand']) {
      let node = group.querySelector('.' + name);
      if (node && node.tagName.toLowerCase() !== 'path') { node.remove(); node = null; }
      if (!node) {
        node = document.createElementNS(ns,'path'); node.setAttribute('class',name); group.append(node);
      }
    }
    // Keep the palm above the outline even when an older page supplied the SVG.
    for (const name of ['grip-outline','grip-fill','grip-palm','grip-hand']) group.append(group.querySelector('.' + name));
  }
  function safePaintHandGrip() {
    try { paintHandGrip(); }
    catch (error) {
      if (!grab?.ghost) return;
      grab.hand = false; grab.pivotX = grab.freePivotX; grab.pivotY = grab.freePivotY;
      grab.ghost.classList.remove('grab-left-hand','grab-right-hand');
      Object.assign(grab.ghost.style,{left:grab.cursorX-grab.pivotX+'px',top:grab.cursorY-grab.pivotY+'px',
        transformOrigin:grab.pivotX+'px '+grab.pivotY+'px'});
      console.warn('Cosmo grip animation could not be drawn.',error);
    }
  }
  function paintHandGrip() {
    if (!grab?.hand || !grab.ghost) return;
    const left = grab.part === 'left-hand', t = grab.blend;
    const mix = (a,b) => a+(b-a)*t;
    const shoulder = left ? [30,42] : [63,42];
    const {width:w,height:h} = grab.rect, scale = Math.min(w/96,h/84);
    const padX = (w-96*scale)/2, padY = (h-84*scale)/2;
    const groundY = pet.getBoundingClientRect().top;
    const raisedX = left ? 26 : 68, raisedY = 18;
    const bodyX = mix(grab.groundX,grab.cursorX-padX-raisedX*scale);
    const bodyY = mix(groundY,grab.cursorY-padY-raisedY*scale);
    const raw = [(grab.cursorX-bodyX-padX)/scale,(grab.cursorY-bodyY-padY)/scale];
    const dx = raw[0]-shoulder[0], dy = raw[1]-shoulder[1], length = Math.hypot(dx,dy) || 1;
    const reach = Math.min(1,26/length);
    const hand = [Math.round((shoulder[0]+dx*reach)/2)*2,Math.round((shoulder[1]+dy*reach)/2)*2];
    const vx = hand[0]-shoulder[0], vy = hand[1]-shoulder[1], d = Math.hypot(vx,vy) || 1;
    const bend = Math.min(Math.sqrt(Math.max(0,13**2-(d/2)**2)),Math.max(1.5,(26-d)*.3))*(left ? 1 : -1);
    const elbow = [(shoulder[0]+hand[0])/2-vy/d*bend,(shoulder[1]+hand[1])/2+vx/d*bend];
    grab.pivotX = padX+hand[0]*scale; grab.pivotY = padY+hand[1]*scale;
    const group = grab.ghost.querySelector(left ? '.nv-grip-left' : '.nv-grip-right');
    const [outline,fill] = pixelArmPaths(shoulder,elbow,hand);
    group.querySelector('.grip-outline').setAttribute('d',outline);
    group.querySelector('.grip-fill').setAttribute('d',fill);
    const [hx,hy] = hand;
    group.querySelector('.grip-palm').setAttribute('d','M'+(hx-2)+' '+(hy-4)+'h4v2h2v4h-2v2h-4v-2h-2v-4h2z');
    group.querySelector('.grip-hand').setAttribute('d','M'+(hx-2)+' '+(hy-2)+'h4v4h-4z');
    Object.assign(grab.ghost.style,{left:bodyX+'px',top:bodyY+'px',
      transformOrigin:grab.pivotX+'px '+grab.pivotY+'px'});
  }
  function swingGrab() {
    grabFrame = 0;
    if (!grab?.ghost) return;
    if (grab.onFloor && !grab.hand) return;
    const now = performance.now(), dt = Math.min(.035,Math.max(.001,(now-grab.lastFrame)/1000));
    grab.lastFrame = now;
    // A damped pendulum settles beneath the actual point of contact.
    grab.velocity += ((grab.restAngle-grab.angle)*24 - grab.velocity*4.8)*dt;
    grab.angle += grab.velocity*dt;
    if (grab.hand && Math.abs(grab.angle) > 24) {
      grab.angle = Math.sign(grab.angle)*24; grab.velocity *= -.35;
    }
    if (grab.hand) {
      if (grab.targetBlend === 0) updateGroundTarget();
      grab.blend += (grab.targetBlend-grab.blend)*(1-Math.exp(-12*dt));
      const previousX = grab.groundX;
      grab.groundX += (grab.groundTarget-grab.groundX)*(1-Math.exp(-14*dt));
      rollTracks(grab.ghost,(grab.groundX-previousX)*(1-grab.blend));
      safePaintHandGrip();
    }
    grab.renderAngle = grab.hand ? grab.angle*grab.blend : grab.angle;
    grab.ghost.style.transform = 'rotate(' + grab.renderAngle + 'deg)';
    if (Math.abs(grab.restAngle-grab.angle) > .1 || Math.abs(grab.velocity) > .1 ||
        (grab.hand && (Math.abs(grab.targetBlend-grab.blend) > .002 ||
          Math.abs(grab.groundTarget-grab.groundX) > .2))) grabFrame = requestAnimationFrame(swingGrab);
  }
  function startGrab(e) {
    if (e.button !== 0 || grab || carry || flight) return;
    pet.classList.add('is-grab-prepared');
    resetLook(); gaze.style.transform = ''; head.style.removeProperty('--head-turn'); head.style.removeProperty('--head-shift');
    const rect = pet.getBoundingClientRect();
    const point = grabPoint(e), part = grabPart(point);
    const dx = 48-point.x, dy = 50-point.y;
    let restAngle = 90-Math.atan2(dy,dx)*180/Math.PI;
    if (restAngle > 180) restAngle -= 360;
    if (part === 'belly') restAngle *= .12;
    const hand = part === 'left-hand' || part === 'right-hand';
    const pivotX = e.clientX-rect.left, pivotY = e.clientY-rect.top;
    const blend = handOutsideRoom(e.clientX,e.clientY);
    if (hand) restAngle = 0;
    grab = {id:e.pointerId,x:e.clientX,y:e.clientY,rect,part,ghost:null,angle:0,
      hand,pivotX,pivotY,blend:0,targetBlend:blend,cursorX:e.clientX,cursorY:e.clientY,
      freePivotX:pivotX,freePivotY:pivotY,groundX:rect.left,groundTarget:rect.left,
      trackPhase:0,onFloor:false,renderAngle:0,restAngle,velocity:0,lastX:e.clientX,lastFrame:performance.now()};
    pet.setPointerCapture(e.pointerId);
  }
  function moveGrab(e) {
    if (!grab || grab.id !== e.pointerId) return;
    const dx = e.clientX-grab.x, dy = e.clientY-grab.y;
    if (!grab.ghost && Math.hypot(dx,dy) < 6) return;
    if (!grab.ghost) {
      hideProposal(); stopIdle(); resetLook();
      const ghost = document.createElement('div');
      ghost.className = 'cosmo-drag-ghost grab-' + grab.part;
      ghost.setAttribute('aria-hidden','true');
      ghost.append(pet.querySelector('svg').cloneNode(true));
      Object.assign(ghost.style,{left:e.clientX-grab.freePivotX+'px',top:e.clientY-grab.freePivotY+'px',
        width:grab.rect.width+'px',height:grab.rect.height+'px'});
      prepareGripArt(ghost,grab.part);
      document.body.append(ghost); grab.ghost = ghost;
      ghost.style.transformOrigin = grab.pivotX + 'px ' + grab.pivotY + 'px';
      pet.style.opacity = '0'; pet.classList.add('is-being-held');
      window.CosmoAudio?.play('curious');
    }
    const {ghost,rect} = grab;
    Object.assign(ghost.style,{width:rect.width+'px',height:rect.height+'px'});
    grab.cursorX = e.clientX; grab.cursorY = e.clientY;
    if (grab.hand) {
      grab.targetBlend = handOutsideRoom(e.clientX,e.clientY);
      if (!grab.targetBlend) updateGroundTarget();
      if (paused) { grab.blend = grab.targetBlend; grab.groundX = grab.groundTarget; }
      safePaintHandGrip();
    } else if (!handOutsideRoom(e.clientX,e.clientY)) {
      grab.onFloor = true; updateGroundTarget();
      const previousX = grab.groundX; grab.groundX = grab.groundTarget;
      rollTracks(ghost,grab.groundX-previousX);
      grab.pivotX = e.clientX-grab.groundX;
      grab.pivotY = e.clientY-pet.getBoundingClientRect().top;
      grab.angle = grab.renderAngle = grab.velocity = 0;
      Object.assign(ghost.style,{left:grab.groundX+'px',top:pet.getBoundingClientRect().top+'px',
        transformOrigin:grab.pivotX+'px '+grab.pivotY+'px',transform:'none'});
    } else {
      grab.onFloor = false; grab.pivotX = grab.freePivotX; grab.pivotY = grab.freePivotY;
      Object.assign(ghost.style,{left:e.clientX-grab.pivotX+'px',top:e.clientY-grab.pivotY+'px',
        transformOrigin:grab.pivotX+'px '+grab.pivotY+'px'});
    }
    const movement = e.clientX-grab.lastX; grab.lastX = e.clientX;
    if (!paused) {
      grab.velocity = Math.max(-350,Math.min(350,grab.velocity + movement*1.6));
      if (!grabFrame) { grab.lastFrame = performance.now(); grabFrame = requestAnimationFrame(swingGrab); }
    }
  }
  async function releaseGrab(e) {
    if (!grab || grab.id !== e.pointerId) return;
    const current = grab; grab = null;
    cancelAnimationFrame(grabFrame); grabFrame = 0;
    if (pet.hasPointerCapture(e.pointerId)) pet.releasePointerCapture(e.pointerId);
    if (!current.ghost) { pet.classList.remove('is-grab-prepared'); return; }
    suppressClick = true; setTimeout(() => suppressClick = false,0);
    let ghost = current.ghost;
    // Rebase the pivot to the centre without changing the visible pose.
    const w = current.rect.width, h = current.rect.height;
    const ox = current.pivotX, oy = current.pivotY;
    const a = current.angle * Math.PI/180;
    const cx = parseFloat(ghost.style.left)+ox+Math.cos(a)*(w/2-ox)-Math.sin(a)*(h/2-oy);
    const cy = parseFloat(ghost.style.top)+oy+Math.sin(a)*(w/2-ox)+Math.cos(a)*(h/2-oy);
    const start = {left:cx-w/2,top:cy-h/2,width:w,height:h};
    Object.assign(ghost.style,{left:start.left+'px',top:start.top+'px',transformOrigin:'center center',
      transform:'rotate('+current.angle+'deg)'});
    const active = {ghost,animation:null}; carry = active;
    const scene = page === 'home' ? home : page === 'room' ? room : null;
    const sceneRect = scene?.getBoundingClientRect();
    const inside = sceneRect && e.clientX >= sceneRect.left && e.clientX <= sceneRect.right &&
      e.clientY >= sceneRect.top && e.clientY <= sceneRect.bottom;
    async function animateGhost(frames, duration) {
      if (paused || !ghost.animate) return;
      active.animation = ghost.animate(frames,{duration,easing:'ease-in-out',fill:'forwards'});
      await active.animation.finished;
      active.animation.cancel(); active.animation = null;
    }
    function placeGhost(rect, angle = 0) {
      Object.assign(ghost.style,{left:rect.left+'px',top:rect.top+'px',width:rect.width+'px',
        height:rect.height+'px',transform:'rotate('+angle+'deg)'});
    }
    function toward(from, to, angle = 0) {
      const dx = (to.left+to.width/2)-(from.left+from.width/2);
      const dy = (to.top+to.height/2)-(from.top+from.height/2);
      return 'translate('+dx+'px,'+dy+'px) rotate('+angle+'deg) scale('+to.width/from.width+','+to.height/from.height+')';
    }
    try {
      if (inside) {
        const available = Math.max(1,sceneRect.width-current.rect.width);
        const left = e.clientX - current.pivotX;
        const ratio = Math.max(0,Math.min(1,(left-sceneRect.left)/available));
        save('cosmo-position-' + (page === 'home' ? 'home' : 'room'),String(ratio));
        applyRoomPosition(scene);
        const to = pet.getBoundingClientRect();
        await animateGhost([{transform:'rotate('+current.angle+'deg)'},{transform:toward(start,to)}],300);
      } else {
        ghost.className = 'cosmo-drag-ghost is-falling is-lying';
        const angle = current.angle < -15 ? -90 : 90;
        const bounds = ghost.querySelector('svg').getBBox();
        const scale = Math.min(w/96,h/84);
        function paintedBounds(turn) {
          const r = turn*Math.PI/180, cos = Math.cos(r), sin = Math.sin(r);
          const corners = [bounds.x,bounds.x+bounds.width].flatMap(x =>
            [bounds.y,bounds.y+bounds.height].map(y => {
              const px = (x-48)*scale, py = (y-42)*scale;
              return {x:px*cos-py*sin,y:px*sin+py*cos};
            }));
          return {left:Math.min(...corners.map(p => p.x)),right:Math.max(...corners.map(p => p.x)),
            bottom:Math.max(...corners.map(p => p.y))};
        }
        const lyingBounds = paintedBounds(angle);
        const floorX = Math.max(-lyingBounds.left,Math.min(window.innerWidth-lyingBounds.right,e.clientX));
        const floorY = window.innerHeight-lyingBounds.bottom;
        const floor = {left:floorX-w/2,top:floorY-h/2,width:w,height:h};
        const bounce = {...floor,top:floor.top-24};
        await animateGhost([{transform:'rotate('+current.angle+'deg)',offset:0},
          {transform:toward(start,bounce,angle*1.12),offset:.73},
          {transform:toward(start,floor,angle),offset:1}],650);
        if (carry !== active) return;
        placeGhost(floor,angle); ghost.classList.add('is-dizzy');
        const stars = document.createElement('span'); stars.className = 'cosmo-dizzy-stars';
        const r = angle*Math.PI/180;
        const headX = floorX + ((45-48)*Math.cos(r)-(23-42)*Math.sin(r))*scale;
        const headTop = floorY + Math.min(...[23,67].flatMap(x => [5,35].map(y =>
          ((x-48)*Math.sin(r)+(y-42)*Math.cos(r))*scale)));
        Object.assign(stars.style,{left:headX+'px',top:(headTop-10)+'px'});
        stars.style.setProperty('--orbit-radius',Math.min(28,Math.max(14,scale*12))+'px');
        for (const symbol of ['✦','✧','✦']) {
          const star = document.createElement('i'); star.textContent = symbol; stars.append(star);
        }
        document.body.append(stars); active.stars = stars;
        window.CosmoAudio?.play('curious');
        await new Promise(resolve => setTimeout(resolve,1100));
        if (carry !== active) return;
        stars.remove(); active.stars = null; ghost.classList.remove('is-dizzy');
        ghost.classList.add('is-rising');
        const riseFrames = [angle,angle*.78,angle*.42,-angle*.07,0].map((turn,index) => {
          const centerY = window.innerHeight-paintedBounds(turn).bottom;
          const moved = {...floor,top:floor.top+centerY-floorY};
          return {transform:toward(floor,moved,turn),offset:[0,.28,.62,.84,1][index]};
        });
        await animateGhost(riseFrames,800);
        if (carry !== active) return;
        const standing = {left:floorX-w/2,top:window.innerHeight-paintedBounds(0).bottom-h/2,width:w,height:h};
        placeGhost(standing); ghost.classList.remove('is-lying','is-rising');
        const target = pet.getBoundingClientRect();
        const arc = {left:(standing.left+target.left)/2,top:(standing.top+target.top)/2-100,
          width:(w+target.width)/2,height:(h+target.height)/2};
        await animateGhost([{transform:'none',offset:0},{transform:toward(standing,arc,-12),offset:.5},
          {transform:toward(standing,target),offset:1}],850);
      }
    } catch (_) {
      // Navigation or a motion setting can cancel the animation.
    } finally {
      if (carry === active) {
        carry = null; ghost.remove(); active.extra?.remove(); active.stars?.remove(); pet.style.opacity = ''; pet.classList.remove('is-being-held','is-grab-prepared');
        land(); wave(); scheduleIdle();
      }
    }
  }
  pet.addEventListener('pointerdown',startGrab);
  pet.addEventListener('pointermove',moveGrab);
  pet.addEventListener('pointerup',releaseGrab);
  pet.addEventListener('pointercancel',cancelCarry);
  pet.addEventListener('lostpointercapture',() => { if (grab) cancelCarry(); });
  pet.addEventListener('click',e => {
    if (suppressClick) { e.preventDefault(); e.stopImmediatePropagation(); }
  },true);
  applyRoomPosition(home);
  applyMotion(); settings(); wake(); scheduleProposal();
  if (!paused) requestAnimationFrame(wave);
  setTimeout(() => propose(), 18000);
  document.querySelector('#ask-study').onclick = () => propose(true);
  toggle.addEventListener('click', () => {
    paused = !paused; save('cosmo-motion',paused ? 'paused' : 'playing'); applyMotion();
    if (paused) hideProposal();
  });
  reduced.addEventListener('change', e => {
    if (!read('cosmo-motion')) { paused = e.matches; applyMotion(); if (paused) hideProposal(); }
  });
  document.querySelector('#night-toggle').onclick = () => { night = !night; save('cosmo-night',night?'on':'off'); settings(); };
  document.querySelector('#dismiss-prompt').onclick = hideProposal;
  prompt.addEventListener('pointerenter',() => clearTimeout(promptTimer));
  prompt.addEventListener('pointerleave',() => { if (!prompt.contains(document.activeElement)) promptTimer = setTimeout(hideProposal,6000); });
  prompt.addEventListener('focusin',() => clearTimeout(promptTimer));
  prompt.addEventListener('focusout',() => { if (!prompt.matches(':hover')) promptTimer = setTimeout(hideProposal,6000); });
  window.addEventListener('resize',positionSpeech);
  window.addEventListener('scroll',positionSpeech,{passive:true,capture:true});
  document.addEventListener('language-change',positionSpeech);
  document.addEventListener('workspace-before-page', captureDeparture);
  document.addEventListener('workspace-page', e => {
    page = e.detail; hideProposal(); wake();
    const inRoom = page === 'home' || page === 'room';
    dock.hidden = inRoom;
    document.body.classList.toggle('cosmo-docked',!inRoom);
    dockLabel.textContent = context[page] || 'Cosmo is watching';
    travel(page === 'home' ? home : page === 'room' ? room : dockStage,page === 'organizer');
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
    if (paused || flight || grab || carry || e.pointerType === 'touch') return;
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
  document.addEventListener('cosmo-feedback',e => {
    clearTimeout(feedbackTimer);
    pet.classList.remove('is-feedback-good','is-feedback-bad');
    const good = e.detail === 'good' || e.detail === 'quiet-good';
    pet.classList.add(good ? 'is-feedback-good' : 'is-feedback-bad');
    status.textContent = e.detail === 'quiet-good' ? '' : good ? 'Cosmo: Nice work! ✦' : 'Cosmo: We’ll practice that one again.';
    feedbackTimer = setTimeout(() => {
      pet.classList.remove('is-feedback-good','is-feedback-bad'); status.textContent = '';
    },2200);
  });
  document.addEventListener('cosmo-feature-start',() => {
    stopIdle(); scheduleIdle(9000);
  });
  // Small reactions to work in the active tab.
  for (const event of ['focusin','change','submit']) document.addEventListener(event, e => {
    if (!context[page] || dock.contains(e.target) || paused) return;
    clearTimeout(activityTimer);
    pet.classList.add('is-observing');
    activityTimer = setTimeout(() => pet.classList.remove('is-observing'),1100);
    if (event === 'submit') wave();
  });
  pet.addEventListener('pointerenter', e => {
    if (!paused && !flight) pet.classList.add('is-curious');
    if (e.pointerType === 'mouse' && Date.now()-lastCurious > 3000) {
      window.CosmoAudio?.play('curious'); lastCurious = Date.now();
    }
  });
  pet.addEventListener('pointerleave', () => pet.classList.remove('is-curious'));
  pet.addEventListener('click', async () => {
    wake(); clearTimeout(reactionTimer);
    taps++;
    window.CosmoAudio?.play(taps === 5 ? 'secret' : 'pet');
    if (taps === 5) {
      pet.classList.add('secret-spark');
      if (typeof notify === 'function') notify('Cosmo found a secret sparkle!');
      setTimeout(() => pet.classList.remove('secret-spark'),10000);
    }
    pet.classList.add('is-happy'); status.textContent = taps === 5 ? 'Cosmo found a secret sparkle!' : 'Cosmo is delighted!';
    reactionTimer = setTimeout(() => { pet.classList.remove('is-happy'); status.textContent = ''; },1900);
    try { await api('pet',{action:'interact'}); await refresh(); } catch (_) {}
  });
})();
