(() => {
  const pet = document.querySelector('#cosmo-pet');
  const character = pet?.querySelector('.cosmo-character');
  if (!pet || !character) return;
  const reduced = matchMedia('(prefers-reduced-motion: reduce)');
  const ns = 'http://www.w3.org/2000/svg';
  const art = document.createElementNS(ns,'svg');
  for (const [key,value] of Object.entries({viewBox:'0 0 96 84',class:'cosmo-feature-art','aria-hidden':'true'})) art.setAttribute(key,value);
  art.setAttribute('hidden',''); pet.append(art);
  // Coordinates use the same pixel grid as the character.
  const scenes = {
    paths:       {head:[0,-3,3,0], arms:[-10,-24], parts:{mark:['translateY(3px)','translateY(-3px)','translateY(0px)','translateY(3px)']}},
    library:     {head:[0,-5,0,4,0], arms:[-12,-20], parts:{page:['translateY(0px)','translateY(-8px)','translateY(-5px)','translateY(0px)']}},
    exam:        {head:[0,5,4,0], arms:[-8,-22], parts:{mark:['scale(.3)','scale(1.15)','scale(1)','scale(.3)','38px 49px']}},
    memory:      {head:[0,3,-3,0], arms:[-18,-18], parts:{page:['rotate(0deg)','rotate(-12deg)','rotate(8deg)','rotate(0deg)','48px 52px']}},
    teach:       {head:[0,-3,2,0], arms:[-8,-35], parts:{hand:['rotate(0deg)','rotate(-18deg)','rotate(12deg)','rotate(0deg)','53px 57px']}},
    search:      {head:[0,4,-3,0], arms:[-10,-30], parts:{hand:['translate(0px,0px)','translate(-10px,2px)','translate(0px,5px)','translate(0px,0px)']}},
    tasks:       {head:[0,4,6,3,0], arms:[-10,-24], parts:{pen:['translate(0px,0px)','translate(-9px,5px)','translate(-12px,8px)','translate(-5px,1px)','translate(0px,0px)'],mark:['scale(.85)','scale(.85)','scale(1.12)','scale(1)','scale(.85)','34px 51px']}},
    save:        {head:[0,2,0], arms:[-18,-18], parts:{glint:['scale(.3)','scale(1.4)','scale(.8)','scale(.3)','66px 37px']}},
    incorrect:   {head:[0,-5,5,-4,0], arms:[-5,-5], parts:{mark:['scale(.5)','scale(1.15)','scale(1)','scale(.5)','46px 52px']}},
    study:      {head:[0,5,8,7,0], arms:[-12,-12], parts:{page:['rotate(0deg) scaleX(1)','rotate(-8deg) scaleX(.15)','rotate(-12deg) scaleX(-.8)','rotate(0deg) scaleX(1)', '48px 55px']}},
    calendar:   {head:[0,3,-4,4,0], arms:[0,-15], parts:{page:['rotate(0deg) scaleY(1)','rotate(-5deg) scaleY(.12)','rotate(3deg) scaleY(.85)','rotate(0deg) scaleY(1)','48px 43px'],mark:['scale(1)','scale(.75)','scale(1.2)','scale(1)','55px 55px']}},
    appearance: {head:[0,4,7,3,0], arms:[-5,-35], parts:{hand:['translate(0px,0px)','translate(2px,-3px)','translate(-4px,1px)','translate(1px,5px)','translate(-5px,8px)','translate(0px,0px)'],paint:['opacity(.2)','opacity(.2)','opacity(.65)','opacity(1)','opacity(1)']}},
    chat:       {head:[0,-3,3,-2,0], arms:[-8,-20], parts:{bubble:['translateY(4px) scale(.7)','translateY(-2px) scale(1.05)','translateY(-4px) scale(1)','translateY(4px) scale(.7)','70px 28px']}},
    organizer:  {head:[0,5,5,3,0], arms:[-8,-25], parts:{hand:['translate(0px,0px)','translate(-4px,-2px)','translate(-8px,2px)','translate(0px,0px)'],mark:['scale(.8)','scale(1)','scale(1)','scale(.8)','38px 52px']}},
    missions:   {head:[0,-5,2,-3,0], arms:[-15,-22], parts:{flag:['translateY(6px)','translateY(-4px)','translateY(-2px)','translateY(6px)']}},
    duel:       {head:[0,3,-3,0], arms:[-20,-20], parts:{needle:['rotate(0deg)','rotate(110deg)','rotate(240deg)','rotate(360deg)','50px 54px']}},
    sources:    {head:[0,5,8,3,0], arms:[-12,-28], parts:{hand:['translate(0px,0px)','translate(-9px,2px)','translate(-2px,6px)','translate(0px,0px)']}},
    career:     {head:[0,2,-2,0], arms:[-18,-18], parts:{glint:['scale(.2)','scale(1.3)','scale(.7)','scale(.2)','72px 38px']}},
    cards:      {head:[0,3,-3,0], arms:[-12,-18], parts:{page:['scaleX(1)','scaleX(.05)','scaleX(1)','scaleX(1)','45px 50px']}},
    review:     {head:[0,4,0,3,0], arms:[-12,-20], parts:{mark:['scale(.2)','scale(1.2)','scale(1)','scale(.2)','54px 53px']}},
    quiz:       {head:[0,4,5,0], arms:[-8,-28], parts:{hand:['translate(0px,0px)','translate(-5px,2px)','translate(-9px,5px)','translate(0px,0px)']}},
    notes:      {head:[0,5,7,4,0], arms:[-8,-26], parts:{hand:['translate(0px,0px)','translate(-5px,2px)','translate(-9px,3px)','translate(-4px,6px)','translate(-10px,8px)','translate(0px,0px)'],page:['rotate(0deg)','rotate(-9deg)','rotate(3deg)','rotate(0deg)','59px 42px']}},
    profile:    {head:[0,-2,2,0], arms:[-15,-15], parts:{glint:['scale(.2)','scale(1.2)','scale(.8)','scale(.2)','71px 37px']}},
    settings:   {head:[0,2,-2,0], arms:[-12,-30], parts:{dial:['rotate(0deg)','rotate(45deg)','rotate(90deg)','rotate(90deg)','51px 50px']}},
    correct:    {head:[0,-5,-3,0], arms:[-22,-22], parts:{mark:['scale(.5)','scale(1.2)','scale(1)','scale(.5)','48px 54px']}},
    share:      {head:[0,-3,0,0], arms:[-12,-25], parts:{hand:['translateX(0px)','translateX(5px)','translateX(2px)','translateX(0px)']}}
  };
  const aliases = {boss:'duel',rescue:'correct'};
  let pending = 0, expiry = 0, frame = 0, active = [];
  const paused = () => reduced.matches || document.documentElement.classList.contains('animations-paused');
  function clear() {
    clearTimeout(pending); clearTimeout(expiry);
    cancelAnimationFrame(frame);
    active.forEach(a => a.cancel()); active = [];
    art.replaceChildren(); art.setAttribute('hidden',''); pet.classList.remove('is-feature-playing');
  }
  function play(name,delay = 0) {
    clear();
    name = aliases[name] || name;
    const template = document.getElementById('cosmo-scene-' + name), scene = scenes[name];
    if (!template || !scene || paused() || document.hidden) return;
    pending = setTimeout(() => {
      if (paused() || document.hidden || !pet.getBoundingClientRect().width) return;
      const drawing = template.content.querySelector('svg').cloneNode(true);
      art.replaceChildren(...drawing.childNodes); art.removeAttribute('hidden');
      if (name === 'missions') {
        const track = character.querySelector('.nv-track-surface, .nv-tracks > path:nth-child(2)');
        const wheelColor = track ? getComputedStyle(track).fill : '#87977a';
        if (wheelColor && wheelColor !== 'none') {
          const hands = art.querySelectorAll('[data-cosmo-hand], [data-part="lift-bar"] > path:last-child');
          hands.forEach(hand => hand.style.fill = wheelColor);
          art.querySelectorAll('[data-arm="paint"]').forEach(arm => arm.style.stroke = wheelColor);
        }
      }
      pet.classList.add('is-feature-playing');
      document.dispatchEvent(new CustomEvent('cosmo-feature-start'));
      const duration = 4000, options = {duration,easing:'ease-in-out'};
      const animate = (node,frames,opts = options) => {
        if (node?.animate) active.push(node.animate(frames,opts));
      };
      // Let the eyes lead, the hands follow, and the prop settle before it fades.
      const gesture = (frames,begin,end) => {
        const last = frames.length - 1;
        if (last < 1) return frames;
        return [
          {...frames[0],offset:0},
          ...frames.map((value,i) => ({...value,offset:begin + (end-begin)*i/last})),
          {...frames[last],offset:1}
        ];
      };
      animate(art,[{opacity:0,offset:0},{opacity:1,offset:.10},{opacity:1,offset:.90},{opacity:0,offset:1}],{duration,easing:'linear'});
      const head = character.querySelector('.nv-head');
      animate(head,gesture(scene.head.map(r => ({transform:'rotate(' + r + 'deg)'})),.04,.96));
      const gaze = character.querySelector('.nv-gaze');
      const looks = name === 'study' ? [[0,0],[0,2],[5,2],[-2,2],[0,0]]
        : name === 'calendar' ? [[0,0],[-3,2],[4,2],[-1,2],[0,0]]
        : name === 'appearance' ? [[0,0],[4,0],[5,-1],[3,0],[0,0]]
        : name === 'tasks' ? [[0,0],[-2,2],[-3,3],[-1,2],[0,0]]
        : name === 'notes' ? [[0,0],[1,2],[-2,3],[-3,3],[0,0]]
        : [[0,0],[1,1],[0,2],[1,1],[0,0]];
      animate(gaze,gesture(looks.map(([x,y]) => ({transform:'translate(' + x + 'px,' + y + 'px)'})),.02,.96));
      if (name === 'missions') {
        const bar = art.querySelector('[data-part="lift-bar"]');
        const arms = [...art.querySelectorAll('[data-arm]')];
        const start = performance.now();
        const lift = now => {
          const progress = Math.min(1,(now-start)/duration);
          const height = Math.round(30 * (1-Math.cos(progress * Math.PI * 4)) / 2);
          bar?.setAttribute('transform','translate(0 ' + -height + ')');
          const grip = 44-height;
          const elbow = Math.round(46-height*.35);
          const d = 'M30 41L19 ' + elbow + ' 27 ' + grip + 'M64 41L77 ' + elbow + ' 68 ' + grip;
          arms.forEach(arm => arm.setAttribute('d',d));
          if (progress < 1) frame = requestAnimationFrame(lift);
        };
        frame = requestAnimationFrame(lift);
      }
      for (const [i,selector] of ['.nv-arm-left','.nv-arm-right'].entries()) {
        const angle = scene.arms[i];
        animate(character.querySelector(selector),gesture([0,angle,angle*.85,angle,0].map(r => ({transform:'rotate(' + r + 'deg)'})),.09,.92));
      }
      for (const [part,sequence] of Object.entries(scene.parts)) {
        const node = art.querySelector('[data-part="' + part + '"]');
        if (!node) continue;
        const values = [...sequence], last = values.at(-1);
        if (last.endsWith('px')) { values.pop(); node.style.transformOrigin = last; }
        else node.style.transformOrigin = '48px 52px';
        node.style.transformBox = 'view-box';
        animate(node,gesture(values.map(transform => ({transform})),.15,.88));
      }
      expiry = setTimeout(clear,duration+100);
    },delay);
  }
  const pages = new Set(['chat','calendar','study','missions','duel','sources','profile','career','appearance']);
  document.addEventListener('workspace-page',event => {
    if (event.detail === 'organizer') {
      const notesOpen = document.querySelector('#organizer-notes-tab')?.getAttribute('aria-selected') === 'true';
      play(notesOpen ? 'notes' : 'tasks',1050);
    }
    else if (pages.has(event.detail)) play(event.detail,1050);
    else if (['missionplay','missionpick'].includes(event.detail)) play('missions',1050);
    else clear();
  });
  document.addEventListener('study-section',event => {
    const names = {paths:'paths',reviews:'review',generate:'cards',library:'library'};
    if (names[event.detail] && typeof currentPage !== 'undefined' && currentPage === 'study') play(names[event.detail],250);
  });
  document.addEventListener('organizer-section',event => {
    if (['tasks','notes'].includes(event.detail) && typeof currentPage !== 'undefined' && currentPage === 'organizer') play(event.detail,150);
  });
  document.addEventListener('click',event => {
    const target = event.target.closest('button,a,summary');
    if (!target || pet.contains(target)) return;
    if (target.dataset.mission) { play('missions',1050); return; }
    if (target.dataset.page === 'sources') { play('sources',1050); return; }
    if (target.dataset.studyTab) {
      const names = {paths:'paths',reviews:'review',generate:'cards',library:'library'};
      play(names[target.dataset.studyTab]); return;
    }
    const ids = {'start-exam':'exam','start-home-review':'review','start-review':'review',
      'start-duel':'duel','share-cosmo':'share','workspace-search-trigger':'search',
      'course-sample':'study','daily-mission-start':'missions','ask-study':'study',
      'calendar-quest-check':'calendar','career-pdf':'save','career-download':'save',
      'workspace-search':'search','ai-test':'settings','appearance-motion':'settings',
      'appearance-night':'appearance','appearance-sound':'appearance',
      'career-generate':'career'};
    if (ids[target.id]) {
      play(ids[target.id],['start-exam','start-home-review','daily-mission-start'].includes(target.id) ? 1050 : 0); return;
    }
    if (target.matches('.course-node')) play('study');
    else if (target.matches('.course-lesson .primary')) play('quiz');
    else if (target.matches('.deck-tools button')) play('share');
  });
  document.addEventListener('submit',event => {
    const forms = {'chat-form':'chat','event-form':'calendar','deck-form':'cards',
      'course-form':'study','exam-plan-form':'exam','career-entry-form':'career',
      'student-form':'profile','source-form':'sources','ai-provider-form':'settings',
      'career-profile':'career','career-tag-form':'career'};
    if (forms[event.target.id]) play(forms[event.target.id]);
  });
  document.addEventListener('cosmo-feedback',event => play(event.detail === 'bad' ? 'incorrect' : 'correct'));
  pet.addEventListener('pointerdown',clear);
  document.addEventListener('device-settings-change',() => { if (paused()) clear(); });
  reduced.addEventListener('change',() => { if (paused()) clear(); });
  document.addEventListener('visibilitychange',() => { if (document.hidden) clear(); });
})();
