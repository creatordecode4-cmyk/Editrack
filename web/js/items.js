// The 30 samples on the storage rack. st: in = India mein milta hai, imp = import, pur = India mein hai par chip ke liye shuddh nahi, unk = file mein check nahi hua.
// st and why come from data/india-minerals-and-chip-labs.md (section 3 and 6). inf = my reading of that file, not its exact words. grade (nines), stock, cost (lakh rupees), days, risk are assumptions for the simulation.
export const STATUS = { in: ['India mein hai', '#2f9e63'], imp: ['Import', '#d9822b'], pur: ['Chip ke liye shuddh nahi', '#c9443f'], unk: ['Check nahi hua', '#6f7b80'] };
const I = (id, n, st, kind, col, grade, stock, cost, days, risk, use, why, inf) => ({ id, n, st, kind, col, grade, stock, cost, days, risk, use, why, inf });
export const SHELVES = [
  [I('indium', 'Indium', 'imp', 'metal', '#c3c9d2', 4, 1, .6, 18, .08, 'Solder bumps, InP photonics', 'India mein resource ka zikr nahi, import hota hai (S20)'),
   I('gold', 'Sona (gold)', 'in', 'metal', '#d9a521', 4, 1, 6, 4, .02, 'Bonding', 'India mein khudai hoti hai: 1,302 kg (2025-26)'),
   I('silver', 'Chandi (silver)', 'in', 'metal', '#d5d8da', 4, 1, 1, 4, .02, 'Bonding, solder', 'India mein khudai hoti hai: 746 t (2023-24)'),
   I('tin', 'Tin', 'imp', 'metal', '#a9b0b3', 3, 1, .3, 10, .04, 'Solder', 'India mein sirf 32 t concentrate (2023)', 1),
   I('rare', 'Rare earth (Ce, Y)', 'in', 'ore', '#d6b06a', 3, 1, .8, 6, .05, 'CMP polish, chamber coating', 'Monazite aur IREL refining India mein hai'),
   I('antimony', 'Antimony, arsenic', 'imp', 'metal', '#8d959e', 4, 1, .7, 20, .12, 'Doping', 'Antimony ka resource chhota; arsenic check nahi hua'),
   I('neon', 'Neon', 'unk', 'gas', '#e2725b', 5, 1, 2, 25, .15, 'DUV laser gas', 'File mein India ka data check nahi hua')],
  [I('wafer', 'Silicon wafer', 'imp', 'wafer', '#5b6b86', 10, 3, 1.5, 16, .08, 'Chip ki zameen', '300 mm chip wafer banane wala India mein nahi mila (S23)'),
   I('polysi', 'Polysilicon 11N', 'imp', 'ore', '#6b7078', 10, 1, 2.5, 20, .1, 'Wafer ka kachcha maal', 'India mein commercial polysilicon nahi (S22)'),
   I('cleankit', 'Wafer cleaning kit', 'imp', 'bottle', '#3f86c9', 6, 4, .4, 9, .05, 'Wafer ki safai', 'Electronic chemicals 85-90% import (S26)'),
   I('hf', 'HF etch, chip grade', 'imp', 'bottle', '#c9443f', 6, 3, .6, 14, .1, 'Safai aur etching', 'Electronic grade India mein abhi ban raha hai, import (S26)'),
   I('resist', 'Photoresist', 'imp', 'bottle', '#c98a1c', 6, 3, 1.8, 15, .12, 'Pattern chhapna', 'Sirf ek Indian company fab grade batayi gayi (S26, kamzor source)'),
   I('dopant', 'Dopant source (P, B)', 'imp', 'bottle', '#7a5bb5', 6, 2, 1.1, 15, .1, 'Silicon ko p ya n banana', 'Chip grade chemicals 85-90% import (S26)', 1),
   I('gas', 'Process gas (N2, O2)', 'in', 'gas', '#3d7fb0', 5, 5, .3, 3, .02, 'Furnace', 'INOX India mein lagbhag 12 semiconductor gas banata hai (S56)'),
   I('helium', 'Helium', 'imp', 'gas', '#b08a4e', 5, 1, 1.6, 20, .12, 'Cooling, leak test', '100% import (S26)')],
  [I('copper', 'Tamba (copper)', 'in', 'metal', '#c4703c', 4, 2, .3, 3, .02, 'Wiring', 'India mein nikalta aur refine hota hai; ultra-pure target check nahi hua'),
   I('aluminium', 'Aluminium', 'in', 'metal', '#c8cdd0', 4, 2, .3, 3, .02, 'Pads, purani wiring', '3.59 Mt saal mein (2023)'),
   I('titanium', 'Titanium', 'in', 'metal', '#8b8f96', 4, 1, .8, 5, .03, 'TiN barrier', 'KMML ka sponge plant, Chavara (S20)'),
   I('tungsten', 'Tungsten', 'imp', 'metal', '#5f646b', 5, 1, 1.4, 16, .12, 'Contacts, vias', 'Khaan band, import (S9)'),
   I('cobalt', 'Cobalt', 'imp', 'metal', '#47618f', 5, 1, 1.3, 17, .1, 'Liner, contacts', '100% import (2020)'),
   I('tantalum', 'Tantalum', 'imp', 'metal', '#596072', 5, 1, 1.6, 18, .1, 'Copper barrier', '100% import (2020)'),
   I('hafnium', 'Hafnium', 'in', 'metal', '#9a958c', 4, 1, 2.2, 8, .05, 'High-k gate oxide', 'Sirf pilot: C-MET Hyderabad, 320 kg/saal (S25)'),
   I('germanium', 'Germanium', 'imp', 'metal', '#7d7a80', 5, 1, 2, 20, .12, 'SiGe strain', '100% import (2020); C-MET scrap se recycle karta hai')],
  [I('quartz', 'Quartz', 'pur', 'ore', '#e6e2da', 2, 3, .05, 2, .01, 'Silicon ka kachcha maal', 'Ore bahut hai, chip grade nahi'),
   I('metsi', 'Silicon (metal grade)', 'pur', 'ore', '#54585e', 2, 2, .1, 2, .01, 'Silicon', 'India 59,000 t banata hai, par chip grade nahi (S20)'),
   I('hpq', 'High-purity quartz', 'imp', 'ore', '#f4f2ee', 5, 1, 1.9, 22, .12, 'Crystal ka crucible', 'India ki capacity ka aankda nahi mila (kamzor source)', 1),
   I('fluorspar', 'Fluorspar', 'pur', 'ore', '#8f6bb0', 2, 2, .1, 3, .02, 'HF banane ka kachcha maal', '6,042 t nikla, electronic grade HF abhi ban raha hai'),
   I('phosphate', 'Rock phosphate', 'pur', 'ore', '#a08763', 2, 2, .05, 3, .02, 'n-doping ka kachcha maal', 'Bahut hai, chip grade nahi'),
   I('borax', 'Borax (boron)', 'imp', 'ore', '#e9e6dc', 3, 1, .1, 10, .04, 'p-doping', 'India mein sirf Puga ka 74,204 t resource, reserve nahi', 1),
   I('gallium', 'Gallium', 'imp', 'metal', '#b9c3cf', 5, 1, 1.5, 20, .14, 'GaN, GaAs', 'India mein haal mein utpadan shunya (S21)', 1)]
];
export const ITEMS = Object.fromEntries(SHELVES.flat().map(i => [i.id, i]));
// things that are carried but do not live on the rack
export const EXTRA = { sample: { id: 'sample', n: 'Ret ka sample', st: 'pur', kind: 'ore', col: '#e2d6bb' } }, itemOf = id => ITEMS[id] || EXTRA[id];
export const PACK = { metal: 'jar', ore: 'jar', bottle: 'bottle', gas: 'cylinder', wafer: 'case' };
export const qtyText = (id, q) => `${q} ${PACK[ITEMS[id].kind]}`;
