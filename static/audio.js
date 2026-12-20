// Short, synthesized sounds for Cosmo and the workspace. No audio files required.
(() => {
  const read = key => { try { return localStorage.getItem(key); } catch (_) { return null; } };
  const save = (key,value) => { try { localStorage.setItem(key,value); } catch (_) {} };
  let enabled = read('cosmo-sound') !== 'off';
  let volume = Number(read('cosmo-volume') ?? 45);
  if (!Number.isFinite(volume)) volume = 45;
  volume = Math.max(0,Math.min(100,volume));
  let context, unlocked = false, lastType = '', lastTime = 0;
  const sounds = {
    click:[[540,.045]],
    navigate:[[420,.045],[600,.055]],
    pet:[[610,.065],[820,.07],[710,.07]],
    curious:[[580,.045],[690,.06]],
    correct:[[523,.07],[659,.07],[784,.13]],
    wrong:[[390,.10],[300,.13],[240,.15]],
    ask:[[480,.075],[580,.075],[760,.13]],
    open:[[620,.045],[740,.055]],
    success:[[523,.07],[659,.07],[784,.08],[1047,.15]],
    secret:[[740,.06],[988,.06],[880,.06],[1175,.16]],
    setting:[[440,.05],[660,.08]]
  };
  function unlock() {
    unlocked = true;
    if (!enabled) return;
    try {
      const Audio = window.AudioContext || window.webkitAudioContext;
      if (!Audio) return;
      context ||= new Audio();
      if (context.state === 'suspended') context.resume().catch(() => {});
    } catch (_) {}
  }
  function play(type = 'click') {
    if (!enabled || !unlocked || document.hidden || !volume) return;
    if (!context) unlock();
    if (!context || context.state === 'closed') return;
    const now = performance.now();
    if (type === lastType && now-lastTime < 70) return;
    lastType = type; lastTime = now;
    const notes = sounds[type] || sounds.click;
    const start = context.currentTime + .008;
    let offset = 0;
    for (const [frequency,duration] of notes) {
      const time = start + offset;
      const oscillator = context.createOscillator(), envelope = context.createGain();
      const filter = context.createBiquadFilter();
      oscillator.type = 'triangle'; oscillator.frequency.setValueAtTime(frequency,time);
      filter.type = 'lowpass'; filter.frequency.value = 1800;
      const level = .065 * volume / 100;
      envelope.gain.setValueAtTime(.0001,time);
      envelope.gain.exponentialRampToValueAtTime(level,time+.012);
      envelope.gain.exponentialRampToValueAtTime(.0001,time+duration);
      oscillator.connect(filter); filter.connect(envelope); envelope.connect(context.destination);
      oscillator.onended = () => { oscillator.disconnect(); filter.disconnect(); envelope.disconnect(); };
      oscillator.start(time); oscillator.stop(time+duration+.01);
      offset += duration + .018;
    }
  }
  const quick = document.querySelector('#quick-sound-toggle');
  const room = document.querySelector('#sound-toggle');
  const slider = document.querySelector('#sound-volume');
  function sync() {
    if (quick) {
      quick.setAttribute('aria-pressed',String(enabled));
      quick.querySelector('span').textContent = enabled ? 'Sound on' : 'Sound off';
      quick.querySelector('use').setAttribute('href',enabled ? '#i-sound' : '#i-mute');
    }
    if (room) room.setAttribute('aria-pressed',String(enabled));
    if (slider) { slider.value = volume; slider.disabled = !enabled; }
    document.dispatchEvent(new CustomEvent('device-settings-change'));
  }
  function toggle() {
    enabled = !enabled; save('cosmo-sound',enabled ? 'on' : 'off');
    if (enabled) { unlock(); play('setting'); }
    sync();
  }
  document.addEventListener('pointerdown',unlock,{passive:true,capture:true});
  document.addEventListener('keydown',unlock,{capture:true});
  quick?.addEventListener('click',toggle);
  room?.addEventListener('click',toggle);
  slider?.addEventListener('input',() => {
    volume = Number(slider.value); save('cosmo-volume',String(volume)); sync();
  });
  slider?.addEventListener('change',() => play('setting'));
  document.addEventListener('click',event => {
    if (!event.isTrusted) return;
    const target = event.target.closest('button,a,summary');
    if (!target || target.disabled || target.closest('#quick-sound-toggle,#sound-toggle,#cosmo-pet')) return;
    const type = target.dataset.sfx || (target.dataset.page ? 'navigate' : target.tagName === 'SUMMARY' ? 'open' : 'click');
    if (type !== 'silent') play(type);
  },true);
  const reduced = window.matchMedia('(prefers-reduced-motion: reduce)');
  document.addEventListener('click',event => {
    if (!event.isTrusted || reduced.matches || document.documentElement.classList.contains('animations-paused')) return;
    const target = event.target.closest('button,a,summary');
    if (!target || target.disabled || target.closest('#cosmo-pet')) return;
    const rect = target.getBoundingClientRect();
    const spark = document.createElement('span');
    spark.className = 'click-spark'; spark.setAttribute('aria-hidden','true');
    spark.style.left = (event.detail ? event.clientX : rect.left + rect.width/2) + 'px';
    spark.style.top = (event.detail ? event.clientY : rect.top + rect.height/2) + 'px';
    document.body.append(spark);
    spark.addEventListener('animationend',() => spark.remove(),{once:true});
    setTimeout(() => spark.remove(),650);
  });
  window.CosmoAudio = {play, isEnabled:() => enabled};
  sync();
})();
