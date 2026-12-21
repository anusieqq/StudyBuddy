// Portable challenge links contain the selected questions and answers.
window.CosmoChallenge = {
  encode(deck) {
    const data = {v:1,topic:String(deck.topic).slice(0,120),cards:[]};
    for (const card of (deck.cards || []).slice(0,5)) {
      if (!card.question || !card.answer) continue;
      const next = {...data,cards:[...data.cards,{question:card.question,answer:card.answer}]};
      if (new TextEncoder().encode(JSON.stringify(next)).length > 6000) break;
      data.cards = next.cards;
    }
    if (!data.cards.length) throw new Error('This deck is too long to share as a link.');
    const bytes = new TextEncoder().encode(JSON.stringify(data));
    let binary = ''; for (const byte of bytes) binary += String.fromCharCode(byte);
    return {fragment:btoa(binary).replaceAll('+','-').replaceAll('/','_').replace(/=+$/,''),count:data.cards.length};
  },
  decode(fragment) {
    if (!fragment || fragment.length > 9000) throw new Error('Invalid challenge link.');
    const binary = atob(fragment.replaceAll('-','+').replaceAll('_','/'));
    const data = JSON.parse(new TextDecoder().decode(Uint8Array.from(binary,c => c.charCodeAt(0))));
    if (data.v !== 1 || typeof data.topic !== 'string' || !Array.isArray(data.cards) ||
      !data.cards.length || data.cards.length > 5 || data.cards.some(c => !c || typeof c.question !== 'string' || typeof c.answer !== 'string')) {
      throw new Error('Invalid challenge link.');
    }
    return data;
  }
};
