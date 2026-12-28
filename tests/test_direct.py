"""Supervision en direct : regles pures, sans Oracle. Le journal d'alerte est un vrai extrait.  python tests/test_direct.py"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'backend'))
import direct as d
n = 0


def ok(nom, x):
    global n
    if not x: sys.exit('ECHEC ' + nom)
    n += 1; print('OK  ' + nom)


ALERTE = """2026-12-28T19:02:33.603444+01:00
ALTER SYSTEM ARCHIVE LOG
2026-12-28T19:02:33.641581+01:00
Thread 1 advanced to log sequence 38 (LGWR switch),  current SCN: 5701560
2026-12-28T19:02:36.477496+01:00
NET  (PID:3734): Archived Log entry 34 added for B-1143830636.T-1.S-37 ID 0x7b06b44ca82c LAD:1 [krse.c:4933]
2026-12-28T19:03:58.745685+01:00
XEPDB1(3):ALTER TABLESPACE tbs_ventes OFFLINE IMMEDIATE
XEPDB1(3):Completed: ALTER TABLESPACE tbs_ventes OFFLINE IMMEDIATE
2026-12-28T19:04:25.032694+01:00
XEPDB1(3):ALTER TABLESPACE tbs_ventes ONLINE
ORA-01157: cannot identify/lock data file 13 - see DBWR trace file
XEPDB1(3):ORA-1157 signalled during: ALTER TABLESPACE tbs_ventes ONLINE...
2026-12-28T19:04:40.957425+01:00
XEPDB1(3):Full restore complete of datafile 13 /opt/oracle/oradata/XE/XEPDB1/ventes01.dbf.  Elapsed time: 0:00:04
2026-12-28T19:04:54.449975+01:00
XEPDB1(3):Incremental restore complete of datafile 13 /opt/oracle/oradata/XE/XEPDB1/ventes01.dbf
2026-12-28T19:04:55.534202+01:00
Recovery of Online Redo Log: Thread 1 Group 1 Seq 37 Reading mem 0
2026-12-28T19:04:55.575663+01:00
Recovery of Online Redo Log: Thread 1 Group 2 Seq 38 Reading mem 0
.... (PID:4562): Media Recovery Complete [dbsdrv.c:15046]
2026-12-28T19:12:01.000000+01:00
XEPDB1(3):Completed: ALTER TABLESPACE tbs_ventes ONLINE
"""
f, h = d.lire_alerte(ALERTE)
ok('journal d alerte : dix faits, dans l ordre', [x[0] for x in f] == ['archive_cmd', 'archive', 'hors_ligne', 'ora_en_ligne', 'restore', 'niveau1', 'redo', 'redo', 'recover_fin', 'en_ligne'])
ok('sequences et heures reelles', f[1][2] == '37' and f[6][2] == '37' and f[4][1] == '2026-12-28 19:04:40' and h.endswith('19:12:01'))
a, h1 = d.lire_alerte(ALERTE[:700]); b, _ = d.lire_alerte(ALERTE[700:], h1)
ok('une commande lancee mais refusee n est pas une remise en ligne', sum(x[0] == 'en_ligne' for x in f) == 1)
ok('autre tablespace ou autre fichier : ignore', not d.lire_alerte('2026-12-28T19:00:00.0+01:00\nCompleted: ALTER TABLESPACE users OFFLINE\nFull restore complete of datafile 12 /x/tbs_rman01.dbf.  Elapsed time: 0:00:01')[0])

ok('panne en cours : vraie heure de la coupure, meme si l application est ouverte apres', d.coupure(f[:9]) == '2026-12-28 19:03:58' and d.coupure(f) is None and d.coupure([]) is None)
R = dict(heure='2026-12-28 19:04:50', operations=[], io=[], longues=[], transactions=[], scripts=[], exportees=[], alerte=[])
rel = lambda **k: dict(R, **k)
ok('rien ne tourne : aucune operation', d.en_cours(R) is None)
op = lambda o: [dict(recid=9, operation=o, objet=None, debut='2026-12-28 19:04:48')]
c = d.en_cours(rel(operations=op('RESTORE')))
ok('RESTORE tape au terminal : vu, sans pourcentage invente', c['cle'] == 'restore' and c['origine'] == 'terminal' and c['progres'] is None and c['depuis'] == 2)
c = d.en_cours(rel(operations=op('BACKUP'), io=[dict(i=9, type='OUTPUT', fichier='/x/o1_mf_nnnd1_V3_N1_a_.bkp', octets=5, total=None), dict(i=9, type='INPUT', fichier='/x/ventes01.dbf', octets=50, total=200)]))
ok('niveau lu dans le vrai nom de la piece, progression lue dans Oracle', c['cle'] == 'n1' and c['progres'] == dict(fait=50, total=200, unite='octets', source='v$backup_async_io'))
ok('niveau inconnu : simplement BACKUP', d.en_cours(rel(operations=op('BACKUP')))['cle'] == 'backup')
ok('sauvegarde du control file et LIST : pas une etape', d.en_cours(rel(operations=op('CONTROL FILE AND SPFILE AUTOBACK'))) is None and d.en_cours(rel(operations=op('LIST'))) is None)
ok('VALIDATE n est jamais pris pour un RESTORE', d.en_cours(rel(operations=op('RESTORE VALIDATE')))['cle'] == 'valider')
recov = lambda *n: [dict(recid=i, operation=x, objet=None, debut='2026-12-28 19:04:48') for i, x in enumerate(('RECOVER PLUGGABLE DATABASE',) + n)]
c = d.en_cours(rel(operations=recov('INCREMENTAL BACKUP RESTORE'))); z = d.en_cours(rel(operations=recov('RESTORING AND APPLYING LOGS'))); e = d.en_cours(rel(operations=op('RECOVER'), alerte=[('niveau1', '2026-12-28 19:04:49', '')]))
ok('RECOVER : niveau 1, puis journaux seulement apres la preuve', c['detail'] == 'Application du niveau 1' and e['detail'] == z['detail'] == 'Rejeu des journaux redo' and c['cle'] == z['cle'] == 'recover')
ok('operation inconnue : jamais presentee comme un BACKUP', d.en_cours(rel(operations=op('VERIFYING FILES FOR RECOVERY'))) is None and d.en_cours(rel(operations=op('CROSSCHECK'))) is None)
ok('noms reels des operations sur une PDB', d.en_cours(rel(operations=op('BACKUP PLUGGABLE DATABASE')))['cle'] == 'backup' and d.en_cours(rel(operations=op('RESTORE PLUGGABLE DATABASE')))['cle'] == 'restore')
t = dict(operation='v3_restore', statut='en cours', debut='2026-12-28 19:04:47')
ok('bouton de l interface : origine interface', d.en_cours(rel(operations=op('RESTORE')), t)['origine'] == 'interface' and d.en_cours(rel(operations=op('RECOVER')), t)['origine'] == 'terminal')
c = d.en_cours(rel(transactions=[dict(debut='2026-12-28 19:04:49', undo=1200, sql="INSERT INTO BOUTIQUE.LIGNES SELECT * FROM X EXTERNAL MODIFY (LOCATION ('B_lignes.csv'))")]))
ok('lot en cours : transaction ouverte, pas validee', c['cle'] == 'lot_B' and 'pas encore validée' in c['detail'])
c = d.en_cours(rel(scripts=[dict(age=12, args='bash /labo/scripts/v3/comparer.sh'), dict(age=1, args="awk -F| -v av=gzip -dc x -v t=lignes BEGIN")], exportees=[]))
ok('comparaison : vraie table en cours', c['cle'] == 'comparer' and c['table'] == 'lignes' and c['progres']['fait'] == 3 and c['depuis'] == 12)

ref = dict(session=3, heure='2026-12-28 19:03:01', scn=5, tables={k: dict(lignes=541909 if k == 'lignes' else 3, sha256='a') for k in d.TABLES})
imp = lambda h, l, k: dict(session=3, heure=h, scn=1, lignes=l, factures=k, clients=1, produits=1)
V = dict(session=dict(id=3, debut='2026-12-28 18:59:00', scn=1), imports=dict(A=imp('2026-12-27 10:00:00', 431673, 21423), B=imp('2026-12-28 18:59:42', 84711, 3462), C=imp('2026-12-28 19:02:33', 25525, 1015)),
         jeux=[dict(cle=124, niveau=0, etiquette='V3_N0', octets=74743808, fin='2026-12-28 18:59:34', relu='2026-12-28 19:03:30'), dict(cle=126, niveau=1, etiquette='V3_N1', octets=11395072, fin='2026-12-28 18:59:52', relu=None)],
         sequences=[dict(sequence=37, relu=None)], reference=ref, comparaison=None, panne=None, tableau=None, lu=None)
det = dict(jeux={'124': dict(debut='x', duree=3), '126': dict(debut='x', duree=1)}, journaux={'37': '2026-12-28 19:02:34'})
E = lambda **k: dict(session='V3-3', v3=dict(V, **k), historique=[])
cles = lambda l: [x['cle'] for x in d.trier(l)]
l = d.evenements(E(), f, det)
ok('avant la panne : ordre reel des evenements', cles(l) == ['session', 'n0:124', 'lot_B', 'n1:126', 'lot_C', 'archive:37', 'reference', 'lu:124'])
x = {y['cle']: y for y in l}
ok('taille, duree et sequence viennent des mesures', x['n0:124']['octets'] == 74743808 and x['n0:124']['duree'] == 3 and x['archive:37']['sequence'] == 37 and x['archive:37']['exacte'] and '84\u202f711' in x['lot_B']['resultat'])
ok('aucune panne annoncee sans fait', not any(y['type'] in ('hors_ligne', 'panne', 'restore', 'recover') for y in l))
P = dict(observe='2026-12-28 19:03:59', perdu=True, renomme='2026-12-28 19:04:12', erreurs=dict(en_ligne=dict(heure='2026-12-28 19:04:25', lignes=['ORA-01157: x', 'ORA-01110: y'])))
l = d.evenements(E(panne=P), f, dict(det, panne_ctime='2026-12-28 19:04:11')); x = {y['cle']: y for y in l}
ok('panne : commande exacte, heure du renommage, erreur attendue', x['hors_ligne']['exacte'] and x['hors_ligne']['commande'].endswith('OFFLINE IMMEDIATE;') and x['panne']['heure'].endswith('19:04:11') and x['ora_en_ligne']['statut'] == 'attendue' and 'ORA-01157 ; ORA-01110' == x['ora_en_ligne']['resultat'])
ok('RESTORE et RECOVER absents tant qu Oracle ne les donne pas', 'restore' not in x and 'recover' not in x)
P2 = dict(P, restore='2026-12-28 19:04:35', restore_fin='2026-12-28 19:04:44', recover='2026-12-28 19:04:53', recover_fin='2026-12-28 19:04:55')
x = {y['cle']: y for y in d.evenements(E(panne=P2), f, det)}
ok('RECOVER en deux temps, avec les vraies sequences', x['recover_n1']['heure'].endswith('19:04:54') and x['recover_redo']['sequences'] == [37, 38] and x['restore']['duree'] == 9)
ok('fichier recupere mais hors ligne : ni ventes accessibles, ni facture retrouvee', 'en_ligne' not in x and 'temoin' not in x)
P3 = dict(P2, retour='2026-12-28 19:12:02')
x = {y['cle']: y for y in d.evenements(E(panne=P3, tableau=dict(temoin=None), lu='2026-12-28 19:12:03'), f, det)}
ok('en ligne sans facture relue : facture pas annoncee', 'en_ligne' in x and x['en_ligne']['exacte'] and 'temoin' not in x)
x = {y['cle']: y for y in d.evenements(E(panne=P3, tableau=dict(temoin=dict(lignes=[0] * 15)), lu='2026-12-28 19:12:03'), f, det)}
ok('facture relue : annoncee', x['temoin']['resultat'].startswith('15 lignes'))
comp = lambda k: dict(session=3, heure='2026-12-28 19:13:00', differences=k, tables={t: dict(reference=5, identiques=5 - k, modifiees=k, manquantes=0, ajoutees=0) for t in d.TABLES})
g = lambda k: next(y for y in d.evenements(E(panne=P3, comparaison=comp(k)), f, det) if y['type'] == 'comparer')
ok('comparaison : reussite seulement avec zero difference', g(0)['statut'] == 'termine' and g(2)['statut'] == 'erreur')
ok('comparaison d une autre session : ignoree', not any(y['type'] == 'comparer' for y in d.evenements(E(panne=P3, comparaison=dict(comp(0), session=2)), f, det)))
j = [dict(id='1', session='V3-3', operation='v3_niveau0', debut='2026-12-28 18:59:30', duree=5, statut='réussie', lignes=[], titre='x')]
x = {y['cle']: y for y in d.evenements(E(), f, det, j)}
ok('origine : interface pour le bouton, terminal pour le reste', x['n0:124']['origine'] == 'interface' and x['n1:126']['origine'] == 'terminal')
h = dict(E(), historique=[dict(operation='BACKUP', statut='FAILED', debut='2026-12-28 19:00:00', fin='x')])
ok('echec RMAN : visible en erreur', any(y['cle'].startswith('echec') and y['statut'] == 'erreur' for y in d.evenements(h, f, dict(det, echecs={'2026-12-28 19:00:00': ['RMAN-03009: failure']}))))
ok('pas de session : journal vide', d.evenements(dict(v3=dict(session=None)), f, det) == [])
q = d.sql_etat(scn=5700151)
ok('releve d une sauvegarde : lecture au SCN de cette sauvegarde, lecture seule', q.count('as of scn 5700151') == 7 and q.startswith('select ') and not any(x in q.lower() for x in ('insert', 'update', 'delete', 'alter')))
i3 = dict(A=dict(scn_fin=10), B=dict(scn_fin=30), C=dict(scn_fin=50))
ok('lots presents dans chaque sauvegarde : A, puis A et B, jamais C', d.lots_au(i3, 20) == ['A'] and d.lots_au(i3, 40) == ['A', 'B'] and d.lots_au(dict(A=dict(scn_fin=None)), 99) == [])
z = d.Releves(); z.memoire = dict(session=3, etats={'124': {}}); lances = []
z._lire = lambda *a: lances.append([j['cle'] for j in a[1]])
E2 = lambda ph: dict(phase=ph, v3=dict(session=dict(id=3), imports=i3, jeux=[dict(cle=124, scn=20), dict(cle=126, scn=40)]))
z.completer(E2('panne')); z.completer(E2('recupere')); z.completer(E2('hors_ligne'))
ok('tablespace hors ligne : aucune lecture lancee', not lances and not z.occupe)
z.completer(E2('normal')); __import__('time').sleep(0.1)
ok('en ligne : seule la sauvegarde pas encore relevee est lue', lances == [[126]])
ok('releves d une autre session : jamais montres', z.etats(4) == {} and '124' in z.etats(3))
import datetime as dt, horloge, entreprise, operations
pc = dt.datetime(2026, 12, 28, 18, 4, 58)
ok('Oracle a une heure de plus : ecart mesure, quelques secondes ignorees', horloge.mesurer('2026-12-28 19:04:55', pc) == 60 and horloge.afficher('2026-12-28 19:04:55') == '2026-12-28 18:04:55')
ok('affichage juste au passage de minuit, valeur vide conservee', horloge.afficher('2026-12-29 00:30:00') == '2026-12-28 23:30:00' and horloge.afficher(None) is None)
ok('horloges d accord : aucune conversion', horloge.mesurer('2026-12-28 18:04:51', pc) == 0 and horloge.afficher('2026-12-28 19:04:55') == '2026-12-28 19:04:55')
Go = 1024 ** 3
def etat_fra(utilise, limite=20, disque=50, lots='A'): return dict(phase='normal', scenario='entreprise', disque_libre=disque, fra=dict(limite=limite * Go, utilise=int(utilise * Go)), v3=dict(identite=None, imports={l: 1 for l in lots}, fichiers=dict(dbf=True, panne=False), panne=None, reference=None, etapes=[dict(statut='validee')] * 14))
refus = lambda **k: entreprise.empechement('n0', etat_fra(**k))
ok('FRA de 20 Go : 8,1 et 19 Go utilises acceptes, presque pleine refusee', refus(utilise=8.1) is None and refus(utilise=19) is None and 'presque pleine' in refus(utilise=19.6))
ok('ancienne FRA de 10 Go : meme regle', refus(utilise=8.1, limite=10) is None and 'presque pleine' in refus(utilise=9.6, limite=10))
ok('disque du PC presque plein : sauvegarde refusee, meme si la FRA a de la place', 'Disque du PC' in refus(utilise=8.1, disque=2) and refus(utilise=8.1, disque=3) is None)
ici = Path(__file__).resolve().parents[1]
m = lambda s: [dict(Destination='/labo/resultats', Source=s)]
ok('dossier de resultats : celui du conteneur, meme dans une autre copie', entreprise.dossier_resultats(m('/run/desktop/mnt/host/%s/%s' % (ici.drive[0].lower(), (ici / 'resultats').as_posix()[3:]))) == ici / 'resultats' / 'v3' and entreprise.dossier_resultats(m('/x/absent')) == ici / 'resultats' / 'v3')
print(n, 'verifications reussies')
