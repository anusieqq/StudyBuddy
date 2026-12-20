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
  await mkdir(output,{recursive:true});
  async function capture(name, position = 'window.scrollTo({top:0,behavior:"instant"})') {
    await evaluate(position);
    await sleep(1200);
    const shot = await command('Page.captureScreenshot',{format:'png',captureBeyondViewport:false});
    await writeFile(path.join(output,name + '.png'), Buffer.from(shot.data,'base64'));
  }
  await capture('01-cosmo-overview');
  // Capture the real book-carrying animation inside the room.
  await evaluate("document.querySelector('#ask-study').click()");
  const scene = await evaluate("(() => { const r=document.querySelector('#home-scene').getBoundingClientRect(); return {x:Math.round(r.left+scrollX),y:Math.round(r.top+scrollY),width:Math.round(r.width),height:Math.round(r.height),scale:1}; })()");
  const frames = path.join(temp,'frames');
  await mkdir(frames);
  const started = Date.now(), timing = [];
  for (let i = 0; i < 48; i++) {
    await sleep(Math.max(0, started + i * 175 - Date.now()));
    timing.push(Date.now() - started);
    const frame = await command('Page.captureScreenshot',{format:'png',clip:scene,captureBeyondViewport:false});
    await writeFile(path.join(frames,String(i).padStart(3,'0') + '.png'),Buffer.from(frame.data,'base64'));
  }
  await writeFile(path.join(frames,'timing.json'),JSON.stringify(timing));
  const gif = spawn(python, ['scripts/assemble_demo_gif.py',frames,path.join(output,'cosmo-study-tip.gif')],
    {cwd:root,env,windowsHide:true,stdio:'inherit'});
  const gifCode = await new Promise(resolve => gif.on('exit',resolve));
  if (gifCode !== 0) throw new Error('Animation assembly failed.');
  await evaluate("document.querySelector('#dismiss-prompt').click()");
  await evaluate("page('chat'); document.querySelector('#chat-form [name=question]').value='What documents do I need for a social scholarship?'; document.querySelector('#chat-form').requestSubmit()");
  await waitFor(() => evaluate("!!document.querySelector('#messages .bubble a')"), 'sourced chat answer');
  await capture('02-campus-chat');
  await evaluate("(async () => { window.openStudySection('library'); const deck=state.decks.find(d => d.topic.includes('Sorting')) || state.decks[0]; displayCards(await api('decks/' + deck.id)); })()");
  await evaluate("document.querySelector('#cards .primary').click()");
  await capture('03-flashcards', 'window.scrollTo({top:document.querySelector("#cards").getBoundingClientRect().top + scrollY - 260,behavior:"instant"})');
  await evaluate("(async () => { page('calendar'); const exam=state.events.find(e => e.type==='exam'); if (!exam) throw Error('No exam'); await window.openExamPlan(exam); })()");
  await capture('04-exam-plan');
  console.log('Saved four screenshots and the animated Cosmo preview to ' + output);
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
