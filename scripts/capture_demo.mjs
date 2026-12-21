// Capture the real UI with a temporary demo database. Requires Node 22+, Python and Chrome.
import { spawn } from 'node:child_process';
import { mkdtemp, mkdir, readFile, rm, writeFile } from 'node:fs/promises';
import { existsSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import net from 'node:net';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const chrome = process.env.CHROME_PATH || (process.platform === 'win32'
  ? 'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe'
  : '/usr/bin/google-chrome');
const venv = path.join(root, '.venv', process.platform === 'win32' ? 'Scripts/python.exe' : 'bin/python');
const python = process.env.PYTHON || (existsSync(venv) ? venv : 'python');
const temp = await mkdtemp(path.join(tmpdir(), 'studybuddy-capture-'));
const output = path.join(root, 'docs', 'screenshots');
const sleep = ms => new Promise(resolve => setTimeout(resolve, ms));
let server, browser, socket;

async function waitFor(fn, description) {
  let lastError;
  for (let i = 0; i < 120; i++) {
    try { const value = await fn(); if (value) return value; } catch (error) { lastError = error; }
    await sleep(250);
  }
  throw new Error('Timed out waiting for ' + description + (lastError ? ': ' + lastError : ''));
}
async function freePort() {
  const listener = net.createServer();
  await new Promise(resolve => listener.listen(0, '127.0.0.1', resolve));
  const port = listener.address().port;
  await new Promise(resolve => listener.close(resolve));
  return port;
}
try {
  const port = await freePort();
  const env = {...process.env, STUDYBUDDY_DB:path.join(temp, 'demo.sqlite'), PORT:String(port),
    HOST:'127.0.0.1', OPENAI_API_KEY:'', GEMINI_API_KEY:''};
  const seed = spawn(python, ['seed_study_examples.py'], {cwd:root, env, windowsHide:true, stdio:'ignore'});
  const seedCode = await new Promise(resolve => seed.on('exit', resolve));
  if (seedCode !== 0) throw new Error('Demo data preparation failed.');
  server = spawn(python, ['app.py'], {cwd:root, env, windowsHide:true, stdio:['ignore','ignore','pipe']});
  let serverLog = '';
  server.stderr.on('data', chunk => { serverLog = (serverLog + chunk).slice(-4000); });
  const base = 'http://127.0.0.1:' + port;
  try { await waitFor(async () => (await fetch(base)).ok, 'StudyBuddy'); }
  catch (error) { throw new Error(error.message + ': ' + serverLog + ' exit=' + server.exitCode); }
  browser = spawn(chrome, ['--headless=new','--disable-gpu','--no-first-run','--no-default-browser-check',
    '--remote-debugging-port=0','--user-data-dir=' + path.join(temp,'chrome'),'about:blank'],
    {windowsHide:true, stdio:'ignore'});
  const portFile = path.join(temp,'chrome','DevToolsActivePort');
  const debugPort = await waitFor(async () => (await readFile(portFile,'utf8')).split('\n')[0], 'Chrome');
  const tabs = await (await fetch('http://127.0.0.1:' + debugPort + '/json/list')).json();
  socket = new WebSocket(tabs.find(tab => tab.type === 'page').webSocketDebuggerUrl);
  await new Promise((resolve,reject) => { socket.onopen = resolve; socket.onerror = reject; });
  let sequence = 0;
  const pending = new Map();
  socket.onmessage = event => {
    const message = JSON.parse(event.data), task = pending.get(message.id);
    if (!task) return;
    pending.delete(message.id);
    if (message.error) task.reject(new Error(message.error.message)); else task.resolve(message.result);
  };
  const command = (method, params = {}) => new Promise((resolve,reject) => {
    const id = ++sequence; pending.set(id,{resolve,reject}); socket.send(JSON.stringify({id,method,params}));
  });
  const evaluate = async expression => {
    const result = await command('Runtime.evaluate',{expression,awaitPromise:true,returnByValue:true});
    if (result.exceptionDetails) throw new Error(result.exceptionDetails.text);
    return result.result.value;
  };
  await command('Page.enable');
  await command('Emulation.setDeviceMetricsOverride',{width:1440,height:1000,deviceScaleFactor:1,mobile:false});
  await command('Page.navigate',{url:base});
  await waitFor(() => evaluate("typeof state !== 'undefined' && !!state?.hunger"), 'workspace');
  await evaluate("if (document.querySelector('#welcome-dialog')?.open) document.querySelector('#welcome-skip')?.click()");
  await mkdir(output,{recursive:true});
  async function capture(name, position = 'window.scrollTo({top:0,behavior:"instant"})') {
    await evaluate(position);
    await sleep(1200);
    const shot = await command('Page.captureScreenshot',{format:'png',captureBeyondViewport:false});
    await writeFile(path.join(output,name + '.png'), Buffer.from(shot.data,'base64'));
  }
  if (process.argv.includes('--readme')) {
    const navigate = async name => {
      await evaluate("page(" + JSON.stringify(name) + ")");
      await waitFor(() => evaluate("!document.querySelector('#" + name + "').classList.contains('hidden')"), name);
    };
    const scrollTo = async selector => evaluate(
      "document.querySelector(" + JSON.stringify(selector) + ")?.scrollIntoView({block:'start',behavior:'instant'})");
    const happy = async () => evaluate(`(() => {
      if (!document.querySelector('#capture-happy-style')) {
        const style = document.createElement('style'); style.id = 'capture-happy-style';
        style.textContent = '#cosmo-pet.is-happy .nv-sit,#cosmo-pet.is-happy .nv-arm-left,#cosmo-pet.is-happy .nv-arm-right {animation:none!important} .cosmo-speech,#notice {display:none!important}';
        document.head.append(style);
      }
      document.querySelector('#cosmo-pet').classList.add('is-happy');
    })()`);
    const pageScene = name => "document.dispatchEvent(new CustomEvent('workspace-page',{detail:" + JSON.stringify(name) + "}))";
    const tabScene = name => "document.dispatchEvent(new CustomEvent('organizer-section',{detail:" + JSON.stringify(name) + "}))";
    async function sceneShot(file, trigger, delay = 700, position) {
      if (position) await scrollTo(position);
      await happy(); await evaluate(trigger); await sleep(delay);
      if (position) {
        await sleep(500);
        const shot = await command('Page.captureScreenshot',{format:'png',captureBeyondViewport:false});
        await writeFile(path.join(output,file + '.png'),Buffer.from(shot.data,'base64'));
      } else await capture(file);
      if (!process.argv.includes('--scene-gifs')) return;
      await happy(); await evaluate(trigger); await sleep(delay + 500);
      const clip = await evaluate(`(() => {
        const r = document.querySelector('#cosmo-pet').getBoundingClientRect();
        return {x:Math.round(r.left+scrollX),y:Math.round(r.top+scrollY),
          width:Math.round(r.width),height:Math.round(r.height),scale:1};
      })()`);
      const frames = path.join(temp,'scene-' + file); await mkdir(frames);
      const timing = [], started = Date.now();
      for (let i=0;i<12;i++) {
        timing.push(Date.now()-started);
        const shot = await command('Page.captureScreenshot',{format:'png',clip,captureBeyondViewport:false});
        await writeFile(path.join(frames,String(i).padStart(3,'0')+'.png'),Buffer.from(shot.data,'base64'));
        await sleep(175);
      }
      await writeFile(path.join(frames,'timing.json'),JSON.stringify(timing));
      const gif = spawn(python,['scripts/assemble_demo_gif.py',frames,path.join(output,'cosmo-' + file + '.gif'),'175'],
        {cwd:root,env,windowsHide:true,stdio:'ignore'});
      if (await new Promise(resolve => gif.on('exit',resolve)) !== 0) throw new Error('Scene GIF failed: ' + file);
    }
    if (!process.argv.includes('--extra-only')) {
    await happy();
    await capture('01-cosmo-overview');
    await navigate('chat');
    await evaluate("document.querySelector('#chat-form [name=question]').value='What documents do I need for a social scholarship?'; document.querySelector('#chat-form').requestSubmit()");
    await waitFor(() => evaluate("!!document.querySelector('#messages .bubble a')"), 'campus answer');
    await sceneShot('02-campus-chat',pageScene('chat'));
    await evaluate("(async () => { window.openStudySection('library'); const deck=state.decks.find(d=>d.topic.includes('Sorting')) || state.decks[0]; displayCards(await api('decks/' + deck.id)); })()");
    await capture('03-flashcards', "document.querySelector('#cards').scrollIntoView({block:'start',behavior:'instant'})");
    await evaluate("(async () => { page('calendar'); const exam=state.events.find(e=>e.type==='exam'); if(exam) await window.openExamPlan(exam); })()");
    await capture('04-exam-plan');
    await evaluate("document.querySelector('#close-exam-plan')?.click(); window.startFocusSession()");
    await waitFor(() => evaluate("!!document.querySelector('#focus-content button')"), 'focus session');
    await capture('05-guided-study');
    await evaluate("document.querySelector('#focus-close').click(); page('home')");
    await capture('06-knowledge-map', "document.querySelector('#knowledge-map').scrollIntoView({block:'center',behavior:'instant'})");
    await evaluate("(async () => { await api('courses',{topic:'Photosynthesis',level:'Basic',language:'en',demo:true}); })()");
    await command('Page.navigate',{url:base});
    await waitFor(() => evaluate("typeof state !== 'undefined' && !!state?.hunger"), 'reloaded workspace');
    await evaluate("window.openStudySection('paths')");
    await waitFor(() => evaluate("!!document.querySelector('.course-tile')"), 'learning path');
    await evaluate("document.querySelector('.course-tile').click()");
    await waitFor(() => evaluate("!!document.querySelector('.course-lesson')"), 'lesson');
    await sceneShot('07-learning-paths',"document.querySelector('.course-node').click()",400,'.course-lesson');
    await navigate('missions'); await sceneShot('08-cosmo-training',pageScene('missions'));
    await navigate('organizer'); await sceneShot('09-tasks',tabScene('tasks'),400);
    await evaluate("document.querySelector('#organizer-notes-tab').click()");
    await sceneShot('10-notes',tabScene('notes'),400);
    await navigate('calendar'); await sceneShot('11-calendar',pageScene('calendar'));
    await navigate('room'); await happy(); await capture('12-cosmo-room');
    await evaluate("document.querySelector('#studio-room').click()");
    await capture('13-room-customization', "document.querySelector('#cosmetic-shop').scrollIntoView({block:'center',behavior:'instant'})");
    await navigate('appearance'); await sceneShot('14-appearance',pageScene('appearance'));
    await navigate('career'); await sceneShot('15-career-studio',pageScene('career'));
    await navigate('profile'); await sceneShot('16-student-profile',pageScene('profile'));
    }
    await navigate('study');
    await evaluate("window.openStudySection('reviews')");
    const studyScene = name => "document.dispatchEvent(new CustomEvent('study-section',{detail:" + JSON.stringify(name) + "}))";
    await sceneShot('17-study-reviews',studyScene('reviews'),400);
    await evaluate("window.openStudySection('generate')");
    await sceneShot('18-create-flashcards',studyScene('generate'),400);
    await navigate('duel'); await sceneShot('19-timed-duel',pageScene('duel'));
    console.log('Saved README feature screenshots to ' + output);
  } else if (process.argv.includes('--hunger-only')) {
    const frames = path.join(temp,'hunger-frames'); await mkdir(frames);
    await evaluate(`(() => {
      window.scrollTo({top:0,behavior:'instant'});
      const pet = document.querySelector('#cosmo-pet');
      pet.classList.remove('is-waving','is-happy','is-curious');
      for (const cls of [...pet.classList]) if (cls.startsWith('is-idle-')) pet.classList.remove(cls);
      setInterval(() => document.dispatchEvent(new Event('keydown')),500);
    })()`);
    const scene = await evaluate("(() => { const r=document.querySelector('#home-scene').getBoundingClientRect(); return {x:Math.round(r.left+scrollX),y:Math.round(r.top+scrollY),width:Math.round(r.width),height:Math.round(r.height),scale:1}; })()");
    const timing = [], levels = [], started = Date.now();
    for (let level = 0; level <= 3; level++) {
      await evaluate(`state.hunger.segments=${level}; document.dispatchEvent(new CustomEvent('workspace-state'))`);
      const end = started + (level + 1) * 3200;
      while (Date.now() < end) {
        timing.push(Date.now() - started); levels.push(level);
        const shot = await command('Page.captureScreenshot',{format:'png',clip:scene,captureBeyondViewport:false});
        await writeFile(path.join(frames,String(timing.length).padStart(3,'0')+'.png'),Buffer.from(shot.data,'base64'));
        await sleep(140);
      }
    }
    await writeFile(path.join(frames,'timing.json'),JSON.stringify(timing));
    await writeFile(path.join(frames,'levels.json'),JSON.stringify(levels));
    const gif = spawn(python,['scripts/assemble_hunger_gif.py',frames,path.join(output,'cosmo-study-hunger.gif')],
      {cwd:root,env,windowsHide:true,stdio:'inherit'});
    if (await new Promise(resolve => gif.on('exit',resolve)) !== 0) throw new Error('Hunger preview failed.');
    console.log('Saved Cosmo hunger preview to ' + output);
  } else if (process.argv.includes('--features-only')) {
    const frames = path.join(temp,'focus-frames'); await mkdir(frames);
    async function focusFrame(index) {
      await sleep(600);
      const shot = await command('Page.captureScreenshot',{format:'png',captureBeyondViewport:false});
      await writeFile(path.join(frames,String(index).padStart(3,'0')+'.png'),Buffer.from(shot.data,'base64'));
    }
    await evaluate("window.startFocusSession()");
    await waitFor(() => evaluate("!!document.querySelector('#focus-content button')"),'study session');
    await focusFrame(0);
    await capture('05-guided-study');
    await evaluate("document.querySelector('#focus-content button').click()");
    await focusFrame(1);
    await evaluate("document.querySelector('#focus-content .course-actions button')?.click()");
    await focusFrame(2);
    await writeFile(path.join(frames,'timing.json'),JSON.stringify([0,3000,6000]));
    const gif = spawn(python,['scripts/assemble_demo_gif.py',frames,path.join(output,'guided-study.gif'),'3000'],
      {cwd:root,env,windowsHide:true,stdio:'inherit'});
    if (await new Promise(resolve => gif.on('exit',resolve)) !== 0) throw new Error('Focus preview failed.');
    await evaluate("document.querySelector('#focus-close').click(); page('home')");
    await capture('06-knowledge-map','document.querySelector("#knowledge-map").scrollIntoView({block:"center",behavior:"instant"})');
    await evaluate("window.openStudySection('paths')");
    await capture('07-learning-paths');
    console.log('Saved feature screenshots and guided-study preview to ' + output);
  } else {
  const animationOnly = process.argv.includes('--animation-only');
  if (!animationOnly) await capture('01-cosmo-overview');
  if (!process.argv.includes('--screens-only')) {
  // Stage existing UI animation states for the recording, without speech bubbles.
  await evaluate(`(() => {
    window.scrollTo({top:0,behavior:'instant'});
    const style = document.createElement('style'); style.id='capture-style';
    style.textContent='#cosmo-speech,#notice{display:none!important}';
    document.head.append(style);
    const pet = document.querySelector('#cosmo-pet');
    window.__captureActivity = setInterval(() => document.dispatchEvent(new Event('keydown')),1000);
    window.__captureStage = name => {
      window.__captureDrive?.cancel();
      for (const cls of [...pet.classList]) {
        if (cls.startsWith('is-idle-') || ['is-waving','is-happy','is-proposing','is-curious','is-hungry'].includes(cls)) pet.classList.remove(cls);
      }
      void pet.offsetWidth;
      if (name === 'book') document.querySelector('#ask-study').click();
      else if (name === 'happy') pet.click();
      else if (name === 'wave') pet.classList.add('is-waving');
      else {
        pet.classList.add('is-idle-' + name);
        if (name === 'drive') window.__captureDrive = pet.animate([
          {transform:'translateX(0)',offset:0},{transform:'translateX(-34%)',offset:.36},
          {transform:'translateX(-34%)',offset:.46},{transform:'translateX(34%)',offset:.74},
          {transform:'translateX(34%)',offset:.82},{transform:'translateX(0)',offset:1}
        ],{duration:6500,easing:'ease-in-out'});
      }
    };
  })()`);
  const scene = await evaluate("(() => { const r=document.querySelector('#home-scene').getBoundingClientRect(); return {x:Math.round(r.left+scrollX),y:Math.round(r.top+scrollY),width:Math.round(r.width),height:Math.round(r.height),scale:1}; })()");
  const frames = path.join(temp,'frames');
  await mkdir(frames);
  const stages = [['wave',2200],['happy',1900],['scratch',3400],['look',3300],['stretch',2900],
    ['inspect',3400],['doze',4000],['bounce',2200],['cheer',2400],['book',8000],['drive',6500]];
  const started = Date.now(), timing = [];
  let stage = -1, boundary = 0;
  for (let i = 0; ; i++) {
    await sleep(Math.max(0, started + i * 150 - Date.now()));
    const elapsed = Date.now() - started;
    if (elapsed >= stages.reduce((sum, item) => sum + item[1], 0)) break;
    if (elapsed >= boundary && stage + 1 < stages.length) {
      stage++; boundary += stages[stage][1];
      await evaluate('window.__captureStage(' + JSON.stringify(stages[stage][0]) + ')');
    }
    timing.push(Date.now() - started);
    const frame = await command('Page.captureScreenshot',{format:'png',clip:scene,captureBeyondViewport:false});
    await writeFile(path.join(frames,String(i).padStart(3,'0') + '.png'),Buffer.from(frame.data,'base64'));
  }
  await writeFile(path.join(frames,'timing.json'),JSON.stringify(timing));
  const gif = spawn(python, ['scripts/assemble_demo_gif.py',frames,path.join(output,'cosmo-study-tip.gif')],
    {cwd:root,env,windowsHide:true,stdio:'inherit'});
  const gifCode = await new Promise(resolve => gif.on('exit',resolve));
  if (gifCode !== 0) throw new Error('Animation assembly failed.');
  await evaluate(`(() => {
    clearInterval(window.__captureActivity); window.__captureDrive?.cancel();
    document.querySelector('#dismiss-prompt').click();
    const pet=document.querySelector('#cosmo-pet');
    for (const cls of [...pet.classList]) if (cls.startsWith('is-idle-')) pet.classList.remove(cls);
    document.querySelector('#capture-style').remove();
  })()`);
  }
  if (!animationOnly) {
  await evaluate("page('chat'); document.querySelector('#chat-form [name=question]').value='What documents do I need for a social scholarship?'; document.querySelector('#chat-form').requestSubmit()");
  await waitFor(() => evaluate("!!document.querySelector('#messages .bubble a')"), 'sourced chat answer');
  await capture('02-campus-chat');
  await evaluate("(async () => { window.openStudySection('library'); const deck=state.decks.find(d => d.topic.includes('Sorting')) || state.decks[0]; displayCards(await api('decks/' + deck.id)); })()");
  await evaluate("document.querySelector('#cards .primary').click()");
  await capture('03-flashcards', 'window.scrollTo({top:document.querySelector("#cards").getBoundingClientRect().top + scrollY - 260,behavior:"instant"})');
  await evaluate("(async () => { page('calendar'); const exam=state.events.find(e => e.type==='exam'); if (!exam) throw Error('No exam'); await window.openExamPlan(exam); })()");
  await capture('04-exam-plan');
  }
  console.log('Saved the animated Cosmo preview' + (animationOnly ? '' : ' and four screenshots') + ' to ' + output);
  }
} finally {
  if (socket?.readyState === WebSocket.OPEN) {
    socket.send(JSON.stringify({id:999999,method:'Browser.close'}));
    await sleep(600);
  }
  socket?.close();
  if (browser && browser.exitCode === null) browser.kill();
  server?.kill();
  await sleep(700);
  const resolved = path.resolve(temp);
  if (path.dirname(resolved) === path.resolve(tmpdir()) && path.basename(resolved).startsWith('studybuddy-capture-')) {
    await rm(resolved,{recursive:true,force:true,maxRetries:5,retryDelay:300}).catch(() => {});
  }
}
