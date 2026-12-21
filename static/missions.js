(() => {
  const sessionArea = $('#mission-session'), picker = $('#mission-pick-list');
  let kind = null, session = null, clock = null, deadline = 0, submitting = false, journalRequest = 0, starting = false;
  const labels = {rescue:'5-minute rescue',memory:'Memory expedition',teach:'Cosmo Tutor',boss:'Boss battle'};

  function renderSummary() {
    if (!state) return;
    const area = $('#training-summary'); area.replaceChildren();
    for (const [label,value] of [['Cards due',state.daily?.due || 0],['Saved decks',state.decks.length],['Topics to revisit',state.weak.length]]) {
      const item = el('div',undefined,'training-stat');
      item.append(el('small',label),el('strong',value)); area.append(item);
    }
    const hasDecks = state.decks.length > 0;
    document.querySelectorAll('[data-mission]').forEach(button => {
      button.disabled = !hasDecks;
      button.title = button.disabled ? tr(hasDecks ? 'No cards due today.' : 'Create a flashcard deck to start your library.') : '';
    });
    if (!hasDecks) {
      const link = el('button','Create a deck →','link'); link.dataset.page = 'study'; area.append(link);
    }
    const hint = $('#duel-deck-hint');
    hint.textContent = hasDecks ? '' : 'Create a flashcard deck to start your library.';
    hint.hidden = hasDecks;
  }

  function library(target, data) {
    target.replaceChildren();
    if (!data.topics.length) target.append(el('p','Create a flashcard deck to start your library.','muted'));
    for (const topic of data.topics) {
      const shelf = el('button',undefined,'knowledge-shelf shelf-button'); shelf.type = 'button';
      shelf.onclick = () => window.openKnowledgeShelf?.(topic.topic);
      const books = el('div',undefined,'knowledge-books');
      books.setAttribute('aria-hidden','true');
      for (let i=0;i<Math.min(topic.cards,24);i++) {
        const book = el('i',undefined,i < topic.reviewed ? 'book-read' : '');
        book.style.setProperty('--book-height',(25 + (i*7 % 14)) + 'px');
        books.append(book);
      }
      const progress = el('small',undefined,'muted');
      progress.append(document.createTextNode(topic.reviewed + ' / ' + topic.cards + ' · '),el('span','Reviewed'));
      shelf.append(books,localizedEl('b',topic.topic),progress);
      target.append(shelf);
    }
  }
  async function loadJournal() {
    const version = ++journalRequest;
    try {
      const data = await api('companion');
      if (version !== journalRequest) return;
      library($('#mission-library'),data);
      const badges = $('#mission-milestones');
      badges.replaceChildren();
      for (const milestone of data.milestones) {
        const badge = () => {
          const item = el('div',undefined,'milestone' + (milestone.earned ? ' earned' : ''));
          const marks = {'First expedition':'✦','Practice explorer':'⚑','Library keeper':'▤','Exam champion':'★','Daily reader':'◷','Revision garden':'♧','Study planner':'▦'};
          item.title = tr(milestone.description);
          item.append(el('span',milestone.earned ? marks[milestone.name] : '◇','milestone-mark'),el('b',milestone.name),el('small',milestone.earned ? 'Unlocked' : 'Locked'),el('small',milestone.description,'milestone-description'));
          return item;
        };
        badges.append(badge());
      }
    } catch (error) { notify(error.message); }
  }
  function stopClock() { clearInterval(clock); clock = null; }
  function reset() { stopClock(); session = null; kind = null; picker.replaceChildren(); sessionArea.replaceChildren(); }
  async function showQuestion(question) {
    if (kind === 'boss') {
      try { await api('companion/missions/' + session.token + '/begin',{index:session.index}); }
      catch (error) { notify(error.message); return; }
    }
    stopClock(); submitting = false;
    sessionArea.replaceChildren();
    const meter = el('div',undefined,'mission-track');
    for (let i=0;i<session.total;i++) meter.append(el('i',undefined,i <= session.index ? 'lit' : ''));
    meter.setAttribute('aria-hidden','true');
    const face = el('div',undefined,'flashcard-face');
    face.append(window.trainingArt(kind === 'boss' ? 'duel' : kind,'flashcard-landscape'));
    face.append(localizedEl('h2',question.question));
    sessionArea.append(el('small',labels[kind] + ' · ' + (session.index+1) + ' / ' + session.total,'muted'),
      el('small',session.mode === 'ai' ? 'AI questions' : 'Practice from saved cards','muted'),meter,face);
    const controls = el('div',undefined,'mission-controls');
    async function submit(answer) {
      if (submitting) return;
      submitting = true; stopClock();
      controls.querySelectorAll('button').forEach(b => b.disabled = true);
      try {
        const result = await api('companion/missions/' + session.token + '/answer',{index:session.index,...answer});
        if (result.retry) {
          submitting = false;
          controls.querySelectorAll('button').forEach(b => b.disabled = false);
          const hint = el('div',undefined,'tutor-hint');
          hint.append(el('b','Try again with a hint'),el('p','Which role do these concepts play in your explanation?'));
          if (result.missing_concepts.length) {
            const list = el('div',undefined,'concept-chips');
            result.missing_concepts.forEach(c => list.append(rawEl('span',c)));
            hint.append(list);
          }
          hint.append(el('small',result.feedback_mode === 'ai' ? 'AI feedback' : 'Offline keyword hints are approximate.'));
          if (result.feedback) hint.append(localizedEl('p',result.feedback));
          const reveal = el('button','Show full explanation','link');
          reveal.onclick = () => submit({reveal:true});
          hint.append(reveal); controls.querySelector('.tutor-hint')?.remove(); controls.append(hint);
          return;
        }
        window.CosmoAudio?.play(result.correct ? 'correct' : 'wrong');
        document.dispatchEvent(new CustomEvent('cosmo-feedback',{detail:result.correct ? 'quiet-good' : 'bad'}));
        session.index++;
        if (result.correct && !result.finished) {
          sessionArea.replaceChildren();
          const token = session.token;
          setTimeout(() => { if (session?.token === token) showQuestion(result.next_question); },450);
          return;
        }
        sessionArea.replaceChildren(el('h2',result.finished ? 'Mission complete' : 'Review this answer'));
        if (!result.correct) sessionArea.append(localizedEl('p',result.reference));
        if (result.feedback) sessionArea.append(result.feedback_mode === 'offline'
          ? el('p',result.feedback,'muted') : localizedEl('p',result.feedback,'muted'));
        if (result.finished) {
          sessionArea.append(el('p','Mission complete · ' + Math.round(result.score*100) + '% · +5 SP','mission-score'));
          const done = el('button','Back to missions','primary'); done.onclick = exitMission; sessionArea.append(done);
          session = null; await refresh(); await loadJournal();
        } else {
          const next = el('button','Continue','primary'); next.onclick = () => showQuestion(result.next_question); sessionArea.append(next);
        }
      } catch (error) {
        notify(error.message); submitting = false;
        controls.querySelectorAll('button').forEach(b => b.disabled = false);
        if (kind === 'boss') startClock(submit);
      }
    }
    function startClock(callback) {
      deadline = Date.now() + 30000;
      const timer = el('small','30 seconds remaining','mission-timer'); sessionArea.prepend(timer);
      clock = setInterval(() => {
        const seconds = Math.max(0,Math.ceil((deadline-Date.now())/1000));
        timer.textContent = seconds + ' seconds remaining';
        if (!seconds) { stopClock(); callback(question.options.length ? {answer:''} : {remembered:false}); }
      },200);
    }
    if (kind === 'teach') {
      const input = el('textarea'); input.maxLength = 4000; input.rows = 5; input.placeholder = tr('Explain it in your own words…');
      const label = el('label','Your explanation'); label.append(input); controls.append(label);
      const send = el('button','Check explanation','primary'); send.onclick = () => {
        if (!input.value.trim()) { input.focus(); return; }
        submit({explanation:input.value});
      }; controls.append(send);
    } else if (question.options.length) {
      for (const option of question.options) {
        const b = localizedEl('button',option,'duel-option'); b.onclick = () => submit({answer:option}); controls.append(b);
      }
    } else {
      const reveal = el('button','Reveal answer','primary');
      reveal.onclick = async () => {
        reveal.disabled = true;
        try {
          const result = await api('companion/missions/' + session.token + '/reveal',{});
          controls.replaceChildren(localizedEl('p',result.reference),el('p','Rate your recall after checking the answer.','muted'));
          for (const [label,remembered] of [['I knew it',true],['I did not know it',false]]) {
            const b = el('button',label,'duel-option'); b.onclick = () => submit({remembered}); controls.append(b);
          }
        } catch (error) { notify(error.message); reveal.disabled = false; }
      }; controls.append(reveal);
    }
    sessionArea.append(controls);
    const cancel = el('button','End mission','link'); cancel.onclick = exitMission; sessionArea.append(cancel);
    if (kind === 'boss') startClock(submit);
  }
  async function start(deckId, cardIndex, topic) {
    if (starting) return;
    starting = true; $('#mission-loading').hidden = false; $('#mission-pick-loading').hidden = false;
    document.querySelectorAll('[data-mission],#mission-pick-list button').forEach(b => b.disabled = true);
    try {
      const result = await api('companion/missions',{kind,deck_id:deckId,card_index:cardIndex,topic,practice_all:kind === 'memory'});
      session = {token:result.token,index:0,total:result.total,mode:result.mode};
      page('missionplay');
      showQuestion(result.questions[0]); sessionArea.scrollIntoView({block:'nearest',behavior:'smooth'});
    } catch (error) { notify(error.message); }
    finally {
      starting = false; $('#mission-loading').hidden = true; $('#mission-pick-loading').hidden = true;
      picker.querySelectorAll('button').forEach(b => b.disabled = false); renderSummary();
    }
  }
  function chooseTopic() {
    picker.replaceChildren();
    const topics = [...new Set((state?.decks || []).map(d => d.topic))].sort();
    function tile(label, description, handler) {
      const b = el('button',undefined,'idea-card topic-choice'); b.type = 'button';
      b.append(localizedEl('strong',label),el('small',description)); b.onclick = handler; picker.append(b);
    }
    if (kind !== 'teach') tile('All topics','Use cards from every topic',() => start());
    if (kind === 'teach') {
      for (const deck of state?.decks || []) tile(deck.topic,'Choose deck',() => start(deck.id));
    } else {
      for (const topic of topics) {
        const n = state.decks.filter(d => d.topic === topic).length;
        tile(topic,n + ' · ' + tr('Saved decks'),() => start(undefined,undefined,topic));
      }
    }
    page('missionpick');
  }
  document.querySelectorAll('[data-mission]').forEach(button => button.onclick = () => {
    if (session && !confirm(tr('End the current mission?'))) return;
    reset(); kind = button.dataset.mission;
    chooseTopic();
  });
  $('#cancel-mission-pick').onclick = () => { reset(); page('missions'); };
  function exitMission() { reset(); page('missions'); }
  $('#leave-mission').onclick = exitMission;
  window.startTutor = (deckId, cardIndex) => {
    reset(); kind = 'teach'; page('missions'); start(deckId,cardIndex);
  };
  document.addEventListener('workspace-state',() => { renderSummary(); loadJournal(); });
  document.addEventListener('language-change',renderSummary);
  document.addEventListener('workspace-page',e => {
    if (e.detail !== 'missionplay' && session) reset();
  });
})();
