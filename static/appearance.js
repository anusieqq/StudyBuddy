// Workspace appearance is stored in SQLite alongside the student profile.
(() => {
  const controls = $('#appearance-controls');
  if (!controls) return;
  const palettes = [['classic','Classic'],['ocean','Ocean'],['lavender','Lavender'],['peach','Peach'],['forest','Forest']];
  const backgrounds = [['plain','Plain'],['botanical','Botanical'],['stars','Constellations'],['dunes','Desert dunes'],['grid','Drafting grid'],['custom','Your image']];
  const accents = {classic:'#d88b60',ocean:'#80b5c3',lavender:'#b2a1ce',peach:'#d99b76',forest:'#91ad72'};
  let current = null, pending = false;
  const paletteArea = $('#palette-options'), backgroundArea = $('#background-options');
  function syncDevices() {
    const night = $('#night-toggle').getAttribute('aria-pressed') === 'true';
    const sound = $('#sound-toggle').getAttribute('aria-pressed') === 'true';
    const paused = $('#motion-toggle').getAttribute('aria-pressed') === 'true';
    $('#appearance-night').setAttribute('aria-pressed',String(night));
    $('#appearance-sound').setAttribute('aria-pressed',String(sound));
    $('#appearance-motion').setAttribute('aria-pressed',String(!paused));
    $('#appearance-volume').value = $('#sound-volume').value;
    $('#appearance-volume').disabled = !sound;
  }
  $('#appearance-night').onclick = () => $('#night-toggle').click();
  $('#appearance-sound').onclick = () => $('#sound-toggle').click();
  $('#appearance-motion').onclick = () => $('#motion-toggle').click();
  for (const event of ['input','change']) $('#appearance-volume').addEventListener(event,e => {
    const slider = $('#sound-volume'); slider.value = e.target.value;
    slider.dispatchEvent(new Event(event,{bubbles:true}));
  });
  document.addEventListener('device-settings-change',syncDevices);
  syncDevices();
  function makeOption(value,label,kind) {
    const button = el('button',undefined,'appearance-option');
    button.type = 'button'; button.dataset[kind] = value;
    const preview = el('span',undefined,kind === 'palette' ? 'palette-preview' : 'background-preview');
    preview.dataset[kind === 'palette' ? 'palette' : 'background'] = value;
    preview.setAttribute('aria-hidden','true');
    if (kind === 'palette') {
      preview.append(el('i'),el('i'),el('i'));
    }
    button.append(preview,el('span',label),el('b',undefined,'appearance-check'));
    button.onclick = () => {
      if (!current || pending) return;
      const next = {...current,[kind === 'palette' ? 'theme' : 'background']:value};
      save(next);
    };
    return button;
  }
  for (const [value,label] of palettes) paletteArea.append(makeOption(value,label,'palette'));
  for (const [value,label] of backgrounds) backgroundArea.append(makeOption(value,label,'background'));
  function apply(settings) {
    if (!settings) return;
    const root = document.documentElement;
    root.dataset.theme = settings.theme;
    root.dataset.background = settings.background;
    root.style.setProperty('--custom-background',"url('/api/appearance/image?v=" + Number(settings.image_version) + "')");
    $('#custom-accent').checked = !!settings.accent;
    $('#accent-color').disabled = !settings.accent;
    $('#accent-color').value = settings.accent || accents[settings.theme];
    applyAccent(settings.accent);
    for (const button of paletteArea.querySelectorAll('button')) {
      button.setAttribute('aria-pressed',String(button.dataset.palette === settings.theme));
    }
    for (const button of backgroundArea.querySelectorAll('button')) {
      const custom = button.dataset.background === 'custom';
      button.disabled = custom && !settings.has_image;
      button.setAttribute('aria-pressed',String(button.dataset.background === settings.background));
      if (custom) button.querySelector('.background-preview').style.backgroundImage = settings.has_image ? 'var(--custom-background)' : '';
    }
    $('#remove-background').classList.toggle('hidden',!settings.has_image);
  }
  function applyAccent(color) {
    const root = document.documentElement;
    if (!color) {
      root.removeAttribute('data-custom-accent');
      root.style.removeProperty('--user-accent'); root.style.removeProperty('--user-accent-ink');
      return;
    }
    const rgb = [1,3,5].map(i => parseInt(color.slice(i,i+2),16));
    const brightness = (rgb[0]*299 + rgb[1]*587 + rgb[2]*114)/1000;
    root.dataset.customAccent = 'true';
    root.style.setProperty('--user-accent',color);
    root.style.setProperty('--user-accent-ink',brightness > 145 ? '#202920' : '#ffffff');
  }
  function receive(settings) { current = settings; if (state) state.appearance = settings; apply(settings); }
  async function save(next) {
    const previous = current;
    pending = true; controls.disabled = true; apply(next);
    try {
      receive(await api('appearance',{theme:next.theme,background:next.background,accent:next.accent || null}));
      $('#appearance-status').textContent = 'Appearance saved.';
      notify('Appearance saved.','success');
    } catch (err) {
      apply(previous); $('#appearance-status').textContent = err.message; notify(err.message);
    } finally { pending = false; controls.disabled = false; }
  }
  document.addEventListener('workspace-state',() => {
    if (!pending && state?.appearance) receive(state.appearance);
  });
  if (state?.appearance) receive(state.appearance);
  $('#reset-appearance').onclick = () => {
    if (current && !pending) save({...current,theme:'classic',background:'plain',accent:null});
  };
  $('#custom-accent').onchange = e => {
    if (current && !pending) save({...current,accent:e.target.checked ? $('#accent-color').value : null});
  };
  $('#accent-color').oninput = e => applyAccent(e.target.value);
  $('#accent-color').onchange = e => {
    if (current && !pending) save({...current,accent:e.target.value});
  };
  $('#background-upload').onsubmit = async e => {
    e.preventDefault();
    const form = e.currentTarget, files = Array.from(form.elements.image.files);
    if (!files.length || pending) return;
    pending = true; controls.disabled = true;
    try {
      await uploadMedia('background',1,files); form.reset();
      pending = false; await refresh();
      $('#appearance-status').textContent = 'Background uploaded.'; notify('Background uploaded.','success');
    } catch (err) { $('#appearance-status').textContent = err.message; notify(err.message); }
    finally { pending = false; controls.disabled = false; }
  };
  $('#remove-background').onclick = async () => {
    if (pending || !confirm(tr('Remove your uploaded background?'))) return;
    pending = true; controls.disabled = true;
    try {
      const response = await fetch('/api/appearance/image',{method:'DELETE'}), result = await response.json();
      if (!response.ok) throw new Error(result.error || 'Could not remove background.');
      receive(result); $('#appearance-status').textContent = 'Background removed.';
    } catch (err) { notify(err.message); }
    finally { pending = false; controls.disabled = false; }
  };
})();
