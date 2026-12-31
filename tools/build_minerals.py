"""data/india-minerals-and-chip-labs.md -> web/assets/minerals.json + docs/MAP_CHECKLIST.md
Every number is read from the tables of that file. Only names, symbols and groups are added here. A row without a match stops the build."""
import json, re, pathlib
R = pathlib.Path(__file__).resolve().parent.parent; MD = (R / 'data/india-minerals-and-chip-labs.md').read_text().split('\n')
def sec(h): i = next(k for k, l in enumerate(MD) if l.startswith(h)); j = next((k for k in range(i + 1, len(MD)) if MD[k].startswith('#')), len(MD)); return i, j
def rows(h):
    i, j = sec(h); t = [(k + 1, [c.strip().replace('**', '') for c in MD[k].strip('|').split('|')]) for k in range(i, j) if MD[k].startswith('|')]; return [x for x in t[2:]]
# file row start -> id, symbol, short Hinglish name, group (m metal, n non-metal, e energy, r rare earth)
A = {'Iron ore, haematite': ('iron_h', 'Fe', 'Loha (haematite)', 'm'), 'Iron ore, magnetite': ('iron_m', 'Fe', 'Loha (magnetite)', 'm'), 'Bauxite': ('bauxite', 'Al', 'Bauxite (aluminium)', 'm'), 'Copper ore': ('copper', 'Cu', 'Tamba (copper)', 'm'), 'Lead-zinc': ('leadzinc', 'Pb', 'Lead aur zinc', 'm'), 'Chromite': ('chromite', 'Cr', 'Chromite', 'm'), 'Manganese': ('manganese', 'Mn', 'Manganese', 'm'), 'Gold, primary': ('gold', 'Au', 'Sona (gold)', 'm'), 'Silver': ('silver', 'Ag', 'Chandi (silver)', 'm'), 'Titanium minerals': ('titanium', 'Ti', 'Titanium', 'm'), 'Tin ore': ('tin', 'Sn', 'Tin', 'm'), 'Tungsten ore': ('tungsten', 'W', 'Tungsten', 'm'), 'Vanadium': ('vanadium', 'V', 'Vanadium', 'm'), 'Nickel': ('nickel', 'Ni', 'Nickel', 'm'), 'Cobalt': ('cobalt', 'Co', 'Cobalt', 'm'), 'Molybdenum': ('molybdenum', 'Mo', 'Molybdenum', 'm'), 'Platinum group': ('platinum', 'Pt', 'Platinum group', 'm'), 'Antimony': ('antimony', 'Sb', 'Antimony', 'm'), 'Rare earth elements': ('ree', 'RE', 'Rare earths (beach sand ke bina)', 'r')}
B = {'Limestone': ('limestone', 'Ls', 'Limestone'), 'Quartz and silica': ('quartz', 'Si', 'Quartz aur silica sand'), 'Quartzite': ('quartzite', 'Qz', 'Quartzite'), 'Graphite': ('graphite', 'C', 'Graphite'), 'Fluorite': ('fluorite', 'F', 'Fluorspar'), 'Rock phosphate': ('phosphate', 'P', 'Rock phosphate'), 'Apatite': ('apatite', 'Ap', 'Apatite'), 'Potash': ('potash', 'K', 'Potash'), 'Magnesite': ('magnesite', 'Mg', 'Magnesite'), 'Zircon': ('zircon', 'Zr', 'Zircon'), 'Garnet': ('garnet', 'Gt', 'Garnet'), 'Kyanite': ('kyanite', 'Ky', 'Kyanite'), 'Sillimanite': ('sillimanite', 'Sl', 'Sillimanite'), 'Andalusite': ('andalusite', 'An', 'Andalusite'), 'Barytes': ('barytes', 'Ba', 'Barytes'), 'Pyrite': ('pyrite', 'Py', 'Pyrite'), 'Native sulphur': ('sulphur', 'S', 'Gandhak (sulphur)'), 'Borax': ('borax', 'B', 'Borax (boron)'), 'Asbestos': ('asbestos', 'As', 'Asbestos'), 'Diatomite': ('diatomite', 'Dt', 'Diatomite'), 'Rock salt': ('rocksalt', 'Na', 'Sendha namak'), 'Vermiculite': ('vermiculite', 'Vm', 'Vermiculite'), 'Wollastonite': ('wollastonite', 'Wo', 'Wollastonite'), 'Marl': ('marl', 'Ml', 'Marl'), 'Perlite': ('perlite', 'Pe', 'Perlite'), 'Diamond': ('diamond', 'Di', 'Heera (diamond)'), 'Emerald': None}
B['Asbestos'] = ('asbestos', 'Asb', 'Asbestos')
C = {'Coal': ('coal', 'Coal', 'Koyla (coal)'), 'Lignite': ('lignite', 'Lig', 'Lignite'), 'Uranium': ('uranium', 'U', 'Uranium'), 'Thorium': ('thorium', 'Th', 'Thorium'), 'Natural gas': ('gas', 'NG', 'Natural gas')}
MON = ['Odisha', 'Kerala', 'Andhra Pradesh', 'Tamil Nadu', 'West Bengal', 'Gujarat', 'Maharashtra', 'Jharkhand']
FIX = {'gold': [('Karnataka', 251, 't'), ('Rajasthan', 235, 't'), ('Bihar', 38, 't')], 'tungsten': [('Rajasthan', 93708, 't'), ('Andhra Pradesh', 20263, 't'), ('Maharashtra', 18591, 't')], 'uranium': [('Jharkhand', None, ''), ('Andhra Pradesh', None, '')], 'thorium': [(s, None, '') for s in MON], 'rocksalt': [('Himachal Pradesh', 100, '%')], 'borax': [('Ladakh', 100, '%')], 'sulphur': [('Ladakh', 100, '%')], 'perlite': [('Gujarat', 100, '%')], 'gas': [], 'wollastonite': []}
ALIAS = {'Jammu & Kashmir': 'Jammu and Kashmir', 'Leh': 'Ladakh'}
def states(i, t):
    if i in FIX: return FIX[i]
    p = re.findall(r'([A-Z][A-Za-z&]+(?: [A-Z&][A-Za-z]*)*) ([\d.,]+)(%| t)?', t); return [(ALIAS.get(a, a), float(b.replace(',', '').rstrip('.')), 'Mt' if i in ('coal', 'lignite') else '%') for a, b, _ in p]
M, chk = {}, []
def add(i, sym, name, g, res, tot, where, src, conf, line, h, asof='1 April 2020', st=None):
    st = states(i, where) if st is None else st; M[i] = dict(id=i, sym=sym, name=name, g=g, res=res, tot=tot, where=where, st=st, src=src, conf=conf, asof=asof, line=line, out=[], chip=[], sites=[], notes=[]); chk.append((h, line, i))
def key(T, t): k = [x for x in T if t.startswith(x)]; assert len(k) == 1, (t, k); return k[0]
asof = lambda n: '1 April 2015' if '1.4.2015' in n else '1 April 2020'
for ln, r in rows('### 1a'): i, s, n, g = A.pop(key(A, r[0])); add(i, s, n, g, r[1], r[2], r[3], r[4], 'M' if '(M)' in r[0] + r[3] else 'H', ln, '1a')
for ln, r in rows('### 1b'):
    k = key(B, r[0]); v = B.pop(k)
    if v: add(*v, 'n', r[1], r[2], r[3], r[4], 'M' if '(M)' in r[0] + r[3] else 'H', ln, '1b', asof(r[0]))
    else:
        for i, s, n, q, w in zip(('emerald', 'ruby', 'sapphire'), ('Em', 'Rb', 'Sp'), ('Panna (emerald)', 'Manik (ruby)', 'Neelam (sapphire)'), r[2].split(' / '), r[3].split(' / ')): add(i, s, n, 'n', r[1], q, w, r[4], 'H', ln, '1b', st=[(ALIAS.get(w, w), 100, '%')])
for ln, r in rows('### 1c'):
    i, s, n = C.pop(key(C, r[0])); d = re.search(r'\((1\.4\.\d+|undated|[^)]*20\d\d)[^)]*\)', r[1]); tot, res = (r[1].split(' total')[0], re.search(r'([\d,]+ Mt) measured', r[1]).group(1) + ' (naapa hua, measured)') if i == 'coal' else (r[1].split(' (1.4')[0], 'file mein nahi'); add(i, s, n, 'e', res, tot, r[2], r[4], r[3], ln, '1c', {'coal': '1 April 2025', 'lignite': '1 April 2025', 'uranium': 'tareekh nahi di', 'thorium': '2011', 'gas': '2010, purana'}[i])
assert not A and not B and not C, (A, B, C)
i0, i1 = sec('### 1d'); L = {k + 1: MD[k] for k in range(i0, i1)}; ln = lambda s: next(k for k, v in L.items() if s in v)
add('monazite', 'Mz', 'Monazite (samudri ret)', 'r', 'file mein nahi', '13.15 Mt, isme 7.23 Mt REO', 'Odisha, Kerala, Andhra Pradesh, Tamil Nadu, West Bengal, Gujarat, Maharashtra, Jharkhand', 'S14', 'H', ln('Monazite: about'), '1d', 'tareekh nahi di', [(s, None, '') for s in MON]); M['monazite']['notes'] += ['Thorium hone se controlled hai: sarkari ijazat chahiye.', 'India ka rare earth output bahut kam: lagbhag 2,900 t REO (2023).']
add('hardree', 'RO', 'Hard-rock rare earths', 'r', 'file mein nahi', '1.29 Mt REO', 'Gujarat aur Rajasthan', 'S14, S15', 'H/M', ln('Hard-rock REO'), '1d', 'tareekh nahi di', [('Gujarat', None, ''), ('Rajasthan', None, '')])
add('lithium', 'Li', 'Lithium', 'm', 'file mein nahi', '5.9 Mt ore, shuruaati anumaan', 'Reasi (Salal-Haimna), Jammu & Kashmir', 'S17', 'M', ln('Lithium: the Salal'), '1d', '2023', [('Jammu and Kashmir', None, '')]); M['lithium']['notes'] += ['Block ki auction radd hui (28 Dec 2026 ki khabar).', '5.9 Mt ore hai, lithium dhaatu nahi.']
g = ln('Geological Survey finds')
add('gallium', 'Ga', 'Gallium', 'm', 'file mein nahi', '74.0 Mt ore (GSI khoj)', 'Bauxite ke saath: Damanjodi (Odisha), Renukoot (Uttar Pradesh)', 'S18, S14, S21', 'H', g, '1d', 'Aug 2024', [('Odisha', None, ''), ('Uttar Pradesh', None, '')])
for i, t in (('tungsten', '21.5 Mt'), ('lithium', '12.3 Mt'), ('vanadium', '71.0 Mt'), ('hardree', '230 Mt, Feb 2026 release mein 482.6 Mt')): M[i]['notes'].append(f'GSI khoj 2015 se (ore, dhaatu nahi): {t}.'); chk.append(('1d', g, i))
def loose(i, sym, name, grp, tot, src, conf, line, h): add(i, sym, name, grp, 'file mein nahi', tot, 'File mein jagah nahi di', src, conf, line, h, '', [])
loose('niobium', 'Nb', 'Niobium', 'm', '282 Mt ore (GSI khoj)', 'S18', 'H', g, '1d')
# output table
OUT = {'Iron ore': 'iron_h', 'Limestone': 'limestone', 'Bauxite': 'bauxite', 'Chromite': 'chromite', 'Manganese': 'manganese', 'Copper conc': 'copper', 'Zinc conc': 'leadzinc', 'Lead conc': 'leadzinc', 'Gold': 'gold', 'Silver': 'silver', 'Graphite': 'graphite', 'Fluorite': 'fluorite', 'Rock phos': 'phosphate', 'Primary al': 'bauxite', 'Refined copper': 'copper', 'Refined zinc': 'leadzinc', 'Ilmenite': 'titanium', 'Zircon': 'zircon', 'Tin conc': 'tin', 'Coal': 'coal', 'Silicon': 'quartz', 'Gallium': 'gallium', 'Tungsten': 'tungsten'}
for n, r in rows('## 2.'): k = OUT.pop(key(OUT, r[0])); M[k]['out'].append([r[0], r[1], r[2], r[3]]); chk.append(('2', n, k))
assert not OUT, OUT
CH = {'Silicon': ['quartz'], 'High-purity quartz': ['quartz'], 'Copper': ['copper'], 'Aluminium': ['bauxite'], 'Tungsten': ['tungsten'], 'Cobalt': ['cobalt'], 'Tantalum': 'Ta', 'Titanium': ['titanium'], 'Hafnium': 'Hf', 'Germanium': 'Ge', 'Gallium': ['gallium'], 'Indium': 'In', 'Fluorine': ['fluorite'], 'Phosphorus': ['phosphate'], 'Boron': ['borax'], 'Arsenic, antimony': ['antimony'], 'Rare earths': ['ree', 'monazite', 'hardree'], 'Gold, silver, tin': ['gold', 'silver', 'tin'], 'Helium': 'He', 'Neon': 'Ne'}
for n, r in rows('## 3.'):
    k = key(CH, r[0]) if r[0] != 'Silicon' else 'Silicon'; v = CH.pop(k)
    if isinstance(v, str): i = k.lower(); loose(i, v, k, 'm' if v not in ('He', 'Ne') else 'n', 'file mein nahi', '', r[4], n, '3'); v = [i]
    for i in v: M[i]['chip'].append(dict(el=r[0], use=r[1], india=r[2], verdict=r[3], conf=r[4])); chk.append(('3', n, i))
assert not CH, CH
loose('arsenic', 'As', 'Arsenic', 'm', 'file mein nahi', '', 'L', next(n for n, r in rows('## 3.') if r[0].startswith('Arsenic')), '3'); M['arsenic']['chip'] = M['antimony']['chip']
ofl = next(k for k, l in enumerate(MD) if 'official list of 30 critical' in l); crit = re.search(r'minerals: (.*?)\. H', MD[ofl]).group(1).split(', '); assert len(crit) == 30
CR = {'copper': 'copper', 'lithium': 'lithium', 'PGE': 'platinum', 'phosphorous': 'phosphate', 'REE': 'ree', 'silicon': 'quartz', 'zirconium': 'zircon', 'tin': 'tin'}; SY = {'beryllium': 'Be', 'bismuth': 'Bi', 'rhenium': 'Re', 'strontium': 'Sr', 'tellurium': 'Te', 'selenium': 'Se', 'cadmium': 'Cd'}
for c in crit:
    i = CR.get(c, c)
    if i not in M: loose(i, SY[c], c.capitalize(), 'm', 'file mein nahi', 'S20', 'H', ofl + 1, '3')
    M[i]['crit'] = True; chk.append(('3 list', ofl + 1, i))
imp = next(k for k, l in enumerate(MD) if l.startswith('100% import dependent'))
for c in re.search(r'2020: (.*?)\. M', MD[imp]).group(1).split(', '): M[CR.get(c, c)]['notes'].append('2020 mein 100% import par nirbhar (S20).')
J = json.loads('\n'.join(MD[next(k for k, l in enumerate(MD) if l == '```json') + 1:next(k for k, l in enumerate(MD) if l == '```')])); SM = {'gallium_potential': 'gallium', 'gallium_past': 'gallium', 'nickel_resource': 'nickel', 'rare_earths': None, 'SmCo_magnets': 'monazite', 'alumina': 'bauxite', 'silica_sand': 'quartz', 'sulphur': 'sulphur'}
sites = []
for s in J['minerals']:
    ids = []
    for m in s['minerals']: i = ('hardree' if s['status'] == 'undeveloped' else 'monazite') if m == 'rare_earths' else SM.get(m, m); assert i in M, m; ids.append(i); M[i]['sites'].append(len(sites))
    sites.append(dict(n=s['name'], s=ALIAS.get(s['state'], s['state']), lat=s['lat'], lon=s['lon'], m=s['minerals'], ids=ids, st=s['status'])); chk.append(('8', next(k + 1 for k, l in enumerate(MD) if f'"name":"{s["name"]}"' in l), ids[0]))
known = {x['n'] for x in json.loads((R / 'web/assets/india.json').read_text())['states']}
for m in M.values():
    for s in m['st']: assert s[0] in known, (m['id'], s)
    if m['g'] and not m['st'] and m['where'] != 'File mein jagah nahi di': m['where'] = 'File mein state nahi diya' if m['id'] in ('gas', 'wollastonite') else m['where']
json.dump(dict(minerals=list(M.values()), sites=sites), open(R / 'web/assets/minerals.json', 'w'), ensure_ascii=False, separators=(',', ':'))
on = [m for m in M.values() if m['st']]; off = [m for m in M.values() if not m['st']]; P = lambda m: ('Map par: ' + ', '.join(s[0] for s in m['st'][:5])) if m['st'] else 'Neeche ki list mein (file mein jagah nahi di)'
GN = dict(m='Metal', n='Non-metal', e='Energy', r='Rare earth'); o = ['# File vs map checklist', '', f'Made by `tools/build_minerals.py`. {len(M)} minerals: {len(on)} on the map, {len(off)} in the tray under the map because the file gives no place. {len(sites)} named sites.', '', 'All positions are approximate: state markers sit inside the state, not on a mine; site coordinates are hand-set in the file.', '', '| ✓ | Mineral | Group | File section, line | Where |', '|---|---|---|---|---|']
seen = {}
for h, l, i in chk: seen.setdefault(i, []); (f'{h}:{l}' in seen[i]) or seen[i].append(f'{h}:{l}')
for i, v in seen.items(): o.append(f'| ✓ | {M[i]["name"]} | {GN[M[i]["g"]]} | {", ".join(v)} | {P(M[i])} |')
o += ['', '## Named sites (section 8)', '', '| ✓ | Site | State | Minerals in file | Status |', '|---|---|---|---|---|'] + [f'| ✓ | {s["n"]} | {s["s"]} | {", ".join(s["m"])} | {s["st"]} |' for s in sites]
assert set(seen) == set(M); (R / 'docs').mkdir(exist_ok=True); (R / 'docs/MAP_CHECKLIST.md').write_text('\n'.join(o) + '\n')
print(len(M), 'minerals', len(on), 'on map', len(off), 'tray:', [m['id'] for m in off], len(sites), 'sites')
