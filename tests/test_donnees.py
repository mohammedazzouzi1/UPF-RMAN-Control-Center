"""Tests isoles des donnees : classeur officiel et lots prepares, sans Oracle.  python tests/test_donnees.py"""
import collections, datetime as dt, hashlib, json, sys, tempfile, time
from decimal import Decimal as D
from pathlib import Path
WEB = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(WEB / 'donnees')); import classeur, preparer as P
r = []
def noter(nom, ok, detail=''): r.append(bool(ok)); print(('OK    ' if ok else 'ECHEC ') + nom + ('' if ok else ' | ' + str(detail)[:300]))

L = list(P.lire(P.source())); t = P.bilan(L)
noter('541 909 lignes, 25 900 factures, 4 372 clients, 4 070 produits : quatre comptes differents', (t['lignes'], t['factures'], t['clients'], t['produits']) == (541909, 25900, 4372, 4070), t)
noter('montant net exact en decimal', t['net'] == '9747747.934' and D(t['ventes']) + D(t['retours']) == D(t['net']), t)
a = P.anomalies(L); noter('anomalies conservees : sans client, annulations, quantites negatives, repetitions', (a['lignes sans client'], a['factures d annulation (C)'], a['lignes a quantite negative'], a['repetitions exactes conservees'], a['lignes rejetees']) == (135080, 3836, 10624, 5268, 0), a)
noter('identifiant stable : numero de ligne du classeur, unique et sans trou', [l[0] for l in L] == list(range(2, 541911)))
lots = P.repartir(L); lot = {f[0]: n for n, x in lots.items() for f in x['factures']}
noter('aucune facture coupee entre deux lots', sum(len(x['factures']) for x in lots.values()) == len(lot) == 25900 and all(lot[l[1]] == n for n, x in lots.items() for l in x['lignes']))
noter('lots chronologiques', max(f[1] for f in lots['A']['factures']) < '2011-11-01' <= min(f[1] for f in lots['B']['factures']) and max(f[1] for f in lots['B']['factures']) < '2011-12-01' <= min(f[1] for f in lots['C']['factures']))
vus = [set(), set()]; ok = True
for n in 'ABC':
    vus[0] |= {c[0] for c in lots[n]['clients']}; vus[1] |= {p[0] for p in lots[n]['produits']}
    ok &= all(f[2] is None or int(f[2]) in vus[0] for f in lots[n]['factures']) and all(l[2] in vus[1] for l in lots[n]['lignes'])
noter('chaque lot apporte ses clients et produits avant de les utiliser', ok and len(vus[0]) == 4372 and len(vus[1]) == 4070)
noter('casse et espaces des textes conserves', any(l[2] == '85123a' for l in L) and any(l[2] == '85123A' for l in L) and any(l[3] and l[3].endswith(' ') for l in L))
w = P.temoin(L); noter('facture temoin : derniere vente avec client, dans le lot C', w['numero'] == '581587' and w['lignes'] == 15 and w['montant'] == '249.45' and lot['581587'] == 'C', w)
noter('prix historique garde sur chaque ligne', len({l[6] for l in L if l[2] == '85123A'}) > 3)
with tempfile.TemporaryDirectory() as d:
    e1 = P.ecrire(Path(d), lots); m = json.loads((WEB / 'donnees' / 'lots' / 'manifeste.json').read_text(encoding='utf-8')) if (WEB / 'donnees' / 'lots' / 'manifeste.json').exists() else None
    noter('preparation relancee : memes fichiers, memes empreintes', m is None or m['fichiers'] == e1)
    faux = Path(d) / 'faux.zip'; faux.write_bytes(b'PK\x05\x06' + b'\0' * 18)
    try: P.source(faux); refuse = False
    except SystemExit: refuse = True
    noter('fichier fourni qui n est pas le classeur officiel : refuse', refuse)
mini = [(2, 'X1', 'P', None, 1, dt.datetime(2011, 10, 31, 23, 59), D(1), '7', 'France'), (3, 'X1', 'P', None, 1, dt.datetime(2011, 11, 1, 0, 1), D(1), '7', 'France')]
noter('facture a cheval sur deux mois : gardee entiere dans son premier lot', [len(P.repartir(mini)[n]['lignes']) for n in 'ABC'] == [2, 0, 0])
try: P.repartir(mini + [(4, 'X1', 'P', None, 1, dt.datetime(2011, 11, 1), D(1), '8', 'France')]); refuse = False
except ValueError: refuse = True
noter('facture avec deux clients : arret au lieu de choisir', refuse)
print('%d / %d' % (sum(r), len(r))); sys.exit(0 if all(r) else 1)
