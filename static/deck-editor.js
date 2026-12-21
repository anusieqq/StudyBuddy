// Review generated cards before committing them. Saved decks can be edited too.
(() => {
  const area = $('#deck-editor');
  window.openDeckEditor = (deck, existing) => {
    window.openStudySection?.('generate');
    area.hidden = false; area.replaceChildren();
    const panel = el('div',undefined,'deck-editor-panel');
    panel.append(el('div',existing ? 'Edit deck' : 'Review your draft','hero-label'),
      el('h2','Check the cards before saving'),el('p','Edit questions and answers, remove cards or add your own.','muted'));
    if (deck.mode) panel.append(el('small',deck.mode === 'ai' ? 'AI generated' : 'Offline generation'));
    if (existing) panel.append(el('p','Unchanged cards keep their review history. Edited cards start a new schedule.','muted'));
    const topic = el('input'); topic.value = deck.topic; topic.maxLength = 120;
    const label = el('label','Topic'); label.append(topic); panel.append(label);
    const list = el('div',undefined,'draft-cards'); panel.append(list);
    function add(card = {question:'',answer:''}) {
      const row = el('div',undefined,'draft-card'), q = el('textarea'), a = el('textarea');
      q.value = card.question; a.value = card.answer; q.rows = 2; a.rows = 3;
      q.maxLength = 2000; a.maxLength = 5000;
      const qLabel = el('label','Question'), aLabel = el('label','Answer');
      qLabel.append(q); aLabel.append(a);
      const remove = el('button','Remove card','link'); remove.type = 'button'; remove.onclick = () => row.remove();
      row.append(qLabel,aLabel,remove); list.append(row);
    }
    deck.cards.forEach(add);
    const actions = el('div',undefined,'deck-tools');
    const more = el('button','Add card','link'); more.type = 'button'; more.onclick = () => add();
    const save = el('button','Save deck','primary'); save.type = 'button';
    const cancel = el('button','Cancel','link'); cancel.type = 'button'; cancel.onclick = () => {
      area.hidden = true; area.replaceChildren();
      if (existing) window.openStudySection?.('library');
    };
    save.onclick = async () => {
      const cards = [...list.children].map(row => {
        const [q,a] = row.querySelectorAll('textarea'); return {question:q.value.trim(),answer:a.value.trim()};
      });
      if (!topic.value.trim() || !cards.length || cards.some(c => !c.question || !c.answer)) {
        notify('Enter a topic and complete every card.'); return;
      }
      save.disabled = true;
      try {
        const result = await api(existing ? 'decks/' + deck.id + '/edit' : 'decks/save',
          {topic:topic.value,difficulty:deck.difficulty,origin:deck.origin,mode:deck.mode,cards});
        area.hidden = true; area.replaceChildren();
        displayCards({...deck,...result,reviewed:false}); await refresh(); notify('Deck saved.','success');
      } catch (error) { notify(error.message); save.disabled = false; }
    };
    actions.append(more,save,cancel); panel.append(actions); area.append(panel);
    area.scrollIntoView({block:'start',behavior:'smooth'}); topic.focus({preventScroll:true});
  };
  bindForm('#deck-import', async form => {
    const deck = await api('decks/import',new FormData(form));
    form.reset(); displayCards(deck); await refresh(); notify('Shared deck imported.','success');
  });

  window.openGroupPractice = deck => {
    const dialog = el('dialog',undefined,'group-dialog'); document.body.append(dialog);
    let scores = [], index = 0, participants = 2;
    function close() { dialog.close(); dialog.remove(); }
    dialog.addEventListener('cancel',e => { e.preventDefault(); close(); });
    function setup() {
      dialog.replaceChildren(el('div','Practice studio','hero-label'),el('h2','Group practice'),
        el('p','Take turns with one device. Each participant answers the next card.','muted'));
      const label = el('label','Participants'), select = el('select');
      for (let n=2;n<=6;n++) { const option = el('option',n); option.value = n; select.append(option); }
      label.append(select);
      const start = el('button','Start group practice','primary'), cancel = el('button','Close','link');
      start.onclick = () => { participants = Number(select.value); scores = Array(participants).fill(0); index = 0; question(); };
      cancel.onclick = close; dialog.append(label,start,cancel);
    }
    function question() {
      if (index >= deck.cards.length) { finish(); return; }
      const card = deck.cards[index], participant = index % participants;
      dialog.replaceChildren(el('small', (index+1) + ' / ' + deck.cards.length),
        el('h2','Participant ' + (participant+1)),rawEl('p',card.question));
      const reveal = el('button','Reveal answer','primary'); dialog.append(reveal);
      reveal.onclick = () => {
        reveal.remove(); dialog.append(rawEl('p',card.answer));
        for (const [label,correct] of [['I knew it',true],['Needs practice',false]]) {
          const button = el('button',label,'duel-option');
          button.onclick = () => { if (correct) scores[participant]++; index++; question(); };
          dialog.append(button);
        }
      };
    }
    function finish() {
      dialog.replaceChildren(el('h2','Group practice complete'));
      scores.forEach((score,i) => {
        const attempts = Math.floor((deck.cards.length + participants - 1 - i)/participants);
        dialog.append(el('p','Participant ' + (i+1) + ' · ' + score + ' / ' + attempts,'item'));
      });
      const save = el('button','Save group result','primary'), done = el('button','Close','link');
      save.onclick = async () => {
        save.disabled = true;
        try { await api('decks/' + deck.id + '/group-practice',{scores}); notify('Group result saved.'); close(); }
        catch (error) { notify(error.message); save.disabled = false; }
      };
      done.onclick = close; dialog.append(save,done);
    }
    setup(); dialog.showModal();
  };
})();
