"""Tests isoles des regles de validation : etats synthetiques, aucun acces a Oracle ni a Docker.  python tests/test_preuves.py"""
import copy, json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'backend'))
import preuves, surveillance

NOMS = ['Amine', 'Sara', 'Yassine', 'Imane', 'Omar', 'Nora']
J = '2026-12-27 '
JEUX = [dict(cle=218, niveau=0, etiquette='DEMO_N0', piece='/n0'), dict(cle=220, niveau=1, etiquette='DEMO_N1', piece='/n1')]
RESTORE = dict(operation='RESTORE PLUGGABLE DATABASE', statut='COMPLETED', debut=J + '12:01:00', fin=J + '12:01:03')
RECOVER = dict(operation='RECOVER PLUGGABLE DATABASE', statut='COMPLETED', debut=J + '12:01:10', fin=J + '12:01:12')
LUS = [dict(cle=218, heure=J + '11:59:00'), dict(cle=220, heure=J + '11:59:01')]
ALERTE = '''2026-12-27T12:00:24.1+01:00
XEPDB1(3):ALTER TABLESPACE tbs_rman ONLINE
2026-12-27T12:00:24.2+01:00
ORA-01157: cannot identify/lock data file 9 - see DBWR trace file
ORA-01110: data file 9: '/opt/oracle/oradata/XE/XEPDB1/tbs_rman01.dbf'
XEPDB1(3):ORA-1157 signalled during: ALTER TABLESPACE tbs_rman ONLINE...
'''
resultats = []


def clients(n=6): return [dict(id=i + 1, nom=NOMS[i], etape='x') for i in range(n)]


def etat(lignes=None, ligne='ONLINE', dbf='100', panne=None, hist=(), rec=0, lus=(), erreurs=(), alerte='', num=9, scn=1, jeux=JEUX):
    return dict(datafile=dict(scn=scn, num=num, cree=J + '11:00:00'), tablespace=dict(statut=ligne), utilisateur_demo=True, table_clients=True,
                fichiers=dict(dbf=bool(dbf), panne=bool(panne), inode_dbf=dbf, inode_panne=panne), historique=list(hist), a_recuperer=rec,
                clients=(clients() if lignes is None else lignes) if ligne == 'ONLINE' else None, erreurs_clients=list(erreurs), niveaux=[0, 1],
                jeux=copy.deepcopy(jeux), lectures=list(lus), base=dict(log_mode='ARCHIVELOG', open_mode='READ WRITE'),
                tentative=preuves.tentative_en_ligne(alerte, num, J + '12:00:05') if alerte else None)


def neuf(memoire=None):
    s = surveillance.Surveillance(); s.memoire = memoire or {}; s._sauver = lambda: None
    return s


def lire(s, heure, **k):
    e = etat(**k); s._scenario(e, J + heure); return e


def st(e, n): return e['etapes'][n - 1]['statut']


def noter(nom, ok, detail=''):
    ok = bool(ok); resultats.append(ok); print(('OK    ' if ok else 'ECHEC ') + nom + ('' if ok else ' | ' + str(detail)))


PERDU = dict(ligne='OFFLINE', dbf=None, panne='100')
def panne_complete(s, **k):
    """Scenario complet : renvoie l'etat verifie."""
    lire(s, '12:00:00', lus=LUS); lire(s, '12:00:20', **PERDU); lire(s, '12:00:26', **PERDU, erreurs=['ORA-00376: file 9 cannot be read at this time'], alerte=ALERTE)
    lire(s, '12:01:05', ligne='OFFLINE', dbf='200', panne='100', hist=[RESTORE], rec=1); lire(s, '12:01:15', ligne='OFFLINE', dbf='200', panne='100', hist=[RECOVER, RESTORE])
    return lire(s, '12:01:30', dbf='200', panne='100', hist=[RECOVER, RESTORE], **k)


# ---- 1. etapes validees sur preuve
s = neuf(); lire(s, '12:00:00'); e = lire(s, '12:00:20', ligne='OFFLINE', dbf=None)
noter('fichier absent sans autre preuve : 10, 12 et 13 a confirmer', [st(e, n) for n in (10, 12, 13)] == ['a_confirmer'] * 3, e['etapes'])
noter('la suite reste possible : prochaine etape 13, sans bloquer sur 10 et 12', e['prochaine'] == 13, e['prochaine'])
s = neuf(); e = lire(s, '12:00:00', lus=LUS[:1]); noter('etape 10 : niveau 0 seul relu -> a confirmer', st(e, 10) == 'a_confirmer' and 'niveau 1 (n° 220)' in e['etapes'][9]['raison'], e['etapes'][9])
e = lire(s, '12:00:02', lus=LUS); noter('etape 10 : les deux jeux relus -> validee', st(e, 10) == 'validee')
e = lire(s, '12:00:04'); noter('etape 10 : preuve conservee quand la vue Oracle est vide (redemarrage)', st(e, 10) == 'validee')
nouveau = JEUX + [dict(cle=230, niveau=1, etiquette='X', piece='/n1b')]
e = lire(s, '12:00:06', jeux=nouveau); noter('etape 10 : nouveau niveau 1 pas relu -> a confirmer', st(e, 10) == 'a_confirmer', e['etapes'][9])
s = neuf(); e = lire(s, '12:00:00', lus=[dict(cle=90, heure=J + '11:59:00'), dict(cle=91, heure=J + '11:59:00')]); noter('etape 10 : jeux d une ancienne demonstration refuses', st(e, 10) == 'attente')
s = neuf(); lire(s, '12:00:00'); lire(s, '12:00:20', ligne='OFFLINE'); e = lire(s, '12:00:40', ligne='OFFLINE', lus=[dict(l, heure=J + '12:00:30') for l in LUS]); noter('etape 10 : relecture apres la mise hors ligne refusee', st(e, 10) == 'a_confirmer')
s = neuf(); lire(s, '12:00:00'); e = lire(s, '12:00:20', **PERDU); noter('etape 12 : meme fichier renomme -> validee', st(e, 12) == 'validee')
s = neuf(); lire(s, '12:00:00'); e = lire(s, '12:00:20', ligne='OFFLINE', dbf=None, panne='77'); noter('etape 12 : ancien .PANNE d un autre fichier -> a confirmer', st(e, 12) == 'a_confirmer' and 'rien ne prouve' in e['etapes'][11]['raison'])
s = neuf(); lire(s, '12:00:00'); e = lire(s, '12:00:20', **PERDU, erreurs=['ORA-00376: file 9 cannot be read at this time']); noter('etape 13 : lecture refusee seule -> a confirmer, codes gardes', st(e, 13) == 'a_confirmer' and e['panne']['erreurs']['lecture']['lignes'])
e = lire(s, '12:00:26', **PERDU, alerte=ALERTE); noter('etape 13 : ONLINE refuse avec ORA-01157 -> validee', st(e, 13) == 'validee' and e['panne']['erreurs']['en_ligne']['heure'] == J + '12:00:24')
noter('etape 13 : ORA-01157 d un autre fichier refuse', preuves.tentative_en_ligne(ALERTE, 8, J + '12:00:05') is None)
noter('etape 13 : tentative d une ancienne demonstration refusee', preuves.tentative_en_ligne(ALERTE, 9, J + '12:30:00') is None)
s = neuf(); lire(s, '12:00:00'); e = lire(s, '12:00:20', ligne='OFFLINE', erreurs=['ORA-00376: file 9 cannot be read at this time']); noter('hors ligne avec fichier present : 12 et 13 en attente', st(e, 12) == st(e, 13) == 'attente')

# ---- 2. comparaison et reussite du scenario
s = neuf(); lire(s, '12:00:00', lignes=clients(4)); lire(s, '12:00:20', ligne='OFFLINE'); e = lire(s, '12:00:30', lignes=clients(4))
noter('4 clients, OFFLINE puis ONLINE sans perte : aucune verification', e['verification'] is None and st(e, 16) == 'attente' and st(e, 11) == 'attente' and e['panne'] is None)
s = neuf(); lire(s, '12:00:00'); lire(s, '12:00:20', ligne='OFFLINE'); e = lire(s, '12:00:30'); noter('6 clients sans perte ni RESTORE : aucune verification', e['verification'] is None)
s = neuf(); lire(s, '12:00:00', lignes=clients(5)); lire(s, '12:00:20', **PERDU); lire(s, '12:01:15', ligne='OFFLINE', dbf='200', panne='100', hist=[RECOVER, RESTORE]); e = lire(s, '12:01:30', lignes=clients(5), dbf='200', panne='100', hist=[RECOVER, RESTORE])
noter('reference de 5 clients : lignes identiques mais scenario non prouve', e['verification'] is None and e['comparaison']['differences'] == 0 and 'six clients' in e['manques'][0], e['manques'])
s = neuf(); e = panne_complete(s); noter('scenario complet : verifie, 16 etapes validees', e['verification'] and all(x['statut'] == 'validee' for x in e['etapes']) and e['prochaine'] is None, e['etapes'])
memoire = json.loads(json.dumps(s.memoire))
suite = dict(dbf='200', panne='100', hist=[RECOVER, RESTORE])
change = clients(); change[2]['nom'] = 'Autre'
e = lire(s, '12:05:00', lignes=change, **suite); noter('nom change, meme nombre de lignes : donnees modifiees', e['comparaison'] == dict(avant=6, apres=6, identiques=5, differences=1, modifie=True), e['comparaison'])
noter('bilan historique conserve et horodate', e['verification']['heure'] == J + '12:01:30' and len(e['verification']['apres']) == 6)
e = lire(s, '12:06:00', lignes=clients(5), **suite); noter('client supprime : 5 identiques sur 6', e['comparaison']['identiques'] == 5 and e['comparaison']['apres'] == 5 and e['comparaison']['modifie'])
e = lire(s, '12:07:00', lignes=clients() + [dict(id=7, nom='Z', etape='x')], **suite); noter('client ajoute : une difference', e['comparaison']['differences'] == 1 and e['comparaison']['modifie'])
e = lire(s, '12:08:00', **suite); noter('donnees remises a l identique : plus d alerte', not e['comparaison']['modifie'] and e['comparaison']['differences'] == 0)
s2 = neuf(memoire); e = lire(s2, '13:00:00', **suite); noter('reprise apres redemarrage : verification et preuves conservees', e['verification']['heure'] == J + '12:01:30' and all(x['statut'] == 'validee' for x in e['etapes']))
e = lire(s2, '13:10:00', ligne='OFFLINE', dbf='200', panne='100', hist=[RECOVER, RESTORE]); noter('nouvelle mise hors ligne : ancien succes non repris', e['verification'] is None and st(e, 16) == st(e, 14) == 'attente' and e['phase'] == 'hors_ligne' and e['bilans'] == [dict(heure=J + '12:01:30', clients=6)], (e['phase'], e['bilans']))
vide = etat(); vide.update(datafile=None, tablespace=None, clients=None, table_clients=False, utilisateur_demo=False, niveaux=[], jeux=[], fichiers=dict(dbf=False, panne=False))
s = neuf(memoire); n = s.memoire['session']; s._scenario(vide, J + '14:00:00'); noter('remise a zero : nouvelle session, aucune preuve gardee', s.memoire == {'session': n + 1} and vide['prochaine'] == 2 and vide['verification'] is None)
s = neuf(); lire(s, '12:00:00'); lire(s, '12:00:20', **PERDU); inverse = dict(RESTORE, debut=J + '12:01:20', fin=J + '12:01:22'); lire(s, '12:01:25', ligne='OFFLINE', dbf='200', panne='100', hist=[inverse, RECOVER]); e = lire(s, '12:01:30', dbf='200', panne='100', hist=[inverse, RECOVER])
noter('RECOVER avant le dernier RESTORE : pas de reussite', e['verification'] is None and st(e, 15) != 'validee', e['manques'])
s = neuf(); lire(s, '12:00:00'); e = lire(s, '12:01:05', **PERDU, hist=[RESTORE]); noter('RESTORE qui ne ramene pas notre fichier ignore', not e['panne']['restore'])
s = neuf(); lire(s, '12:00:00'); lire(s, '12:00:20', **PERDU); lire(s, '12:01:15', ligne='OFFLINE', dbf='200', panne='100', hist=[RECOVER, RESTORE]); e = lire(s, '12:01:30', dbf='200', panne='100', hist=[RECOVER, RESTORE], rec=1); noter('fichier encore a recuperer : pas de reussite', e['verification'] is None)

# ---- 3. chronometre : 10 s entre les deux observations
s = neuf(); lire(s, '12:00:00'); rapide = [dict(RECOVER, debut=J + '12:00:26', fin=J + '12:00:27'), dict(RESTORE, debut=J + '12:00:24', fin=J + '12:00:25')]
lire(s, '12:00:20', **PERDU); lire(s, '12:00:28', ligne='OFFLINE', dbf='200', panne='100', hist=rapide); e = lire(s, '12:00:30', dbf='200', panne='100', hist=rapide)
sec = lambda h: sum(int(x) * k for x, k in zip(h[11:].split(':'), (3600, 60, 1)))
noter('chronometre : 10 s, sans la marge de recherche', sec(e['verification']['heure']) - sec(e['panne']['observe']) == 10 and e['panne']['heure'] == J + '12:00:05', e['panne'])
# ---- bouton « Verifier l'integrite » : resultat du controle actuel, jamais d'un ancien succes
import labo, operations
labo.sqlplus = lambda lignes, sortie, tolerer=False: 0
operations.time.sleep = lambda s: None
def bouton(e):
    class S: etat = e; memoire = {'session': 1}; version = 0
    S.reveil = S.demande_session = None
    import threading; s_ = S(); s_.verrou = threading.Condition(); s_.reveil = threading.Event()
    x = operations.Executeur(s_); x.journal = []; x._signaler = lambda: None
    ecrire, operations.labo.DATA = operations.labo.DATA, Path(__import__('tempfile').mkdtemp()); x.verrou.acquire()
    t = dict(lignes=[], operation='verifier_donnees', session=1); x._executer(operations.OPS['verifier_donnees'], t); operations.labo.DATA = ecrire
    return t['statut'], t['lignes'][-1]
s = neuf(); e = panne_complete(s); noter('bouton verifier : scenario prouve -> reussie', bouton(e)[0] == 'réussie', bouton(e))
e = lire(s, '12:05:00', lignes=clients(5), **suite); r = bouton(e); noter('bouton verifier : donnees changees depuis -> echec explique', r[0] == 'échec' and 'modifiées depuis la vérification de 12:01:30' in r[1] and '5 lignes identiques sur 6' in r[1], r)
s = neuf(); lire(s, '12:00:00', lignes=clients(5)); lire(s, '12:00:20', **PERDU); lire(s, '12:01:15', ligne='OFFLINE', dbf='200', panne='100', hist=[RECOVER, RESTORE]); r = bouton(lire(s, '12:01:30', lignes=clients(5), **suite)); noter('bouton verifier : lignes identiques mais scenario incomplet -> echec explique', r[0] == 'échec' and 'non prouvée' in r[1], r)
print('%d / %d' % (sum(resultats), len(resultats))); sys.exit(0 if all(resultats) else 1)
