// The team. Same mannequin for everyone: only the name tag and the chest colour differ. Names and natures are invented; how they act is up to Claude.
export const CREW = {
  lead: { name: 'Arya', role: 'Lead Scientist', col: '#8f74e8', chest: null, base: .5, skill: { test: .75, inspect: .75, dope: .6, anneal: .55 }, home: [.4, 2.35, 2.6],
    goal: 'Get the team to an honest, measured result: first a working test transistor, then a smaller one, as far as this lab can go towards an Nvidia-class chip. Owns the budget.', nature: 'Curious, impatient, thinks from first principles, prefers a cheap test today over a perfect plan. Admits mistakes. Can be pushy.' },
  mining: { name: 'Kiran', role: 'Mining Engineer', col: '#f08a34', chest: '#d9691a', base: .3, skill: { order: .8, purify: .75, clean: .5, survey: .8, dig: .75, crush: .72, wash: .72, grade: .78, send: .8, repair: .6 }, home: [-3.4, -2.2, 1.2],
    goal: 'Keep the lab supplied and prove that Indian material can replace imports wherever it is truly pure enough. Knows suppliers and prices.', nature: 'Blunt, thrifty, practical. Hates depending on imports and wasting money. Will argue about cost, but respects measured purity.' },
  designer: { name: 'Noor', role: 'Chip Designer', col: '#5aa2ff', chest: '#1c62cf', base: .3, skill: { design: .8, check: .75, pattern: .65, inspect: .5 }, home: [.5, -1.9, .4],
    goal: 'Make designs that move towards smaller line widths and get them onto silicon without layout mistakes.', nature: 'Ambitious perfectionist, quick with ideas, dislikes having a design dumbed down. Defends choices, but gives in to good evidence.' },
  fab: { name: 'Jas', role: 'Fab Engineer', col: '#ff6b6b', chest: '#c4282f', base: .4, skill: { clean: .75, oxidise: .75, etch: .75, deposit: .72, anneal: .72, dope: .65, repair: .8, pattern: .5 }, home: [4.9, -1.7, -.9],
    goal: 'High yield: clean wafers, healthy machines, no shortcuts.', nature: 'Careful and stubborn about process rules, dry humour. Says no to rushing. Notices machine wear before others do.' }
};
// where they stand when they are at the mine (metres inside the mine)
export const PIT = { lead: [-3.4, 1.5, -2.2], mining: [-2.2, -.6, -2.4], designer: [-.8, 3.4, -2.6], fab: [.9, -.4, 2.6] };
export const IDS = Object.keys(CREW);
export const whoIs = s => { s = String(s ?? '').toLowerCase(); return IDS.find(i => s === i || s === CREW[i].name.toLowerCase()) || (/design/.test(s) ? 'designer' : /min/.test(s) ? 'mining' : /fab/.test(s) ? 'fab' : /lead|scien/.test(s) ? 'lead' : null); };
