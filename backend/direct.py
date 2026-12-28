"""Supervision en direct (V3.1). Une sonde legere lit Oracle chaque seconde ; rien n'est invente.

Trois sources reelles, jamais une simulation :
  - Oracle : v$rman_status, v$backup_async_io, v$session_longops, v$transaction, v$log, v$datafile ;
  - le journal d'alerte d'Oracle, qui date chaque commande importante ;
  - le conteneur : fichiers presents, scripts du laboratoire en cours.
La validation des etapes reste dans preuves_v3.py : ce module observe et explique, il ne valide rien.
"""
import datetime as dt, json, queue, re, subprocess, threading, time
import labo
import entreprise
import horloge
from session import Session, ErreurOracle

DBF, PANNE = '/opt/oracle/oradata/XE/XEPDB1/ventes01.dbf', '/opt/oracle/oradata/XE/XEPDB1/ventes01.PANNE'
MEMOIRE, ETATS = labo.DATA / 'direct_v3.json', labo.DATA / 'etats_v3.json'
FIN = '__FIN_SONDE__'
H = "to_char(%s,'YYYY-MM-DD HH24:MI:SS')"
TABLES = ('clients', 'produits', 'factures', 'lignes', 'imports')
nb = lambda n: f'{int(n):,}'.replace(',', '\u202f')
mo = lambda o: f'{o / 1048576:.1f}'.replace('.', ',') + ' Mo'
K = lambda k, *c: "json_object('k' value '%s', %s returning varchar2(4000))" % (k, ', '.join("'%s' value %s" % x for x in c))
sec = lambda a, b: int((dt.datetime.fromisoformat(b) - dt.datetime.fromisoformat(a)).total_seconds())


# ---------------------------------------------------------------- lecture du journal d'alerte (fonction pure)
MOTIFS = [
    ('archive_cmd', re.compile(r'^(ALTER SYSTEM ARCHIVE LOG.*)', re.I)),
    ('archive', re.compile(r'Archived Log entry \d+ added for \S*T-1\.S-(\d+)')),
    ('hors_ligne', re.compile(r'^Completed: (ALTER TABLESPACE "?tbs_ventes"? OFFLINE.*)', re.I)),
    ('en_ligne', re.compile(r'^Completed: (ALTER TABLESPACE "?tbs_ventes"? ONLINE.*)', re.I)),
    ('ora_en_ligne', re.compile(r'^ORA-0*1157 signalled during: (ALTER TABLESPACE "?tbs_ventes"? ONLINE)', re.I)),
    ('restore', re.compile(r'^Full restore complete of datafile \d+ \S*ventes01\.dbf\.?\s+Elapsed time: (\S+)')),
    ('niveau1', re.compile(r'^Incremental restore complete of datafile \d+ \S*ventes01\.dbf')),
    ('redo', re.compile(r'^Recovery of Online Redo Log: Thread 1 Group \d+ Seq (\d+)')),
    ('redo_archive', re.compile(r'^Media Recovery Log \S*o1_mf_1_(\d+)_\S+')),
    ('recover_fin', re.compile(r'Media Recovery Complete')),
]
HORODATE = re.compile(r'^(\d{4}-\d\d-\d\d)T(\d\d:\d\d:\d\d)')


def lire_alerte(texte, heure=None):
    """Transforme les lignes du journal d'alerte en faits dates : [(type, heure, detail)]. Rend aussi la derniere heure lue."""
    faits = []
    for ligne in texte.splitlines():
        d = HORODATE.match(ligne)
        if d:
            heure = d[1] + ' ' + d[2]
            continue
        ligne = re.sub(r'^[A-Z0-9$_]+\(\d+\):', '', ligne).strip()
        for cle, motif in MOTIFS:
            m = motif.search(ligne)
            if m and heure:
                faits.append((cle, heure, m[1].strip() if m.groups() else ''))
                break
    return faits, heure


def coupure(alerte):
    """Vraie heure de la mise hors ligne encore active, d'apres Oracle. Utile si l'application est ouverte au milieu d'une panne."""
    x = next((f for f in reversed(alerte) if f[0] in ('hors_ligne', 'en_ligne')), None)
    return x[1] if x and x[0] == 'hors_ligne' else None


# ---------------------------------------------------------------- operation en cours (fonction pure)
WEB = {'v3_lot_a': 'lot_A', 'v3_niveau0': 'n0', 'v3_lot_b': 'lot_B', 'v3_niveau1': 'n1', 'v3_lot_c': 'lot_C', 'v3_reference': 'reference', 'v3_valider': 'valider', 'v3_hors_ligne': 'hors_ligne',
       'v3_panne': 'panne', 'v3_erreur': 'erreur', 'v3_restore': 'restore', 'v3_recover': 'recover', 'v3_en_ligne': 'en_ligne', 'v3_comparer': 'comparer', 'v3_session': 'session'}
TITRES = {'lot_A': 'Chargement du lot A', 'lot_B': 'Chargement du lot B (novembre)', 'lot_C': 'Chargement du lot C (décembre)', 'n0': 'BACKUP niveau 0', 'n1': 'BACKUP niveau 1', 'backup': 'BACKUP', 'valider': 'VALIDATE : relecture des sauvegardes',
          'reference': 'Référence avant la panne', 'restore': 'RESTORE', 'recover': 'RECOVER', 'comparer': 'Comparaison des cinq tables', 'session': 'Nouvelle démonstration', 'panne': 'Perte du fichier', 'hors_ligne': 'Mise hors ligne', 'erreur': 'Remise en ligne refusée', 'en_ligne': 'Remise en ligne'}


# Etapes internes de RECOVER, telles qu'Oracle les nomme dans v$rman_status.
PHASES_RECOVER = ('INCREMENTAL BACKUP RESTORE', 'STARTING MEDIA RECOVERY', 'RESTORING AND APPLYING LOGS')


def _mesure(op, s):
    """Progression seulement si Oracle la donne. Sinon None : l'interface montre une animation indeterminee."""
    io = [x for x in s.get('io') or [] if x['i'] == op['recid'] and x.get('total')]
    if io:
        x = max(io, key=lambda x: x['total'])
        return dict(fait=min(x['octets'] or 0, x['total']), total=x['total'], unite='octets', source='v$backup_async_io')
    for x in s.get('longues') or []:
        if x['total']:
            return dict(fait=x['fait'], total=x['total'], unite='blocs', source='v$session_longops')
    return None


def en_cours(s, travail=None):
    """L'operation qui tourne MAINTENANT, d'apres Oracle et les processus du conteneur. s = releve de la sonde."""
    web = WEB.get((travail or {}).get('operation')) if (travail or {}).get('statut') == 'en cours' else None
    r, scripts = None, s.get('scripts') or []
    script = next((n for n in ('comparer', 'figer_reference', 'nouvelle_session', 'panne') if any(n + '.sh' in x['args'] for x in scripts)), None)
    ops = {o['operation']: o for o in s.get('operations') or []}
    op = next((o for n, o in ops.items() if n.startswith('RECOVER')), None) or next((o for n, o in ops.items() if n.startswith(PHASES_RECOVER)), None) \
        or next((o for n, o in ops.items() if n.startswith(('BACKUP', 'RESTORE', 'VALIDATE'))), None)           # une operation inconnue n'est jamais renommee
    tx = next((t for t in s.get('transactions') or [] if re.search(r"'([ABC])_\w+\.csv'", t.get('sql') or '')), None)
    if op:
        nom, piece = op['operation'], ' '.join(x.get('fichier') or '' for x in s.get('io') or [] if x['i'] == op['recid'])
        niveau = re.search(r'nnnd([01])_', piece)
        cle = 'valider' if 'VALIDATE' in nom else 'restore' if nom.startswith('RESTORE') else 'recover' if nom.startswith(('RECOVER',) + PHASES_RECOVER) else ('n' + niveau[1]) if niveau else web if web in ('n0', 'n1') else 'backup'
        r = dict(cle=cle, debut=op['debut'], source='v$rman_status', detail=None, progres=_mesure(op, s) if cle != 'recover' else None)
        if cle == 'recover':
            f = [x[0] for x in s.get('alerte') or [] if x[1] >= op['debut']]
            r['detail'] = 'Rejeu des journaux redo' if 'redo' in f or 'redo_archive' in f or 'niveau1' in f or any(n.startswith(PHASES_RECOVER[1:]) for n in ops) else 'Application du niveau 1' if any(n.startswith(PHASES_RECOVER[0]) for n in ops) else 'Contrôle des fichiers à récupérer'
    elif script:
        cle = {'figer_reference': 'reference', 'nouvelle_session': 'session'}.get(script, script)
        r = dict(cle=cle, debut=s['heure'] and (dt.datetime.fromisoformat(s['heure']) - dt.timedelta(seconds=max(x['age'] for x in scripts if script + '.sh' in x['args']))).isoformat(sep=' '), source='processus du conteneur', detail=None, progres=None)
        compare = next((m[1] for x in scripts if (m := re.search(r'\bt=(\w+)', x['args']))), None)
        if compare in TABLES:
            r['detail'], r['table'] = 'table %s, comparaison' % compare.upper(), compare
            r['progres'] = dict(fait=TABLES.index(compare), total=5, unite='tables', source='processus du conteneur')
        elif s.get('exportees'):
            t = s['exportees'][-1]
            r['detail'], r['table'] = 'table %s, lecture' % t.upper(), t
            r['progres'] = dict(fait=len(s['exportees']) - 1, total=5, unite='tables', source='fichiers écrits')
    elif tx:
        lot = re.search(r"'([ABC])_", tx['sql'])[1]
        r = dict(cle='lot_' + lot, debut=tx['debut'], source='v$transaction', progres=None, detail='transaction pas encore validée')
    elif web and web != 'backup':
        r = dict(cle=web, debut=travail['debut'], source='application', detail=None, progres=None)
    if not r:
        return None
    meme = web == r['cle'] or (web == 'valider' and r['cle'] == 'valider') or (r['cle'] == 'backup' and web in ('n0', 'n1'))
    r.update(titre=TITRES[r['cle']], origine='interface' if meme else 'terminal', depuis=max(0, sec(r['debut'], s['heure'])) if s.get('heure') and r['debut'] else 0)
    return r


# ---------------------------------------------------------------- journal pedagogique (fonction pure)
def evenements(etat, alerte, details, journal=()):
    """Faits dates de la session en cours. Chaque evenement porte sa source. Aucun n'est deduit d'un clic."""
    v = etat.get('v3') or {}
    ses = v.get('session')
    if not ses:
        return []
    debut, l = ses['debut'], []
    imports, p, jeux = v.get('imports') or {}, v.get('panne') or {}, v.get('jeux') or []

    def origine(ops, heure):
        for t in journal:
            if t.get('session') == etat.get('session') and t['operation'] in ops and t.get('debut'):
                ecart = sec(t['debut'], heure)
                if -3 <= ecart <= (t.get('duree') or 600) + 4:
                    return 'interface'
        return 'terminal'

    def ajouter(cle, heure, type_, titre, resultat, explication, commande=None, exacte=False, source='', ops=(), statut='termine', duree=None, **plus):
        if heure:
            l.append(dict(cle=cle, heure=heure, type=type_, titre=titre, resultat=resultat, explication=explication, commande=commande, exacte=exacte, source=source,
                          origine=origine(ops, heure) if ops else 'oracle', statut=statut, duree=duree, **plus))

    premier = lambda k, apres=debut: next((x for x in alerte if x[0] == k and x[1] >= apres), None)
    a = imports.get('A')
    ajouter('session', debut, 'session', 'Démonstration n° %s ouverte' % ses['id'], 'Lot A présent : %s lignes' % nb(a['lignes']) if a else 'Base vide',
            'Le lot A contient les ventes de décembre 2010 à octobre 2011. C’est notre point de départ.', source='table SESSIONS', ops=('v3_session',))
    for lot, phrase in (('B', 'Ces ventes arrivent après le niveau 0 : elles ne sont pas dans cette sauvegarde.'), ('C', 'Ces ventes arrivent après la dernière sauvegarde : elles sont seulement dans le fichier et dans les journaux redo.')):
        i = imports.get(lot)
        if i and i['heure'] >= debut:
            ajouter('lot_' + lot, i['heure'], 'lot', 'Lot %s validé' % lot, '+%s lignes, %s factures' % (nb(i['lignes']), nb(i['factures'])), phrase, '@/labo/scripts/v3/lot_%s.sql' % lot,
                    source='table IMPORTS (après COMMIT)', ops=('v3_lot_' + lot.lower(),), lot=lot)
    for j in jeux:
        x = (details.get('jeux') or {}).get(str(j['cle'])) or {}
        n = j['niveau']
        ajouter('n%d:%s' % (n, j['cle']), j['fin'], 'backup', 'Sauvegarde de niveau %d terminée' % n, 'Jeu n° %s, %s%s' % (j['cle'], mo(j['octets']), ', %s' % (('%d s' % x['duree']) if x['duree'] else 'moins de 1 s') if x.get('duree') is not None else ''),
                'Niveau 0 : RMAN copie tous les blocs utilisés du fichier.' if n == 0 else 'Niveau 1 : RMAN copie seulement les blocs changés depuis le niveau 0.',
                "BACKUP INCREMENTAL LEVEL %d TABLESPACE XEPDB1:TBS_VENTES TAG '%s';" % (n, j['etiquette']), source='v$backup_set', ops=('v3_niveau%d' % n,), duree=x.get('duree'), niveau=n, octets=j['octets'])
    c = imports.get('C')
    for q in v.get('sequences') or []:
        h = (details.get('journaux') or {}).get(str(q['sequence']))
        cmd = next((x for x in alerte if x[0] == 'archive_cmd' and h and abs(sec(x[1], h)) <= 6), None)
        ajouter('archive:%s' % q['sequence'], h, 'archive', 'Journal n° %s archivé' % q['sequence'], 'Copie gardée dans la FRA',
                'Oracle garde une copie du journal. Elle permettra de rejouer les dernières ventes.', cmd[2] + ';' if cmd else None, bool(cmd), 'journal d’alerte et v$archived_log', ('v3_lot_c',), sequence=q['sequence'])
    ref = v.get('reference')
    if ref:
        ajouter('reference', ref['heure'], 'reference', 'Référence figée avant la panne', '%s lignes, 5 empreintes' % nb(ref['tables']['lignes']['lignes']), 'Une photographie complète, gardée hors de la base. Elle servira à la comparaison finale.',
                'bash /labo/scripts/v3/figer_reference.sh', source='empreintes.json', ops=('v3_reference',))
    for j in jeux:
        if j.get('relu'):
            ajouter('lu:%s' % j['cle'], j['relu'], 'valider', 'Niveau %d relu en entier' % j['niveau'], 'Jeu n° %s lisible' % j['cle'], 'RMAN lit la sauvegarde jusqu’au bout. Il ne restaure rien.', 'VALIDATE BACKUPSET %s;' % j['cle'], source='v$rman_status', ops=('v3_valider',), niveau=j['niveau'])
    for q in v.get('sequences') or []:
        if q.get('relu'):
            ajouter('lu_journal:%s' % q['sequence'], q['relu'], 'valider', 'Journal n° %s relu' % q['sequence'], 'Journal lisible', 'Ce journal est nécessaire pour retrouver le lot C.', 'RESTORE ARCHIVELOG … VALIDATE;', source='v$rman_output', ops=('v3_valider',), sequence=q['sequence'])
    if p:
        obs = p['observe']
        borne = (dt.datetime.fromisoformat(obs) - dt.timedelta(seconds=20)).isoformat(sep=' ')
        x = premier('hors_ligne', borne)
        ajouter('hors_ligne', x[1] if x else obs, 'hors_ligne', 'TBS_VENTES hors ligne', 'Ventes indisponibles, reste de la base ouvert', 'On coupe seulement l’accès aux ventes.', x[2] + ';' if x else None, bool(x), 'journal d’alerte' if x else 'dba_tablespaces', ('v3_hors_ligne',), 'attention')
        if p.get('perdu'):
            h = details.get('panne_ctime') if (details.get('panne_ctime') or '') >= borne else p.get('renomme') or obs
            ajouter('panne', h, 'panne', 'Fichier ventes01.dbf introuvable', 'Renommé en ventes01.PANNE' if p.get('renomme') else 'Fichier absent du disque', 'Pour Oracle, le fichier a disparu. Rien n’est supprimé : c’est une panne simulée.', 'bash /labo/scripts/v3/panne.sh', source='fichiers du conteneur', ops=('v3_panne',), statut='erreur')
        err = p.get('erreurs') or {}
        for k, titre, texte in (('en_ligne', 'Remise en ligne refusée', 'Oracle ne trouve pas le fichier. Cette erreur est voulue : elle prouve la panne.'), ('lecture', 'Lecture des ventes refusée', 'La lecture de contrôle échoue : les ventes sont vraiment indisponibles.')):
            if err.get(k):
                codes = [y for y in dict.fromkeys(err[k]['lignes'])]
                ajouter('ora_' + k, err[k]['heure'], 'erreur', titre, ' ; '.join(dict.fromkeys(y[:9] for y in codes)), texte, 'ALTER TABLESPACE tbs_ventes ONLINE;' if k == 'en_ligne' else None, k == 'en_ligne', 'journal d’alerte' if k == 'en_ligne' else 'lecture de contrôle', ('v3_erreur',) if k == 'en_ligne' else (), 'attendue', lignes=codes)
        if p.get('restore'):
            x = premier('restore', p['restore'])
            ajouter('restore', p.get('restore_fin') or p['restore'], 'restore', 'RESTORE terminé', 'Fichier reconstruit en %s s depuis le niveau 0' % sec(p['restore'], p['restore_fin']) if p.get('restore_fin') else 'Fichier reconstruit depuis le niveau 0', 'Le fichier est revenu, mais il est ancien : il contient seulement le lot A.',
                    'RESTORE TABLESPACE XEPDB1:TBS_VENTES;', source='v$rman_status et journal d’alerte' if x else 'v$rman_status', ops=('v3_restore',), duree=sec(p['restore'], p['restore_fin']) if p.get('restore_fin') else None)
        if p.get('recover'):
            fin = p.get('recover_fin') or '9999'
            dans = [x for x in alerte if p['recover'] <= x[1] <= fin]
            n1 = next((x for x in dans if x[0] == 'niveau1'), None)
            if n1:
                ajouter('recover_n1', n1[1], 'recover_n1', 'Niveau 1 appliqué au fichier', 'Changements de novembre (lot B) remis', 'RECOVER ajoute d’abord les blocs sauvegardés dans le niveau 1.', 'RECOVER TABLESPACE XEPDB1:TBS_VENTES;', source='journal d’alerte', ops=('v3_recover',))
            redo = [x for x in dans if x[0] in ('redo', 'redo_archive')]
            if redo:
                seq = list(dict.fromkeys(int(x[2]) for x in redo))
                ajouter('recover_redo', redo[-1][1], 'recover_redo', 'Journaux rejoués : %s' % ', '.join('n° %d' % q for q in seq), 'Changements de décembre (lot C) rejoués', 'RECOVER relit les journaux jusqu’à la dernière vente validée.', 'RECOVER TABLESPACE XEPDB1:TBS_VENTES;', source='journal d’alerte', ops=('v3_recover',), sequences=seq)
            if p.get('recover_fin'):
                ajouter('recover', p['recover_fin'], 'recover', 'RECOVER terminé', 'En attente de la remise en ligne', 'Le fichier est à jour, mais les ventes restent indisponibles tant que le tablespace est hors ligne.', 'RECOVER TABLESPACE XEPDB1:TBS_VENTES;', source='v$rman_status', ops=('v3_recover',), duree=sec(p['recover'], p['recover_fin']))
        if p.get('retour'):
            x = next((y for y in reversed(alerte) if y[0] == 'en_ligne' and borne <= y[1] <= p['retour']), None)
            ajouter('en_ligne', x[1] if x else p['retour'], 'en_ligne', 'TBS_VENTES de nouveau en ligne', 'Ventes accessibles', 'Oracle accepte le fichier : il est complet et cohérent.', x[2] + ';' if x else None, bool(x), 'journal d’alerte' if x else 'dba_tablespaces', ('v3_en_ligne',))
            t = ((v.get('tableau') or {}).get('temoin'))
            if t and p.get('perdu') and (v.get('lu') or '') >= p['retour']:
                ajouter('temoin', v['lu'], 'temoin', 'Facture 581587 retrouvée', '%d lignes relues dans Oracle' % len(t['lignes']), 'Elle n’était dans aucune sauvegarde. Les journaux l’ont ramenée.', source='lecture de BOUTIQUE.LIGNES')
    k = v.get('comparaison')
    if k and k.get('session') == ses['id'] and k['heure'] >= debut:
        t = k['tables']['lignes']
        ajouter('comparaison:' + k['heure'], k['heure'], 'comparer', 'Cinq tables comparées', '%s lignes de vente identiques, %s différence%s' % (nb(t['identiques']), nb(k['differences']), 's' if k['differences'] > 1 else ''),
                'Chaque ligne est comparée, champ par champ, avec la référence.' if not k['differences'] else 'La comparaison a trouvé des différences avec la référence.', 'bash /labo/scripts/v3/comparer.sh', source='comparaison.json', ops=('v3_comparer',), statut='termine' if not k['differences'] else 'erreur', differences=k['differences'])
    for h in etat.get('historique') or []:
        if h['debut'] >= debut and h['statut'].startswith('FAILED') and re.match(r'BACKUP|RESTORE|RECOVER|VALIDATE', h['operation']):
            err = (details.get('echecs') or {}).get(h['debut']) or []
            ajouter('echec:' + h['debut'], h['debut'], 'erreur', '%s en échec' % h['operation'], ' '.join(err[:1]) or 'RMAN a signalé une erreur', 'L’opération n’est pas validée. Lire le message, corriger, puis recommencer.', source='v$rman_status', ops=tuple(WEB), statut='erreur', lignes=err)
    for t in journal:
        if t.get('session') == etat.get('session') and t.get('statut') == 'échec' and t['operation'] in WEB:
            err = [x for x in t.get('lignes') or [] if x.startswith(('ORA-', 'SP2-', 'RMAN-', 'ARRET'))][-2:]
            ajouter('web:' + t['id'], t['debut'], 'erreur', '%s : échec' % t['titre'], err[-1] if err else 'Voir Commandes et journaux', 'Rien n’est validé. Le détail est dans « Commandes et journaux ».', source='application', ops=(t['operation'],), statut='erreur', lignes=err)
    return l


ORDRE = ['session', 'lot', 'backup', 'archive', 'reference', 'valider', 'hors_ligne', 'panne', 'erreur', 'restore', 'recover_n1', 'recover_redo', 'recover', 'en_ligne', 'temoin', 'comparer']
trier = lambda l: sorted(l, key=lambda x: (x['heure'], ORDRE.index(x['type'])))


# ---------------------------------------------------------------- etat de la boutique au moment de chaque sauvegarde
def sql_etat(scn=None, lots=None):
    """Une seule lecture : la boutique telle qu'elle etait au SCN de la sauvegarde (lecture historique d'Oracle), ou limitee aux lots deja valides a ce SCN."""
    a = ' as of scn %d' % scn if scn else ''
    w = (lambda c='lot': " where %s in (%s)" % (c, ','.join("'%s'" % x for x in lots))) if lots else (lambda c='lot': '')
    lignes = 'boutique.lignes%s l' % a if not lots else "(select l.* from boutique.lignes l join boutique.factures f on f.numero=l.numero%s) l" % w('f.lot')
    un = lambda x, t, suite='': '(select %s from %s%s)' % (x, t, suite)
    gbp = lambda x: "to_char(nvl(%s,0),'FM999999990.000')" % x
    return 'select %s from dual' % K('etat', ('lignes', un('count(*)', lignes)), ('net', un(gbp('sum(l.montant)'), lignes)), *((t, un('count(*)', 'boutique.%s%s' % (t, a), w())) for t in ('factures', 'clients', 'produits')),
                                     ('temoin_lignes', un('count(*)', lignes, " where l.numero='%s'" % entreprise.TEMOIN)), ('temoin_montant', un(gbp('sum(l.montant)'), lignes, " where l.numero='%s'" % entreprise.TEMOIN)), ('releve', H % 'sysdate'))


def lots_au(imports, scn):
    """Lots dont la validation est terminee avant ce SCN."""
    return [l for l in 'ABC' if (imports or {}).get(l) and (imports[l].get('scn_fin') or 10**18) <= scn]


class Releves:
    """Enregistre les vraies statistiques d'Oracle pour chaque sauvegarde de la session. Lecture seule, jamais quand les ventes sont hors ligne."""
    def __init__(self):
        self.sql, self.occupe, self.attendre = Session('XEPDB1'), False, 0.0
        try:
            self.memoire = json.loads(ETATS.read_text(encoding='utf-8'))
        except (OSError, ValueError):
            self.memoire = {}

    def etats(self, session):
        return self.memoire.get('etats', {}) if self.memoire.get('session') == session else {}

    def completer(self, etat):
        v = etat.get('v3') or {}
        ident = (v.get('session') or {}).get('id')
        if self.occupe or not ident or etat.get('phase') != 'normal' or time.time() < self.attendre:
            return
        connus = self.etats(ident)
        manque = [j for j in v.get('jeux') or [] if str(j['cle']) not in connus]
        if manque:
            self.occupe = True
            threading.Thread(target=self._lire, args=(ident, manque, v.get('imports') or {}), daemon=True).start()

    def _lire(self, ident, jeux, imports):
        try:
            for j in jeux:
                try:
                    x, methode = self.sql.une(sql_etat(scn=int(j['scn']))), 'AS OF SCN %s' % j['scn']
                except ErreurOracle:                              # l'historique d'Oracle (UNDO) n'est plus disponible : on relit seulement les lots presents a ce SCN
                    lots = lots_au(imports, int(j['scn']))
                    if not lots:
                        continue
                    x, methode = self.sql.une(sql_etat(lots=lots)), 'lots %s valides avant ce SCN' % ', '.join(lots)
                x.pop('k', None)
                e = dict(x, cle=j['cle'], niveau=j['niveau'], scn=j['scn'], heure=j['fin'], methode=methode)
                self.memoire = dict(session=ident, etats=dict(self.etats(ident), **{str(j['cle']): e}))
                ETATS.write_text(json.dumps(self.memoire, ensure_ascii=False), encoding='utf-8')
        except Exception:
            self.sql.fermer()
            self.attendre = time.time() + 5
        finally:
            self.occupe = False


# ---------------------------------------------------------------- sonde
class Coquille:
    """Un seul bash persistant dans le conteneur : pas de nouveau processus Docker chaque seconde."""
    def __init__(self):
        self.p = None

    def fermer(self):
        if self.p:
            self.p.kill()
            self.p = None

    def demander(self, commande, delai=8):
        if not self.p or self.p.poll() is not None:
            self.p = subprocess.Popen(['docker', 'exec', '-i', labo.CONTENEUR, 'bash', '--norc'], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                      creationflags=labo.SANS_FENETRE)            # octets bruts : bash refuse les fins de ligne Windows
            self.file = queue.Queue()
            threading.Thread(target=lambda p, f: [f.put(l.decode('utf-8', 'replace')) for l in p.stdout] + [f.put(None)], args=(self.p, self.file), daemon=True).start()
        try:
            self.p.stdin.write((commande + '\necho; echo %s\n' % FIN).encode())
            self.p.stdin.flush()
            sortie = []
            while (l := self.file.get(timeout=delai)) is not None:
                if l.strip() == FIN:
                    return ''.join(sortie)
                sortie.append(l)
        except (OSError, queue.Empty):
            pass
        self.fermer()
        raise ConnectionError('Le conteneur ne répond pas')


SCRIPT = r"""for x in %s %s; do [ -e $x ] && echo "@F $x $(stat -c '%%i %%s %%Z' $x)"; done
ps -eo etimes=,args= | grep -E '/labo/scripts/v3/[a-z_]+\.sh|awk -F' | grep -v grep | cut -c1-400 | sed 's/^ */@P /'
for q in avant apres; do [ -d /tmp/v3_$q ] && pgrep -f "exporter.sh $q" >/dev/null && ls -tr /tmp/v3_$q/*.csv 2>/dev/null | sed "s/^/@E /"; done
A=%s; T=$(stat -c %%s $A); O=%d; [ $O -lt 0 ] && O=$((T>600000?T-600000:0)); [ $T -lt $O ] && O=0; echo "@T $T"; echo "@A"; tail -c +$((O+1)) $A | head -c $((T-O))"""
SQL = ' union all '.join([
    'select %s from dual' % K('base', ('h', H % 'sysdate'), ('sequence', "(select max(sequence#) from v$log where status='CURRENT')"), ('groupe', "(select max(group#) from v$log where status='CURRENT')"), ('rman', '(select max(recid) from v$rman_status)'),
                              ('archive', '(select max(recid) from v$archived_log)'), ('fichier', "(select max(status) from v$datafile where name='%s')" % DBF), ('en_ligne', "(select count(*) from v$datafile where name='%s' and status='ONLINE')" % DBF)),
    "select %s from v$rman_status where status like 'RUNNING%%' and operation<>'RMAN'" % K('operations', ('recid', 'recid'), ('operation', 'operation'), ('objet', 'object_type'), ('debut', H % 'start_time')),
    "select %s from v$backup_async_io where status='IN PROGRESS'" % K('io', ('i', 'rman_status_recid'), ('type', 'type'), ('fichier', 'filename'), ('octets', 'bytes'), ('total', 'total_bytes')),
    "select %s from v$session_longops where opname like 'RMAN%%' and opname not like '%%aggregate%%' and totalwork>0 and sofar<totalwork and last_update_time>sysdate-1/1440" % K('longues', ('nom', 'opname'), ('fait', 'sofar'), ('total', 'totalwork')),
    "select %s from v$transaction t join v$session s on s.taddr=t.addr left join v$sql q on q.sql_id=s.sql_id and q.child_number=s.sql_child_number where s.type='USER'" % K('transactions', ('debut', H % 't.start_date'), ('undo', 't.used_urec'), ('sql', 'substr(q.sql_text,1,900)')),
])


class Direct:
    def __init__(self, surveillance, executeur):
        self.s, self.x = surveillance, executeur
        self.sql, self.coquille, self.releves = Session(None), Coquille(), Releves()
        self.version, self.etat, self.dernier = 0, dict(ok=False, erreur='Première lecture…'), {}
        self.position, self.heure_alerte, self.alerte = -1, None, []
        self.signature, self.vu, self.details = None, None, {}
        try:
            self.memoire = json.loads(MEMOIRE.read_text(encoding='utf-8'))
        except (OSError, ValueError):
            self.memoire = {}

    def demarrer(self):
        threading.Thread(target=self._boucle, daemon=True).start()

    def bloque(self):
        """Une operation tapee dans un terminal rend les boutons inactifs : aucune double execution."""
        c = self.etat.get('en_cours')
        return 'Une opération est déjà en cours dans un terminal : %s.' % c['titre'] if c and c['origine'] == 'terminal' else None

    def _boucle(self):
        while True:
            t0 = time.time()
            try:
                nouvel = self.lire()
            except Exception as e:                                # la sonde ne doit jamais s'arreter
                self.sql.fermer()
                self.coquille.fermer()
                nouvel = dict(ok=False, erreur=str(e).split('\n')[0], heure=self.etat.get('heure'), evenements=self.etat.get('evenements') or [], en_cours=None)
            nouvel['ms'] = int((time.time() - t0) * 1000)
            nouvel['periode'] = 1 if nouvel['ms'] < 450 else 2     # base chargee : la sonde ralentit d'elle-meme
            self.etat, self.version = nouvel, self.version + 1
            time.sleep(max(0.2, nouvel['periode'] - (time.time() - t0)))

    # ---- un releve
    def releve(self):
        r = dict(operations=[], io=[], longues=[], transactions=[], fichiers={}, scripts=[], exportees=[])
        for l in self.sql.lignes(SQL):
            k = l.pop('k')
            if k == 'base':
                r['base'], r['heure'] = l, l['h']
            else:
                r[k].append(l)
        texte = self.coquille.demander(SCRIPT % (DBF, PANNE, labo.ALERTE, self.position))
        tete, _, suite = texte.partition('@A\n')
        for l in tete.splitlines():
            m = l.split(' ', 2)
            if l.startswith('@F '):
                x = l.split()
                r['fichiers'][x[1]] = dict(inode=x[2], octets=int(x[3]), ctime=int(x[4]))
            elif l.startswith('@P '):
                r['scripts'].append(dict(age=int(m[1]), args=m[2]))
            elif l.startswith('@E '):
                nom = l.rsplit('/', 1)[-1].replace('.csv', '').strip()
                if nom in TABLES:
                    r['exportees'].append(nom)
            elif l.startswith('@T '):
                taille = int(m[1])
        faits, self.heure_alerte = lire_alerte(suite, self.heure_alerte)
        self.position = taille
        self.alerte = (self.alerte + faits)[-600:]
        r['alerte'] = self.alerte
        return r

    def _details(self, etat, r):
        """Durees et heures exactes, relues seulement quand un jeu, un journal ou un echec est nouveau."""
        v, d = etat.get('v3') or {}, self.details
        jeux = [j['cle'] for j in v.get('jeux') or [] if str(j['cle']) not in d.setdefault('jeux', {})]
        if jeux:
            for x in self.sql.lignes("select %s from v$backup_set where recid in (%s)" % (K('j', ('cle', 'recid'), ('debut', H % 'start_time'), ('duree', 'elapsed_seconds')), ','.join(map(str, jeux)))):
                d['jeux'][str(x['cle'])] = dict(debut=x['debut'], duree=x['duree'])
        seq = [q['sequence'] for q in v.get('sequences') or [] if str(q['sequence']) not in d.setdefault('journaux', {})]
        if seq:
            for x in self.sql.lignes("select %s from v$archived_log where dest_id=1 and sequence# in (%s) and completion_time>=to_date('%s','YYYY-MM-DD HH24:MI:SS')-1/24" % (K('q', ('s', 'sequence#'), ('h', H % 'completion_time')), ','.join(map(str, seq)), v['session']['debut'])):
                d['journaux'][str(x['s'])] = x['h']
        for h in etat.get('historique') or []:
            if h['statut'].startswith('FAILED') and h['debut'] >= ((v.get('session') or {}).get('debut') or '9') and h['debut'] not in d.setdefault('echecs', {}):
                d['echecs'][h['debut']] = [x['l'] for x in self.sql.lignes("select %s from v$rman_output o join v$rman_status s on s.recid=o.rman_status_recid and s.stamp=o.rman_status_stamp where s.start_time=to_date('%s','YYYY-MM-DD HH24:MI:SS') and regexp_like(o.output,'^(ORA|RMAN)-') and o.output not like 'RMAN-00571%%' and o.output not like 'RMAN-00569%%' order by o.recid"
                                           % (K('o', ('l', 'o.output')), h['debut']))][:6]
        f = r['fichiers'].get(PANNE)
        d['panne_ctime'] = self._local(f['ctime'], r) if f else None
        return d

    def _local(self, epoch, r):
        """Date Unix du conteneur -> heure d'Oracle (meme fuseau que sysdate)."""
        decalage = round((dt.datetime.fromisoformat(r['heure']) - dt.datetime.now(dt.timezone.utc).replace(tzinfo=None)).total_seconds() / 900) * 900
        return (dt.datetime(1970, 1, 1) + dt.timedelta(seconds=epoch + decalage)).isoformat(sep=' ')

    def lire(self):
        etat = self.s.etat
        if etat.get('chargement'):
            raise ConnectionError('Première lecture d’Oracle…')
        if etat.get('scenario') != 'entreprise':
            return dict(ok=True, actif=False, heure=etat.get('heure_base'), evenements=[], en_cours=None)
        if etat.get('erreur') and not etat.get('base'):
            self.sql.fermer()
            self.coquille.fermer()
            self.position = -1
            raise ConnectionError(etat['erreur'])
        r = self.releve()
        dossier = etat.get('v3') and entreprise.RESULTATS / ('session_%s' % ((etat['v3'].get('session') or {}).get('id')))
        marques = tuple(f.stat().st_mtime if f.exists() else 0 for f in ((dossier / 'avant' / 'empreintes.json', dossier / 'comparaison.json') if dossier else ()))
        sig = (r['base']['rman'], r['base']['archive'], r['base']['fichier'], tuple(sorted((k, x['inode']) for k, x in r['fichiers'].items())), len(r['operations']), len(r['transactions']) > 0, len(r['scripts']) > 0, marques)
        if sig != self.signature:                                  # quelque chose a change : la lecture complete se fait tout de suite
            self.signature = sig
            self.s.reveil.set()
        travail = self.x.travail
        c = en_cours(r, travail)
        v = etat.get('v3') or {}
        ident = (v.get('session') or {}).get('id')
        if ident and self.memoire.get('session') != ident:
            self.memoire, self.details = dict(session=ident, evenements={}), {}
        if ident and self.vu != (self.s.version, sig):
            avant = json.dumps(self.memoire, sort_keys=True)
            suite = ([travail] if travail else []) + self.x.journal
            for x in evenements(etat, self.alerte, self._details(etat, r), suite):
                ancien = self.memoire['evenements'].get(x['cle'])
                if not ancien or (ancien.get('duree') is None and x.get('duree') is not None):
                    self.memoire['evenements'][x['cle']] = x        # un fait constate garde son heure et son origine
            self.vu = (self.s.version, sig)
            if json.dumps(self.memoire, sort_keys=True) != avant:
                MEMOIRE.write_text(json.dumps(self.memoire, ensure_ascii=False), encoding='utf-8')
        self.releves.completer(etat)
        l = trier(self.memoire.get('evenements', {}).values())
        f = r['fichiers'].get(DBF)
        return dict(ok=True, actif=True, erreur=None, heure=r['heure'], decalage=horloge.mesurer(r['heure']), coupure=coupure(self.alerte), en_cours=c, evenements=l, session=ident, etats=self.releves.etats(ident),
                    compte=dict(en_cours=1 if c else 0, termines=sum(x['statut'] in ('termine', 'attention') for x in l), erreurs=sum(x['statut'] == 'erreur' and x['type'] == 'erreur' or bool(x.get('differences')) for x in l), attendues=sum(x['statut'] == 'attendue' for x in l)),
                    fichier=dict(present=bool(f), octets=f and f['octets'], copie=PANNE in r['fichiers'], statut=r['base']['fichier']), redo=dict(sequence=r['base']['sequence'], groupe=r['base']['groupe']))
