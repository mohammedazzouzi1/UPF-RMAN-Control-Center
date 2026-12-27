"""Tests isoles du mode Entreprise : faits synthetiques, aucun acces a Oracle ni a Docker.  python tests/test_preuves_v3.py"""
import copy, json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'backend'))
import entreprise, preuves, preuves_v3 as pv

J = '2026-12-28 '
S1 = dict(id=1, debut=J + '09:00:00', scn=100)
A, B, C = (dict(session=1, heure=J + h, scn=s, scn_fin=s + 5, clients=1, produits=1, factures=1, lignes=1) for h, s in (('08:00:00', 50), ('09:02:00', 210), ('09:04:00', 410)))
N0 = dict(cle=13, niveau=0, scn=200, etiquette='V3_N0', piece='/n0'); N1 = dict(cle=15, niveau=1, scn=300, etiquette='V3_N1', piece='/n1')
JX = [dict(sequence=6, premier=250, suivant=380), dict(sequence=7, premier=380, suivant=500)]
LUS = [dict(cle=13, heure=J + '09:06:00'), dict(cle=15, heure=J + '09:06:01')]; SEQ = [dict(sequence=6, heure=J + '09:06:02'), dict(sequence=7, heure=J + '09:06:02')]
REF = dict(session=1, heure=J + '09:05:00', scn=430)
OP = lambda o, d, f, n=False: dict(operation=o, statut='COMPLETED', debut=J + d, fin=J + f, notre_fichier=n)
RES, REC = OP('RESTORE PLUGGABLE DATABASE', '09:10:30', '09:10:34', True), OP('RECOVER PLUGGABLE DATABASE', '09:10:40', '09:10:43')
TAB = lambda **k: {t: dict(reference=10, identiques=10, modifiees=0, manquantes=k.get(t, 0), ajoutees=0) for t in ('clients', 'produits', 'factures', 'lignes', 'imports')}
COMP = dict(session=1, heure=J + '09:11:20', differences=0, tables=TAB())
E1, E2 = dict(lignes='10-1'), dict(lignes='10-2')
resultats = []


def faits(**k):
    r = dict(base=dict(log_mode='ARCHIVELOG', open_mode='READ WRITE'), identite=True, tablespace=dict(statut='ONLINE'), datafile=dict(num=13, scn=7), fichiers=dict(dbf=True, panne=False, inode_dbf='5', inode_panne=None),
             session=S1, imports=dict(A=A, B=B, C=C), jeux=[N0, N1], sauvegardes_fichier=[N0, N1], lectures=LUS, journaux=JX, journaux_relus=SEQ, historique=[], a_recuperer=0, reference=REF, comparaison=None, empreinte=E1)
    r.update(copy.deepcopy(k)); return r


HORS = dict(tablespace=dict(statut='OFFLINE'), session=None, imports=None, empreinte=None)
PERDU = dict(HORS, fichiers=dict(dbf=False, panne=True, inode_dbf=None, inode_panne='5'))
REVENU = dict(fichiers=dict(dbf=True, panne=True, inode_dbf='9', inode_panne='5'))
TENT = dict(heure=J + '09:10:20', lignes=['ORA-01157: cannot identify/lock data file 13'])


def lire(m, h, **k):
    r = faits(**k); ph = pv.avancer(m, r, J + h); e = pv.etapes(m, r, ph)
    return ph, ''.join({'validee': 'V', 'a_confirmer': '?', 'attente': '.'}[x['statut']] for x in e), e, r


def noter(nom, ok, detail=''):
    ok = bool(ok); resultats.append(ok); print(('OK    ' if ok else 'ECHEC ') + nom + ('' if ok else ' | ' + str(detail)))


def jusqu_a_la_panne(m, **k):
    lire(m, '09:07:00', **k); lire(m, '09:10:00', **dict(HORS, **k)); return lire(m, '09:10:21', **dict(PERDU, tentative=TENT, erreurs_lecture=['ORA-00376: file 13'], **k))


def complet(m, comp=COMP, **k):
    jusqu_a_la_panne(m, **k); lire(m, '09:10:36', **dict(HORS, **REVENU, historique=[RES], a_recuperer=1, **k)); lire(m, '09:10:45', **dict(HORS, **REVENU, historique=[REC, RES], **k))
    lire(m, '09:11:00', **dict(REVENU, historique=[REC, RES], **k)); return lire(m, '09:11:22', **dict(REVENU, historique=[REC, RES], comparaison=comp, **k))


m = {}; ph, s, e, r = complet(m); noter('parcours complet : 14 etapes prouvees', s == 'V' * 14 and pv.prochaine(e) is None, (s, [x for x in e if x['raison']]))
b = pv.bilan(m, r); noter('durees : indisponibilite 60 s, RESTORE 4 s, RECOVER 3 s, aucune marge ajoutee', (b['duree_indisponible'], b['restore'], b['recover'], b['duree_totale']) == (60, 4, 3, 80), b)
noter('objectifs, durees et pertes separes', b['objectifs']['rto'] == 600 and b['perte'] == dict(factures=0, lignes=0, clients=0, produits=0) and not b['modifie'])
ph, s, e, r = lire(m, '09:20:00', **dict(REVENU, historique=[REC, RES], comparaison=COMP, empreinte=E2)); noter('donnee modifiee a nombre de lignes constant : signalee, bilan date conserve', pv.bilan(m, r)['modifie'] and m['verifie']['heure'] == COMP['heure'])
m2 = json.loads(json.dumps(m)); ph, s, e, r = lire(m2, '10:00:00', **dict(REVENU, comparaison=COMP, lectures=[], journaux_relus=[])); noter('reprise apres redemarrage : preuves conservees', s == 'V' * 14, s)
S2 = dict(id=2, debut=J + '10:05:00', scn=600); ph, s, e, r = lire(m2, '10:05:02', session=S2, imports=dict(A=A), reference=None, comparaison=None)
noter('nouvelle session : aucune preuve ancienne ne compte', s == 'V' + '.' * 13 and pv.prochaine(e) == 2 and not m2.get('verifie') and not m2.get('panne'), s)
m = {}; ph, s, e, r = lire(m, '09:07:00', reference=None, lectures=[], journaux_relus=[]); noter('avant relecture : etapes 6 et 7 en attente', s == 'VVVVV.........', s)
m = {}; ph, s, e, r = lire(m, '09:07:00', lectures=LUS[:1]); noter('niveau 1 pas relu : a confirmer, numero cite', s[6] == '?' and 'niveau 1 (n° 15)' in e[6]['raison'], e[6])
m = {}; ph, s, e, r = lire(m, '09:07:00', journaux_relus=SEQ[:1]); noter('un journal pas relu : a confirmer, sequence citee', s[6] == '?' and 'journal 7' in e[6]['raison'], e[6])
noter('journal manquant au milieu : indisponible', pv.journaux_necessaires([dict(sequence=6, premier=250, suivant=380), dict(sequence=8, premier=450, suivant=500)], 300, 415) is None)
noter('journaux : seulement ceux qui couvrent niveau 1 -> lot C', pv.journaux_necessaires(JX + [dict(sequence=5, premier=10, suivant=250), dict(sequence=8, premier=500, suivant=600)], 300, 415) == [6, 7])
m = {}; ph, s, e, r = lire(m, '09:07:00', journaux=JX[:1]); noter('lot C pas encore archive : a confirmer', s[4] == '?' and 'archivé' in e[4]['raison'], e[4])
tard = dict(cle=17, niveau=1, scn=450); m = {}; ph, s, e, r = lire(m, '09:07:00', jeux=[N0, N1, tard], sauvegardes_fichier=[N0, N1, tard]); noter('sauvegarde faite apres le lot C : la preuve est refusee', s[4] == '?' and s[3] == '?', (s, e[4]['raison']))
m = {}; ph, s, e, r = lire(m, '09:07:00', jeux=[dict(N0, scn=230), N1]); noter('niveau 0 fait apres le lot B : a confirmer', s[1] == '?', s)
m = {}; ph, s, e, r = lire(m, '09:07:00', jeux=[dict(N0, scn=60), dict(N1, scn=70)]); noter('sauvegardes d une ancienne session ignorees', s[1] == s[3] == '.', s)
m = {}; ph, s, e, r = lire(m, '09:07:00', reference=dict(REF, scn=405)); noter('reference figee avant la fin du lot C : a confirmer', s[5] == '?', s)
m = {}; ph, s, e, r = lire(m, '09:07:00', reference=dict(REF, session=9)); noter('reference d une autre session ignoree', s[5] == '.', s)
m = {}; ph, s, e, r = lire(m, '09:07:00', identite=False); noter('identite pas confirmee : etape 1 a confirmer', s[0] == '?')
m = {}; ph, s, e, r = jusqu_a_la_panne(m); noter('panne : etapes 8, 9 et 10 prouvees', s == 'VVVVVVVVVV....' and ph == 'panne', s)
m = {}; lire(m, '09:07:00'); ph, s, e, r = lire(m, '09:10:21', **dict(PERDU, fichiers=dict(dbf=False, panne=True, inode_dbf=None, inode_panne='77'), erreurs_lecture=['ORA-00376: file 13'])); noter('.PANNE inconnu et ONLINE pas tente : 9 et 10 a confirmer', s[8:10] == '??' and pv.prochaine(e) == 10, (s, pv.prochaine(e)))
m = {}; lire(m, '09:07:00'); lire(m, '09:10:00', **HORS); ph, s, e, r = lire(m, '09:10:30', comparaison=COMP); noter('OFFLINE puis ONLINE sans perte : aucune reussite', '.' * 7 == s[7:] and not m.get('verifie'), s)
m = {}; jusqu_a_la_panne(m); ph, s, e, r = lire(m, '09:10:36', **dict(HORS, **REVENU, historique=[dict(RES, notre_fichier=False)])); noter('RESTORE d un autre fichier ignore', s[10] == '.', s)
m = {}; jusqu_a_la_panne(m); inverse = [dict(RES, debut=J + '09:10:50', fin=J + '09:10:55'), REC]; ph, s, e, r = lire(m, '09:11:00', **dict(REVENU, historique=inverse, comparaison=dict(COMP, heure=J + '09:12:00'))); noter('RECOVER avant RESTORE : pas de reussite', not m.get('verifie') and s[11] == '.', s)
m = {}; ph, s, e, r = complet(m, dict(COMP, differences=3, tables=TAB(factures=1, lignes=2))); noter('differences : reprise pas prouvee, nombre cite', not m.get('verifie') and s[13] == '?' and '3 différence' in e[13]['raison'], (s, e[13]))
m = {}; ph, s, e, r = complet(m, dict(COMP, heure=J + '09:08:00')); noter('comparaison faite avant la remise en ligne : ignoree', not m.get('verifie') and s[13] == '?', s)
m = {}; ph, s, e, r = complet(m, dict(COMP, session=0)); noter('comparaison d une autre session : ignoree', not m.get('verifie'), s)
m = {}; lire(m, '09:07:00'); ph, s, e, r = lire(m, '09:07:05', tablespace=None, datafile=None, session=None, imports=None); noter('boutique absente : memoire videe', ph == 'absent' and m == {})

# ---- garde-fous des boutons
def etat(m, h='09:07:00', **k):
    ph, s, e, r = lire(m, h, **k); return dict(phase=ph, rman_en_cours=False, fra=dict(limite=10e9, utilise=2e9), v3=dict(identite=None if r['identite'] else 'volume inconnu', imports=m.get('imports'), panne=pv._panne(m), etapes=e, fichiers=r['fichiers'], reference=m.get('reference')))
g = entreprise.empechement
x = etat({}); noter('tout est pret : hors ligne permis, lots refuses', g('hors_ligne', x) is None and g('lot_c', x) and g('n0', x), g('hors_ligne', x))
x = etat({}, identite=False); noter('identite inconnue : toutes les actions refusees', all('refusée' in (g(b, x) or '') for b in ('n0', 'panne', 'restore', 'session', 'lot_b')))
m = {}; jusqu_a_la_panne(m); x = etat(m, '09:10:23', **PERDU); noter('pendant la panne : aucun import, RESTORE permis', all('RESTORE et RECOVER' in g(b, x) for b in ('lot_a', 'lot_b', 'lot_c')) and g('restore', x) is None and g('n1', x))
m = {}; complet(m); x = etat(m, '09:12:00', **dict(REVENU, comparaison=COMP)); noter('apres la reprise : import toujours interdit, deuxieme panne refusee', 'RESTORE' in g('lot_c', x) and 'nouvelle démonstration' in g('hors_ligne', x) and g('session', x) is None)
x = etat({}); x['fra'] = dict(limite=10e9, utilise=9.6e9); noter('FRA presque pleine : sauvegarde refusee', 'presque pleine' in g('n1', x))
x = etat({}, reference=None); noter('sans reference : panne refusee', g('hors_ligne', x))
print('%d / %d' % (sum(resultats), len(resultats))); sys.exit(0 if all(resultats) else 1)
