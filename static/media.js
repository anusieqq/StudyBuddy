// Shared image galleries. A batch contains at most 20 images.
(() => {
  window.uploadMedia = async (kind, owner, files) => {
    if (!files.length || files.length > 20) throw new Error('Choose between 1 and 20 images.');
    const data = new FormData();
    for (const file of files) {
      if (file.size > 12*1024*1024) throw new Error('Each image must be under 12 MB.');
      data.append('images',file);
    }
    return api('media/' + kind + '/' + owner,data);
  };
  window.mountMediaGallery = (container, kind, owner) => {
    const details = el('details',undefined,'media-gallery'), summary = el('summary','Image gallery');
    const grid = el('div',undefined,'media-grid'); details.append(summary,grid); container.append(details);
    let loaded = false, busy = false;
    function render(images) {
      grid.replaceChildren();
      if (!images.length) { grid.append(el('p','No images yet.','muted')); return; }
      for (const image of images) {
        const card = el('div',undefined,'media-card'), thumb = el('img');
        thumb.src = '/api/media/' + kind + '/' + owner + '/' + image.id;
        thumb.alt = image.name; card.append(thumb,rawEl('small',image.name));
        if (image.active) card.append(el('small','Active image','muted'));
        const actions = el('div',undefined,'career-actions');
        const use = el('button','Use image','link'), remove = el('button','Delete','link');
        use.type = remove.type = 'button'; use.disabled = image.active;
        async function change(method) {
          if (busy) return;
          busy = true;
          try {
            const path = '/api/media/' + kind + '/' + owner + '/' + image.id;
            const response = await fetch(path + (method === 'POST' ? '/use' : ''),{method});
            const result = await response.json();
            if (!response.ok) throw new Error(result.error || 'Could not update image.');
            render(result.images); await refresh();
            document.dispatchEvent(new CustomEvent('media-changed',{detail:{kind,owner}}));
          } catch (error) { notify(error.message); }
          finally { busy = false; }
        }
        use.onclick = () => change('POST');
        remove.onclick = () => { if (confirm(tr('Remove this image?'))) change('DELETE'); };
        actions.append(use,remove); card.append(actions); grid.append(card);
      }
    }
    details.addEventListener('toggle',async () => {
      if (!details.open || loaded || busy) return;
      busy = true; grid.replaceChildren(el('p','Loading images...','muted'));
      try { render((await api('media/' + kind + '/' + owner)).images); loaded = true; }
      catch (error) { grid.replaceChildren(el('p',error.message,'muted')); }
      finally { busy = false; }
    });
  };
  document.querySelectorAll('[data-media-gallery]').forEach(node =>
    window.mountMediaGallery(node,node.dataset.mediaGallery,Number(node.dataset.owner)));
})();
