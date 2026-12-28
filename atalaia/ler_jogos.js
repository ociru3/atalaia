// Le os cartoes de jogos da pagina "Live" do aoe2recs.com. Um jogador esta em stream se
// tiver ligacao no cartao ou na coluna "Stream" da tabela ("Offline" e vazio nao tem).
async (procurado) => {
  const icones = async (set, nomes) => {
    const j = await fetch(`https://api.iconify.design/${set}.json?icons=${nomes.join(',')}`).then(r => r.json());
    return Object.entries(j.icons).map(([k, v]) => [[...v.body.matchAll(/ d="([^"]+)"/g)].map(m => m[1]).join('|'), k]);
  };
  // Sem estes desenhos (outro site) nao se sabe a cor nem o pais, mas os jogos leem-se na mesma.
  const nenhum = () => null;
  window.__bandeiras ??= await icones('flagpack', window.__paises).then(l => new Map(l), nenhum);
  window.__numeros ??= await icones('mdi', [1, 2, 3, 4, 5, 6, 7, 8].map(n => `numeric-${n}-box`))
    .then(l => new Map(l.map(([s, k]) => [s, +k.split('-')[1]])), nenhum);
  const sig = s => s ? [...s.querySelectorAll('path')].map(p => p.getAttribute('d')).join('|') : '';
  const bandeira = el => [...el.querySelectorAll('svg')].map(s => window.__bandeiras?.get(sig(s))).find(Boolean) || '';
  const lista = [...document.querySelectorAll('table')]
    .find(t => /Rating/.test(t.innerText) && /Status/.test(t.innerText));
  const emStream = new Set();
  for (const tr of lista ? lista.rows : []) {
    const c = [...tr.cells];
    if (c.length > 5 && c.slice(5).some(x => x.querySelector('a[href]'))) emStream.add(c[1].innerText.trim());
  }
  const jogos = [], links = {};
  const juntar = (jogo, link) => { if (link && !links[jogo.id]) { links[jogo.id] = link; jogos.push(jogo); } };

  for (const t of document.querySelectorAll('.match table.players')) {
    const cartao = t.closest('.match');
    const jogadores = [];
    for (const tr of t.querySelectorAll('tr.player')) {
      const c = tr.cells, nome = c[1].innerText.trim();
      jogadores.push({ cor: window.__numeros?.get(sig(c[0].querySelector('svg'))) || null,
        pais: bandeira(c[1]), nome, elo: parseInt(c[c.length - 1].innerText) || 0,
        stream: emStream.has(nome) || !!c[1].querySelector('a[href^="http"]') });
    }
    if (jogadores.length < 2) continue;
    const etiquetas = [...cartao.querySelectorAll('.slug')].map(e => e.innerText.trim());
    const quando = cartao.querySelector('.when');
    const inicio = (quando && quando.title) || '';
    const mapa = cartao.querySelector('.map-name');
    juntar({ mapa: mapa ? mapa.innerText.trim() : '', id: jogadores.map(j => j.nome).sort().join(' | ') + ' @ ' + inicio, jogadores,
      ranked_1v1: jogadores.length === 2 && etiquetas.includes('Ranked') && etiquetas.some(e => /\b1v1$/.test(e)),
      espera: /\bwait\b/.test(cartao.querySelector('.match-header').innerText) },
      cartao.querySelector('.game-icon'));
  }
  if (procurado) return links[procurado] || null;
  return { pronta: !!lista, jogos };
}
