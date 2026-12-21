// A short, guided review using the same scheduling and tutor endpoints as Study studio.
(() => {
  const dialog = $('#focus-dialog'), content = $('#focus-content'), status = $('#focus-status');
  const progress = $('#focus-progress');
  let session = null, version = 0;
  const label = (tag,text,cls) => el(tag,tr(text),cls);
  const button = (text,cls,fn) => {
    const b = label('button',text,cls); b.type = 'button'; b.onclick = fn; return b;
  };
  function close() { dialog.close(); }
  dialog.addEventListener('close',() => { version++; session = null; });
  $('#focus-close').onclick = close;
  function empty() {
    status.textContent = tr('No cards yet');
    content.replaceChildren(label('p','Create flashcards from your notes to start a session.'));
    content.append(button('Make flashcards','primary',() => { close(); window.openStudySection?.('generate'); }));
  }
  async function start(topic = '', together = false) {
    const current = ++version;
    session = null; progress.value = 0; content.replaceChildren();
    status.textContent = tr('Preparing your session...');
    if (!dialog.open) dialog.showModal();
    try {
      let result = await api(topic ? 'reviews/topic?topic=' + encodeURIComponent(topic) : 'reviews/due');
      let practice = Boolean(topic);
      if (!topic && result.cards.length) {
        try {
          const insight = await api('insights');
          const priority = insight.tutor_due || [];
          const rank = card => {
            const index = priority.findIndex(p => p.deck_id === card.deck_id && p.card_index === card.index);
            return index < 0 ? priority.length : index;
          };
          result.cards.sort((a,b) => rank(a)-rank(b));
        } catch (_) { /* Due cards remain usable without recommendations. */ }
      }
      if (!topic && !result.cards.length && state?.decks.length) {
        topic = state.decks[0].topic;
        result = await api('reviews/topic?topic=' + encodeURIComponent(topic)); practice = true;
      }
      if (current !== version || !dialog.open) return;
      if (!result.cards.length) { empty(); return; }
      session = {cards:result.cards.slice(0,3),index:0,known:0,missed:[],partnerKnown:0,together,practice,
        id:globalThis.crypto?.randomUUID?.() || String(Date.now())};
      if (together) showPairCard(); else showCard();
    } catch (e) {
      if (current === version) {
        status.textContent = e.message;
        content.replaceChildren(button('Retry','secondary',() => start(topic,together)));
      }
    }
  }
  function showPairCard() {
    const s = session, card = s.cards[s.index];
    progress.max = s.cards.length; progress.value = s.index;
    status.textContent = tr('Shared session') + ' · ' + (s.index+1) + ' / ' + s.cards.length;
    content.replaceChildren(rawEl('small',card.topic + ' · ' + window.materialLabel(card)),
      localizedEl('h3',card.question));
    content.append(label('p','Take turns answering aloud before revealing the answer.'),
      button('Reveal answer','primary',() => {
        content.append(localizedEl('p',card.answer,'focus-answer'));
        const reveal = content.querySelector('button'); reveal.remove();
        const rate = (person,done) => {
          const row = el('div',undefined,'course-actions'); row.append(label('strong',person));
          for (const [rating,text] of [['again','I did not know it'],['good','I knew it']]) {
            row.append(button(text,'duel-option',async () => {
              row.querySelectorAll('button').forEach(b => b.disabled = true);
              try { await done(rating); }
              catch (e) { notify(e.message); row.querySelectorAll('button').forEach(b => b.disabled = false); }
            }));
          }
          content.append(row);
        };
        rate('Your recall',async rating => {
          await api('reviews/' + card.deck_id + '/' + card.index,{rating,practice:s.practice,review_session:s.id});
          if (session !== s) return;
          if (rating === 'good') s.known++;
          content.querySelectorAll('.course-actions').forEach(n => n.remove());
          rate('Friend’s recall',async partnerRating => {
            if (partnerRating === 'good') s.partnerKnown++;
            s.index++; progress.value = s.index;
            content.replaceChildren(button('Continue','primary',() => {
              if (s.index < s.cards.length) showPairCard();
              else {
                status.textContent = tr('Session complete');
                content.replaceChildren(rawEl('p',tr('Your recall') + ': ' + s.known + ' / ' + s.cards.length),
                  rawEl('p',tr('Friend’s recall') + ': ' + s.partnerKnown + ' / ' + s.cards.length),
                  button('Close','primary',close));
                summarize(s);
                refresh().catch(() => {});
              }
            }));
          });
        });
      }));
  }
  function showCard() {
    const s = session, card = s.cards[s.index];
    progress.max = s.cards.length + 1; progress.value = s.index;
    status.textContent = tr('Recall') + ' · ' + (s.index+1) + ' / ' + s.cards.length;
    const origin = window.materialLabel(card);
    content.replaceChildren(rawEl('small',card.topic + ' · ' + origin),localizedEl('h3',card.question));
    const reveal = button('Reveal answer','primary',() => {
      reveal.remove(); content.append(localizedEl('p',card.answer,'focus-answer'));
      const actions = el('div',undefined,'course-actions');
      for (const [rating,text] of [['again','I did not know it'],['good','I knew it']]) {
        const b = button(text,'duel-option',async () => {
          actions.querySelectorAll('button').forEach(x => x.disabled = true);
          try {
            await api('reviews/' + card.deck_id + '/' + card.index,{rating,practice:s.practice,review_session:s.id});
            if (session !== s) return;
            if (rating === 'good') s.known++;
            else s.missed.push(card.topic);
            s.index++; progress.value = s.index;
            window.CosmoAudio?.play(rating === 'good' ? 'correct' : 'wrong');
            content.replaceChildren(label('p',rating === 'good' ? 'Nice recall!' : 'You can revisit this card.','focus-answer'));
            let advanced = false;
            const next = () => {
              if (advanced || session !== s || !dialog.open) return;
              advanced = true;
              if (s.index < s.cards.length) showCard(); else teach();
            };
            content.append(button('Continue','primary',next));
            setTimeout(next,1600);
            refresh().catch(() => {});
          } catch (e) { notify(e.message); actions.querySelectorAll('button').forEach(x => x.disabled = false); }
        });
        actions.append(b);
      }
      content.append(actions);
    });
    content.append(reveal);
  }
  async function teach() {
    const s = session, card = s.cards[s.cards.length-1];
    status.textContent = tr('Teach Cosmo') + ' · ' + tr('Optional final step');
    content.replaceChildren(localizedEl('h3',card.question));
    const input = el('textarea'); input.rows = 4; input.maxLength = 4000;
    const field = label('label','Explain in your own words'); field.append(input); content.append(field);
    let token = null;
    const feedback = el('div'); feedback.setAttribute('role','status');
    const send = button('Check explanation','primary',async () => {
      if (!input.value.trim()) { input.focus(); return; }
      send.disabled = true;
      try {
        if (!token) {
          const mission = await api('companion/missions',{kind:'teach',deck_id:card.deck_id,card_index:card.index});
          token = mission.token;
        }
        const result = await api('companion/missions/' + token + '/answer',{index:0,explanation:input.value});
        if (result.retry) {
          feedback.replaceChildren(label('p','Try again with a hint'));
          if (result.feedback) feedback.append(localizedEl('p',result.feedback));
          feedback.append(button('Show reference','link',async () => {
            try { await api('companion/missions/' + token + '/answer',{index:0,reveal:true}); finish(s); }
            catch (e) { notify(e.message); }
          }));
        } else finish(s);
      } catch (e) { notify(e.message); }
      finally { send.disabled = false; }
    });
    content.append(send,button('Skip','link',() => finish(s)),feedback);
  }
  function finish(s) {
    if (session !== s) return;
    progress.value = progress.max;
    status.textContent = tr('Session complete');
    content.replaceChildren(label('h3','Great work!'),rawEl('p',tr('Cards recalled') + ': ' + s.known + ' / ' + s.cards.length));
    const art = $('#focus-celebration-art').content.cloneNode(true);
    content.prepend(art);
    const recap = el('div',undefined,'focus-recap');
    const meter = el('progress'); meter.max = s.cards.length; meter.value = s.known;
    meter.setAttribute('aria-label',tr('Cards recalled'));
    recap.append(meter,rawEl('small',tr('Cards to revisit') + ': ' + (s.cards.length - s.known)));
    content.append(recap);
    if (s.missed.length) content.append(button('Practice a topic','primary',() => start(s.missed[0])));
    content.append(button('View knowledge map',s.known < s.cards.length ? 'link' : 'primary',() => {
      close(); page('home'); $('#knowledge-map').scrollIntoView({block:'start',behavior:'smooth'});
    }),button('Close','link',close));
    summarize(s);
    refresh().catch(() => {});
  }
  async function summarize(s) {
    try {
      const {previous} = await api('focus-sessions',{id:s.id,recalled:s.known,total:s.cards.length});
      if (session !== s || !previous) return;
      const now = Math.round(s.known / s.cards.length * 100);
      const before = Math.round(previous.recalled / previous.total * 100);
      content.append(rawEl('small',tr('Self-rated recall') + ' · ' + before + '% → ' + now + '% · ' + tr('Compared with previous session')));
    } catch (_) { /* The review itself has already been saved. */ }
  }
  window.startFocusSession = start;
  $('#focus-start').onclick = () => start();
  $('#focus-together').onclick = () => start('',true);
})();
