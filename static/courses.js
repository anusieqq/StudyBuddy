// Saved visual learning paths. Lesson content is always inserted as text.
(() => {
  const form = $('#course-form'), list = $('#course-list'), view = $('#course-view');
  if (!form) return;
  let current = null, selected = null, testing = null, busy = false, mapObserver = null, lastRequest = null;
  const svgNS = 'http://www.w3.org/2000/svg';
  const glyphs = [
    'M5 6h6l2 2 2-2h6v13h-6l-2 2-2-2H5z M13 8v11',
    'M13 3l8 5v9l-8 5-8-5V8z M5 8l8 5 8-5 M13 13v9',
    'M13 3l2 7 7 3-7 2-2 7-3-7-7-2 7-3z',
    'M5 21V5 M5 5h14l-3 5 3 5H5',
    'M13 3a10 10 0 1 0 0 20 10 10 0 0 0 0-20z M8 13l3 3 7-8'
  ];
  function glyph(index) {
    const svg = document.createElementNS(svgNS,'svg'), path = document.createElementNS(svgNS,'path');
    svg.setAttribute('viewBox','0 0 26 26'); svg.setAttribute('aria-hidden','true');
    path.setAttribute('d',glyphs[index % glyphs.length]); svg.append(path); return svg;
  }
  function pathCover(c) {
    const cover = el('div',undefined,'path-cover');
    const svg = document.createElementNS(svgNS,'svg'); svg.setAttribute('viewBox','0 0 180 56'); svg.setAttribute('aria-hidden','true');
    const count = Math.min(7,Math.max(1,c.module_count || 1));
    const points = Array.from({length:count},(_,i) => 18 + (i+1)*144/(count+1));
    const lines = document.createElementNS(svgNS,'path');
    lines.setAttribute('d',points.map((x,i) => 'M90 10 V20 H' + x + ' V' + (i % 2 ? 40 : 35)).join(' '));
    svg.append(lines);
    [90,...points].forEach((x,i) => {
      const circle = document.createElementNS(svgNS,'circle');
      circle.setAttribute('cx',x); circle.setAttribute('cy',i ? ((i-1)%2 ? 40 : 35) : 10);
      circle.setAttribute('r',i ? 4 : 6); svg.append(circle);
    });
    cover.append(svg); return cover;
  }
  function connectBranch(branch) {
    const svg = branch.querySelector('.skill-lines'), hub = branch.querySelector('.skill-hub');
    const bounds = branch.getBoundingClientRect(), h = hub.getBoundingClientRect();
    if (!bounds.width) return;
    svg.setAttribute('viewBox','0 0 ' + bounds.width + ' ' + bounds.height);
    svg.replaceChildren();
    const add = d => {
      const path = document.createElementNS(svgNS,'path'); path.setAttribute('d',d); svg.append(path);
    };
    const hubY = h.top - bounds.top + h.height / 2, rail = 10;
    const nodes = [...branch.querySelectorAll('.course-node')];
    if (!nodes.length) return;
    const last = nodes[nodes.length-1].getBoundingClientRect();
    add('M ' + (h.left-bounds.left) + ' ' + hubY + ' H ' + rail + ' V ' + (last.top-bounds.top-8));
    nodes.forEach(node => {
      const r = node.getBoundingClientRect(), x = r.left-bounds.left+r.width/2, y = r.top-bounds.top;
      add('M ' + rail + ' ' + (y-8) + ' H ' + x + ' V ' + y);
    });
  }
  function showLesson(id) {
    testing = null; selected = id; render();
    const article = view.querySelector('.course-lesson');
    article?.focus({preventScroll:true}); article?.scrollIntoView({behavior:'smooth',block:'start'});
  }
  const lang = () => document.documentElement.lang === 'pl' ? 'pl' : 'en';
  const action = (label, cls, handler) => {
    const b = el('button',label,cls); b.type = 'button'; b.onclick = handler; return b;
  };
  const fail = err => notify(err.message);
  const progress = value => {
    const wrap = el('div',undefined,'course-progress');
    const bar = el('progress'); bar.max = 100; bar.value = value;
    bar.setAttribute('aria-label','Learning path progress');
    wrap.append(bar,rawEl('b',value + '%')); return wrap;
  };
  async function loadList() {
    const data = await api('courses');
    list.replaceChildren();
    if (!data.courses.length) list.append(el('p','No saved paths yet. Create one or explore the sample.','muted'));
    for (const c of data.courses) {
      const b = action('', 'course-tile', async () => {
        try { current = await api('courses/' + c.id); selected = null; testing = null; render(); } catch (e) { fail(e); }
      });
      b.dataset.courseId = c.id;
      b.classList.toggle('selected',current?.id === c.id);
      b.append(pathCover(c),localizedEl('strong',c.topic),el('span',c.level,'course-level'),progress(c.progress));
      list.append(b);
    }
  }
  async function create(data) {
    if (busy) return;
    busy = true;
    lastRequest = data; $('#course-demo-fallback').hidden = true;
    form.querySelector('[type=submit]').disabled = true; $('#course-sample').disabled = true;
    const status = $('#course-status'); status.textContent = 'Generating learning path...';
    try {
      current = await api('courses',data); selected = null; testing = null;
      $('#course-create').open = false; form.reset(); render(); await loadList();
      view.scrollIntoView({behavior:'smooth',block:'start'});
      status.textContent = 'Learning path saved.';
    } catch (e) {
      status.textContent = e.message;
      if (e.code === 'generation_failed') $('#course-demo-fallback').hidden = false;
      fail(e);
    }
    finally { busy = false; form.querySelector('[type=submit]').disabled = false; $('#course-sample').disabled = false; }
  }
  form.addEventListener('submit',e => {
    e.preventDefault();
    const f = new FormData(form);
    create({topic:f.get('topic'),level:f.get('level'),scope:f.get('scope'),language:lang(),
      links:String(f.get('links') || '').split(/\r?\n/).map(x => x.trim()).filter(Boolean)});
  });
  $('#course-sample').onclick = () => create({topic:lang() === 'pl' ? 'Fotosynteza' : 'Photosynthesis',level:'Basic',language:lang()});
  $('#course-demo-fallback').onclick = () => { if (lastRequest) create({...lastRequest,demo:true}); };
  async function update(data, lesson) {
    const result = await api('courses/' + current.id + '/lessons/' + lesson.id,data);
    current = result.course; selected = lesson.id; render(result.result); loadList().catch(fail);
    refresh().catch(fail);
  }
  async function cards(lesson) {
    try {
      const path = 'courses/' + current.id + (lesson ? '/lessons/' + lesson.id : '') + '/cards';
      const result = await api(path,{});
      displayCards(await api('decks/' + result.deck_id));
      await refresh(); $('#cards').scrollIntoView({behavior:'smooth',block:'start'});
      notify('Flashcards ready.','success');
    } catch (e) { fail(e); }
  }
  function render(result = null) {
    if (!current) return;
    view.hidden = false;
    const lessons = current.modules.flatMap(m => m.lessons);
    const lesson = lessons.find(l => l.id === selected) || lessons[0];
    if (!lesson) return;
    selected = lesson.id;
    const inTest = testing === lesson.id;
    $('#course-studio').classList.toggle('is-testing',inTest);
    const header = el('div',undefined,'course-view-head');
    const title = el('div'); title.append(el('div','Learning path','hero-label'),localizedEl('h2',current.topic));
    const modes = {ai:'AI generated',source:'Source-based outline',demo:'Demo outline'};
    title.append(el('span',modes[current.mode] || 'Demo outline','course-mode'));
    header.append(title,progress(current.progress));
    if (mapObserver) mapObserver.disconnect();
    const grid = el('div',undefined,'course-grid'), tree = el('nav',undefined,'course-tree');
    tree.setAttribute('aria-label','Lesson tree');
    tree.append(el('h3','Skill tree'));
    tree.append(el('p','Progress includes reading and passing each quiz at 70%.','course-help'));
    const legend = el('div',undefined,'skill-legend');
    [['Available','available'],['In progress','partial'],['Completed','complete']].forEach(([label,cls]) => {
      const item = el('span',label,'skill-key ' + cls); legend.append(item);
    });
    tree.append(legend);
    current.modules.forEach((m,i) => {
      const branch = el('section',undefined,'skill-branch');
      const lines = document.createElementNS(svgNS,'svg');
      lines.setAttribute('class','skill-lines'); lines.setAttribute('aria-hidden','true');
      const hub = el('div',undefined,'skill-hub');
      hub.append(rawEl('b',String(i+1).padStart(2,'0'),'skill-tier'),localizedEl('strong',m.title));
      const nodes = el('div',undefined,'skill-nodes');
      branch.append(lines,hub,nodes);
      m.lessons.forEach(l => {
        const done = Number(Boolean(l.read)) + Number(l.score !== null && l.score >= .7);
        const b = action('', 'course-node',() => showLesson(l.id));
        b.dataset.done = done;
        b.classList.toggle('active',l.id === selected);
        if (l.id === selected) b.setAttribute('aria-current','step');
        const medal = el('span',undefined,'skill-medal'); medal.append(glyph(done === 2 ? 4 : i + m.lessons.indexOf(l)));
        const percentage = l.quiz.length ? done * 50 : (l.read ? 100 : 0);
        b.append(medal,localizedEl('span',l.title),rawEl('small',percentage + '%'));
        nodes.append(b);
      });
      tree.append(branch);
    });
    const article = el('article',undefined,'course-lesson'); article.tabIndex = -1;
    if (!inTest) article.append(action('Back to skill tree','link skill-back',() => tree.scrollIntoView({behavior:'smooth',block:'start'})));
    article.append(el('div',inTest ? 'Lesson quiz' : 'Lesson','hero-label'),localizedEl('h3',lesson.title));
    if (!inTest) {
    const body = el('div',undefined,'course-body');
    lesson.body.split(/\n+/).filter(Boolean).forEach(p => body.append(localizedEl('p',p)));
    article.append(body);
    const tools = el('div',undefined,'course-actions');
    const read = action(lesson.quiz.length ? 'Continue to test' : (lesson.read ? 'Reading completed' : 'Mark as read'),'primary',async () => {
      read.disabled = true;
      try {
        if (lesson.quiz.length) testing = lesson.id;
        if (!lesson.read) await update({read:true},lesson);
        else render();
        if (lesson.quiz.length) {
          const test = view.querySelector('.course-lesson');
          test?.focus({preventScroll:true}); test?.scrollIntoView({behavior:'smooth',block:'start'});
        }
      } catch (e) { testing = null; read.disabled = false; fail(e); }
    });
    read.disabled = Boolean(lesson.read && !lesson.quiz.length);
    tools.append(read);
    if (lesson.quiz.length) tools.append(action('Create lesson flashcards','link',() => cards(lesson)));
    article.append(tools);
    if (lesson.quiz.length) article.append(el('p','Read the lesson, then continue to the test.','course-help'));
    else article.append(el('p','This is a study outline. Add sources or use AI to generate a graded quiz.','course-help'));
    } else {
      article.append(el('p','Lesson text is hidden during the test.','course-help'));
    }
    if (result) {
      const box = el('div',undefined,'course-result');
      box.append(el('strong','Quiz result'),rawEl('p',Math.round(result.score * 100) + '%'));
      box.append(el('p',result.score >= .7 ? 'Lesson completed!' : 'Review the lesson and try again.'));
      result.solutions.forEach(s => {
        const row = el('div',undefined,'course-solution');
        row.append(el('strong',s.correct ? 'Correct' : 'Review this answer'),localizedEl('p',s.answer + ' — ' + s.explanation));
        box.append(row);
      });
      box.append(action('Try again','link',() => render())); article.append(box);
      if (result.score >= .7) {
        const nextLesson = lessons.find(l => l.id !== lesson.id && (!l.read || (l.quiz.length && (l.score === null || l.score < .7))));
        if (nextLesson) box.append(action('Next unfinished lesson','primary',() => showLesson(nextLesson.id)));
      }
    } else if (inTest && lesson.quiz.length) {
      const quiz = el('form',undefined,'course-quiz');
      lesson.quiz.forEach((q,i) => {
        const field = el('fieldset'); field.append(localizedEl('legend',(i+1) + '. ' + q.question));
        q.options.forEach((opt,n) => {
          const label = el('label'), radio = el('input');
          radio.type = 'radio'; radio.name = 'q' + i; radio.value = n; radio.required = true;
          label.append(radio,localizedEl('span',opt)); field.append(label);
        });
        quiz.append(field);
      });
      const submit = el('button','Check answers','primary'); submit.type = 'submit'; quiz.append(submit);
      quiz.onsubmit = async e => {
        e.preventDefault(); submit.disabled = true;
        const f = new FormData(quiz);
        try { await update({answers:lesson.quiz.map((_,i) => Number(f.get('q' + i)))},lesson); }
        catch (err) { submit.disabled = false; fail(err); }
      };
      article.append(quiz);
    }
    if (!inTest) grid.append(tree);
    grid.append(article);
    const foot = el('div',undefined,'course-actions');
    const next = lessons.find(l => l.id !== lesson.id && (!l.read || (l.quiz.length && (l.score === null || l.score < .7))));
    if (next) foot.append(action('Next unfinished lesson','link',() => showLesson(next.id)));
    if (lessons.some(l => l.quiz.length)) foot.append(action('Create path flashcards','link',() => cards(null)));
    foot.append(action('Delete path','link',async () => {
      if (!confirm(tr('Delete this learning path?'))) return;
      try { await removeResource('courses/' + current.id); current = null; view.hidden = true; view.replaceChildren(); await loadList(); }
      catch (e) { fail(e); }
    }));
    const sources = el('div',undefined,'course-sources');
    if (current.sources.length) {
      sources.append(el('h3','Source links'));
      current.sources.forEach(s => { const a = rawEl('a',s.title); a.href = s.url; a.target = '_blank'; a.rel = 'noopener noreferrer'; sources.append(a); });
    }
    if (inTest) {
      const exit = action('Return to lesson','link',() => {
        if (!result && !confirm(tr('End this test and return to the lesson?'))) return;
        showLesson(lesson.id);
      });
      view.replaceChildren(header,grid,exit);
    } else view.replaceChildren(header,grid,foot,sources);
    if (!inTest) {
      const redraw = () => tree.querySelectorAll('.skill-branch').forEach(connectBranch);
      requestAnimationFrame(redraw);
      if ('ResizeObserver' in window) { mapObserver = new ResizeObserver(redraw); mapObserver.observe(tree); }
    }
    list.querySelectorAll('.course-tile').forEach(b => b.classList.toggle('selected',Number(b.dataset.courseId) === current.id));
  }
  loadList().catch(fail);
})();
