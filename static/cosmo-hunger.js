// The daily meter reflects completed study activities saved by the server.
(() => {
  const pet = document.querySelector('#cosmo-pet');
  const dock = document.querySelector('.cosmo-dock');
  const example = document.querySelector('[data-hunger]');
  if (!pet || !example) return;
  if (dock) {
    const mini = example.cloneNode(true);
    mini.classList.add('hunger-compact');
    dock.append(mini);
  }
  const hearts = document.createElement('span');
  hearts.className = 'cosmo-hunger-hearts';
  hearts.setAttribute('aria-hidden','true');
  pet.append(hearts);
  const reduced = window.matchMedia('(prefers-reduced-motion: reduce)');
  let last = null, timer;
  const messages = [
    'Cosmo is a little sad. Complete a study activity today.',
    'Cosmo is happy you studied today!',
    'Cosmo is getting excited!',
    'Cosmo is delighted! Daily hunger satisfied.'
  ];
  function burst() {
    if (last !== 3 || document.hidden || reduced.matches ||
        document.documentElement.classList.contains('animations-paused')) return;
    const rect = pet.getBoundingClientRect();
    if (!rect.width || rect.bottom < 0 || rect.top > innerHeight) return;
    for (let i = 0; i < 3; i++) {
      const heart = document.createElement('i');
      heart.textContent = '♥';
      heart.style.setProperty('--heart-i',String(i));
      hearts.append(heart);
      setTimeout(() => heart.remove(),2600 + i * 250);
    }
  }
  function schedule() {
    clearTimeout(timer);
    if (last !== 3) return;
    timer = setTimeout(() => { burst(); schedule(); },35000 + Math.random() * 25000);
  }
  function render() {
    if (!state?.hunger) return;
    const count = Math.max(0,Math.min(3,state.hunger.segments));
    pet.dataset.hungerLevel = String(count);
    for (const widget of document.querySelectorAll('[data-hunger]')) {
      widget.querySelector('[data-hunger-count]').textContent = count + ' / 3';
      const mood = widget.querySelector('[data-hunger-mood]');
      const text = window.tr?.(messages[count]) || messages[count];
      if (mood.textContent !== text) mood.textContent = text;
      const meter = widget.querySelector('[role="progressbar"]');
      meter.setAttribute('aria-valuenow',String(count));
      meter.querySelectorAll('i').forEach((segment,index) => segment.classList.toggle('filled',index < count));
    }
    pet.classList.toggle('is-hungry',count === 0);
    pet.classList.toggle('is-satisfied',count === 3);
    if (count !== last) {
      last = count;
      if (count === 3) burst();
      schedule();
    }
  }
  document.addEventListener('workspace-state',render);
  document.addEventListener('language-change',render);
  setInterval(() => {
    if (state?.hunger && state.hunger.day !== localDay(new Date())) refresh().catch(() => {});
  },60000);
  document.addEventListener('visibilitychange',() => {
    if (!document.hidden && state?.hunger && state.hunger.day !== localDay(new Date())) refresh().catch(() => {});
  });
  render();
})();
