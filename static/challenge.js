(() => {
  const $ = id => document.getElementById(id);
  const words = {
    en:{label:'Study together',title:'Challenge',description:'Reveal each answer and honestly rate your recall.',reveal:'Reveal answer',yes:'I knew it',no:'I missed it',result:'Your result',again:'Try again',copy:'Copy result',copied:'Result copied',invalid:'This challenge link is invalid.',progress:'Question'},
    pl:{label:'Uczcie się razem',title:'Wyzwanie',description:'Odsłoń odpowiedź i oceń, czy ją pamiętasz.',reveal:'Odsłoń odpowiedź',yes:'Pamiętam',no:'Nie pamiętam',result:'Twój wynik',again:'Spróbuj ponownie',copy:'Kopiuj wynik',copied:'Skopiowano wynik',invalid:'Ten link do wyzwania jest nieprawidłowy.',progress:'Pytanie'}
  };
  let language = navigator.language.startsWith('pl') ? 'pl' : 'en', data, index = 0, score = 0, revealed = false;
  const make = (tag,text,cls) => { const node = document.createElement(tag); node.textContent = text; if (cls) node.className = cls; return node; };
  const button = (text,fn) => { const node = make('button',text); node.type = 'button'; node.onclick = fn; return node; };
  try { data = window.CosmoChallenge.decode(location.hash.slice(1)); } catch (_) {}
  function render() {
    const w = words[language]; document.documentElement.lang = language;
    $('language').textContent = language === 'en' ? 'Polski' : 'English';
    $('label').textContent = w.label; $('title').textContent = data ? data.topic : w.title;
    $('description').textContent = w.description;
    const play = $('play'); play.replaceChildren();
    if (!data) { play.append(make('p',w.invalid)); return; }
    if (index >= data.cards.length) {
      play.append(make('h2',w.result + ' · ' + score + ' / ' + data.cards.length));
      const actions = make('div','','actions');
      actions.append(button(w.again,() => { index = score = 0; revealed = false; render(); }));
      const status = make('p',''); status.setAttribute('role','status');
      actions.append(button(w.copy,async () => {
        const result = 'StudyBuddy · ' + data.topic + ' · ' + score + '/' + data.cards.length;
        try { await navigator.clipboard.writeText(result); status.textContent = w.copied; }
        catch (_) { status.textContent = result; }
      }));
      play.append(actions,status); return;
    }
    const card = data.cards[index], box = make('div','','card');
    box.append(make('small',w.progress + ' ' + (index+1) + ' / ' + data.cards.length),make('h2',card.question));
    if (revealed) {
      box.append(make('p',card.answer));
      const actions = make('div','','actions');
      for (const [label,correct] of [[w.yes,true],[w.no,false]]) actions.append(button(label,() => {
        if (correct) score++; index++; revealed = false; render();
      }));
      box.append(actions);
    } else box.append(button(w.reveal,() => { revealed = true; render(); }));
    play.append(box);
  }
  $('language').onclick = () => { language = language === 'en' ? 'pl' : 'en'; render(); };
  render();
})();
