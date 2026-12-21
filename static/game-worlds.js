// Original pixel-art scenes are defined once in game-art.html.
(() => {
  const worlds = ['library','mountain','orbit','quest'];
  let islandId = 0;
  window.worldIsland = (topic,className = '') => {
    const ns = 'http://www.w3.org/2000/svg';
    const node = (tag,attrs) => {
      const n = document.createElementNS(ns,tag);
      Object.entries(attrs).forEach(([k,v]) => n.setAttribute(k,v)); return n;
    };
    const svg = node('svg',{viewBox:'0 0 160 96',class:'game-illustration ' + className,
      'shape-rendering':'crispEdges','aria-hidden':'true'});
    const path = (d,fill) => svg.append(node('path',{d,fill}));
    path('M0 0h160v96H0z','#425b70');
    path('M0 57h160v39H0z','#527d84');
    path('M7 68h24v2H7zm115 6h30v2h-30zM42 86h26v2H42zm54-3h18v2H96z','#85a5a2');
    path('M21 49h118v9h-8v6h-13v5h-15v6H92v7H79v-5H66v-6H51v-6H38v-6H27v-5h-6z','#3b5055');
    path('M30 55h100v5h-10v5h-15v5H93v6H81v-4H67v-5H53v-5H39v-4h-9z','#9a826c');
    const id = 'island-clip-' + (++islandId);
    const defs = node('defs',{}), clip = node('clipPath',{id});
    clip.append(node('path',{d:'M20 43h8v-6h13v-6h15v-7h48v5h17v6h13v5h7v10h-8v5h-13v5H41v-5H28v-5h-8z'}));
    defs.append(clip); svg.append(defs);
    const group = node('g',{'clip-path':'url(#' + id + ')'});
    const art = window.gameWorldForTopic(topic);
    art.removeAttribute('class');
    for (const [k,v] of Object.entries({x:20,y:14,width:120,height:50})) art.setAttribute(k,v);
    art.setAttribute('preserveAspectRatio','xMidYMid slice'); group.append(art); svg.append(group);
    path('M20 48h8v5h13v4h78v-4h14v-5h8v4h-6v5h-14v5H39v-4H27v-5h-7z','#7b9f82');
    return svg;
  };
  window.trainingArt = (name,className = '') => {
    const valid = ['rescue','memory','teach','duel'];
    const svg = document.createElementNS('http://www.w3.org/2000/svg','svg');
    for (const [k,v] of Object.entries({viewBox:'0 0 160 96',class:'game-illustration ' + className,
      'shape-rendering':'crispEdges','aria-hidden':'true'})) svg.setAttribute(k,v);
    const use = document.createElementNS('http://www.w3.org/2000/svg','use');
    use.setAttribute('href','#training-' + (valid.includes(name) ? name : 'duel'));
    svg.append(use); return svg;
  };
  window.gameWorldArt = (name = 'library', className = '') => {
    const index = typeof name === 'number' ? Math.abs(name) % worlds.length : worlds.indexOf(name);
    const world = worlds[index < 0 ? 0 : index];
    const svg = document.createElementNS('http://www.w3.org/2000/svg','svg');
    svg.setAttribute('viewBox','0 0 160 96');
    svg.setAttribute('class','game-illustration ' + className);
    svg.setAttribute('shape-rendering','crispEdges');
    svg.setAttribute('aria-hidden','true');
    const use = document.createElementNS('http://www.w3.org/2000/svg','use');
    use.setAttribute('href','#world-' + world); svg.append(use);
    return svg;
  };
  window.gameWorldForTopic = (topic,className = '') => {
    const text = String(topic || '').toLocaleLowerCase();
    const themes = [
      [/fotosyn|photosynth|biolog|botanik|plant|roślin|roslin|ecolog|ekolog/, 'botany'],
      [/matem|math|algebr|geometr|statyst|statistic|calculus|rachun/, 'math'],
      [/histori|history|ancient|starożyt|mediev|średniowie/, 'history'],
      [/program|informat|computer|database|baz danych|algorytm|algorithm|python|software/, 'computing'],
      [/fizyk|physics|astronom|space|kosmos|chem|chemia/, 'science'],
      [/język|jezyk|language|english|angiels|literatur|linguist|polski/, 'language']
    ];
    const theme = themes.find(([pattern]) => pattern.test(text))?.[1];
    if (theme) {
      const svg = document.createElementNS('http://www.w3.org/2000/svg','svg');
      for (const [k,v] of Object.entries({viewBox:'0 0 160 96',class:'game-illustration ' + className,
        'shape-rendering':'crispEdges','aria-hidden':'true'})) svg.setAttribute(k,v);
      const use = document.createElementNS('http://www.w3.org/2000/svg','use');
      use.setAttribute('href','#topic-' + theme); svg.append(use); return svg;
    }
    let hash = 0;
    for (const char of String(topic || '')) hash = (hash * 31 + char.codePointAt(0)) >>> 0;
    return window.gameWorldArt(hash,className);
  };
})();
