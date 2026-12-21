// A walkthrough of real workspace actions for a short hackathon presentation.
(() => {
  const dialog = $('#demo-guide'), steps = $('#demo-guide-steps');
  const items = [
    ['1 · The problem','A student has an upcoming exam and needs a plan.','Open exam planning',() => $('#start-exam').click()],
    ['2 · The plan','Choose an exam on the calendar and create a daily study plan.','Open calendar',() => page('calendar')],
    ['3 · Practice','Start a short review. Reveal each answer, rate recall and try teaching Cosmo.','Start study session',() => window.startFocusSession?.()],
    ['4 · Progress','Open the knowledge map to show topic progress and claim an available chest.','Open knowledge map',() => { page('home'); $('#knowledge-map').scrollIntoView({block:'start'}); }],
    ['5 · Share','Show the companion card or share a challenge from a saved deck.','Share Cosmo',() => $('#share-cosmo').click()]
  ];
  items.forEach(([title,description,action,run]) => {
    const row = el('div',undefined,'guide-step');
    row.append(el('strong',tr(title)),el('p',tr(description),'muted'));
    const b = el('button',tr(action),'link'); b.type = 'button';
    b.onclick = () => { dialog.close(); run(); }; row.append(b); steps.append(row);
  });
  $('#demo-guide-open').onclick = () => dialog.showModal();
  $('#demo-guide-close').onclick = () => dialog.close();
})();
