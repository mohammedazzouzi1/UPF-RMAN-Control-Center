"""Liste fermee des operations autorisees. L'interface ne peut rien executer d'autre."""
import threading, time, uuid
import entreprise
import horloge
import labo

PDB = 'alter session set container=XEPDB1;'


def client(i, nom, etape):
    return "insert into rman_demo.clients values (%d,'%s','%s');" % (i, nom, etape)


TBS = 'XEPDB1:TBS_RMAN'
OPS = {}


def op(cle, titre, outil, commandes, role, attendu, besoin=None, confirme=False, tolere=False):
    OPS[cle] = dict(id=cle, scenario='entreprise' if cle.startswith('v3_') else 'six', titre=titre, outil=outil, commandes=commandes, role=role, attendu=attendu,
                    besoin=besoin, confirmation=confirme, tolere=tolere)


op('verifier', 'Vérifier le point de départ', 'SQL',
   ['select name, log_mode, open_mode from v$database;', 'show parameter db_recovery_file_dest'],
   "Contrôle en lecture seule de la base.", 'ARCHIVELOG et READ WRITE.')
op('creer_tablespace', 'Créer le tablespace TBS_RMAN', 'SQL',
   [PDB, "create tablespace tbs_rman datafile '%s' size 20M;" % labo.DBF],
   "Fichier réservé à la démonstration.", 'Tablespace created.', 'absent')
op('creer_utilisateur', "Créer l'utilisateur RMAN_DEMO", 'SQL',
   [PDB, 'create user rman_demo no authentication default tablespace tbs_rman quota unlimited on tbs_rman;'],
   "Propriétaire de la table, sans connexion possible.", 'User created.', 'sans_utilisateur')
op('creer_table', 'Créer la table CLIENTS', 'SQL',
   [PDB, 'create table rman_demo.clients (id number primary key, nom varchar2(30) not null, etape varchar2(30) not null) tablespace tbs_rman;'],
   "Table des six clients.", 'Table created.', 'sans_table')
op('clients_1_2', 'Insérer les clients 1 et 2', 'SQL',
   [PDB, client(1, 'Amine', 'avant niveau 0'), client(2, 'Sara', 'avant niveau 0'), 'commit;'],
   "Données présentes dans la sauvegarde de niveau 0.", '2 lignes, Commit complete.', 'ids:1,2')
op('clients_3_4', 'Insérer les clients 3 et 4', 'SQL',
   [PDB, client(3, 'Yassine', 'avant niveau 1'), client(4, 'Imane', 'avant niveau 1'), 'commit;'],
   "Modifications après le niveau 0.", 'Commit complete.', 'ids:3,4')
op('clients_5_6', 'Insérer les clients 5 et 6 puis archiver', 'SQL',
   [PDB, client(5, 'Omar', 'apres les sauvegardes'), client(6, 'Nora', 'apres les sauvegardes'), 'commit;',
    'alter session set container=CDB$ROOT;', 'alter system archive log current;'],
   "Ces deux lignes ne sont dans aucune sauvegarde, seulement dans les journaux.", 'Commit complete, System altered.', 'ids:5,6')

op('complete', 'Sauvegarde complète', 'RMAN', ["BACKUP AS COMPRESSED BACKUPSET TAG 'WEB_COMPLETE' DATABASE PLUS ARCHIVELOG;"],
   "Toute la base et les journaux archivés.", 'Finished backup.', 'fra')
op('niveau0', 'Incrémentale niveau 0', 'RMAN', ["BACKUP INCREMENTAL LEVEL 0 TABLESPACE %s TAG 'DEMO_N0';" % TBS],
   "Base de la stratégie incrémentale pour TBS_RMAN.", 'Finished backup, tag DEMO_N0.', 'en_ligne')
op('niveau1', 'Incrémentale niveau 1 différentielle', 'RMAN', ["BACKUP INCREMENTAL LEVEL 1 TABLESPACE %s TAG 'DEMO_N1';" % TBS],
   "Blocs modifiés depuis la dernière sauvegarde de niveau 1 ou 0.", 'Finished backup, tag DEMO_N1.', 'niveau0')
op('niveau1c', 'Incrémentale niveau 1 cumulative', 'RMAN', ["BACKUP INCREMENTAL LEVEL 1 CUMULATIVE TABLESPACE %s TAG 'DEMO_N1C';" % TBS],
   "Blocs modifiés depuis le dernier niveau 0.", 'Finished backup, tag DEMO_N1C.', 'niveau0')
op('archives', 'Sauvegarde des journaux archivés', 'RMAN', ["BACKUP ARCHIVELOG ALL TAG 'WEB_ARCHIVES';"],
   "Copie des journaux qui permettent de rejouer les changements.", 'Finished backup.', 'fra')
op('controlfile', 'Sauvegarde du control file', 'RMAN', ["BACKUP CURRENT CONTROLFILE TAG 'WEB_CONTROLFILE';"],
   "Le control file décrit la base et le catalogue des sauvegardes.", 'Finished backup.', 'fra')
op('valider', 'Valider les sauvegardes', 'RMAN',
   ['LIST BACKUP OF TABLESPACE %s;' % TBS, 'RESTORE TABLESPACE %s VALIDATE;' % TBS, 'VALIDATE BACKUPSET {JEUX};', "RESTORE ARCHIVELOG FROM TIME 'SYSDATE-1/24' VALIDATE;"],
   "Relit les jeux de niveau 0 et 1 du fichier actuel, puis les journaux de la dernière heure, sans rien restaurer.",
   'validation complete pour chaque jeu.', 'niveau0')
op('lister', 'Lister les sauvegardes', 'RMAN', ['LIST BACKUP SUMMARY;'], "Affiche le catalogue des sauvegardes.", 'List of Backups.')

op('hors_ligne', 'Contrôler puis mettre TBS_RMAN hors ligne', 'SCRIPT', ['bash /labo/scripts/run.sh 20_hors_ligne.sql'],
   "Refuse de continuer si le fichier n'est pas le bon ou si les niveaux 0 et 1 manquent.", 'TBS_RMAN OFFLINE.', 'simulable', True)
op('renommer', 'Renommer le fichier (perte simulée)', 'SCRIPT', ['bash /labo/scripts/run.sh 21_panne.sh'],
   "Renommage réversible du fichier du laboratoire uniquement.", 'tbs_rman01.PANNE.', 'renommable', True)
op('panne', 'Simuler une panne', 'SCRIPT',
   ['bash /labo/scripts/run.sh 15_valider.rman', 'bash /labo/scripts/run.sh 15b_valider_jeux.sh', 'bash /labo/scripts/run.sh 20_hors_ligne.sql',
    'bash /labo/scripts/run.sh 21_panne.sh', 'bash /labo/scripts/run.sh 22_erreur_attendue.sql'],
   "Validation des sauvegardes et journaux, contrôle du fichier, mise hors ligne, renommage, puis erreur Oracle réelle.",
   'ORA-01157 : erreur voulue.', 'simulable', True)
op('erreur', "Constater l'erreur Oracle", 'SQL', [PDB, 'alter tablespace tbs_rman online;', 'select * from rman_demo.clients;'],
   "Prouve que le fichier est introuvable.", 'ORA-01157 et ORA-00376 (voulues).', 'en_panne', tolere=True)
op('restore', 'RESTORE', 'RMAN', ['RESTORE TABLESPACE %s;' % TBS],
   "Recopie le fichier depuis la sauvegarde de niveau 0.", 'restore complete.', 'hors_ligne', True)
op('recover', 'RECOVER', 'RMAN', ['RECOVER TABLESPACE %s;' % TBS],
   "Applique le niveau 1 puis les journaux redo.", 'media recovery complete.', 'a_recuperer', True)
op('en_ligne', 'Remettre le tablespace en ligne', 'SQL', [PDB, 'alter tablespace tbs_rman online;', "select tablespace_name, status from dba_tablespaces where tablespace_name='TBS_RMAN';",
    'select * from rman_demo.clients order by id;', 'select * from v$recover_file;'],
   "Rouvre le tablespace, relit les clients et contrôle qu'aucun fichier n'attend une récupération.", 'Tablespace altered, ONLINE, 6 rows selected, no rows selected.', 'hors_ligne_fichier')
op('verifier_donnees', "Vérifier l'intégrité des données", 'SQL', [PDB, 'select * from rman_demo.clients order by id;', 'select * from v$recover_file;'],
   "Compare chaque ligne avec la référence d'avant panne.", 'Données identiques, aucun fichier à récupérer.', 'verifiable')
op('reinitialiser', 'Réinitialiser le laboratoire de démonstration', 'SCRIPT', ['bash /labo/scripts/run.sh reinitialiser'],
   "Supprime seulement TBS_RMAN, RMAN_DEMO et le fichier .PANNE. Les sauvegardes sont conservées.", 'Laboratoire prêt.', None, True)

entreprise.ajouter(op)


def empechement(cle, e):
    """Retourne la raison du refus, ou None si l'operation est permise dans l'etat reel actuel."""
    if 'phase' not in e:
        return "Base Oracle indisponible."
    if OPS[cle]['scenario'] != e.get('scenario'):
        return 'Action refusée : elle appartient à l’autre scénario.'
    if OPS[cle]['scenario'] == 'entreprise':
        return entreprise.empechement(OPS[cle]['besoin'], e)
    if e.get('rman_en_cours'):
        return "Une opération RMAN est déjà en cours (terminal ou application)."
    b, ph, f = OPS[cle]['besoin'], e['phase'], e['fichiers']
    present = e['tablespace'] is not None
    ids = {c['id'] for c in (e['clients'] or [])}
    fra = e['fra'] or {}
    if b == 'absent' and present: return "TBS_RMAN existe déjà."
    if b == 'sans_utilisateur' and (not present or e['utilisateur_demo']): return "Il faut TBS_RMAN, et RMAN_DEMO ne doit pas exister."
    if b == 'sans_table' and (not e['utilisateur_demo'] or e['table_clients']): return "Il faut RMAN_DEMO, et la table ne doit pas exister."
    if b and b.startswith('ids:'):
        if e['clients'] is None: return "La table CLIENTS n'est pas accessible."
        if ids & {int(x) for x in b[4:].split(',')}: return "Ces identifiants existent déjà."
    if b in ('fra', 'en_ligne', 'niveau0') and OPS[cle]['outil'] == 'RMAN' and cle != 'valider' and e.get('disque_libre', 99) < entreprise.DISQUE_MINI:
        return 'Disque du PC presque plein : sauvegarde refusée.'
    if b == 'fra' and fra and fra['limite'] - fra['utilise'] < (1.2e9 if cle == 'complete' else 2e8):
        return "Zone de récupération presque pleine : opération refusée pour ne pas bloquer la base."
    if b == 'en_ligne' and ph != 'normal': return "TBS_RMAN doit exister et être en ligne."
    if b == 'niveau0' and (ph != 'normal' or 0 not in e['niveaux']): return "Il faut d'abord une sauvegarde de niveau 0, tablespace en ligne."
    if b == 'simulable':
        if ph != 'normal': return "Le tablespace doit être en ligne."
        if not {0, 1} <= set(e['niveaux']): return "Il faut les sauvegardes de niveau 0 et de niveau 1."
        if f['panne']: return "Un ancien fichier .PANNE existe : réinitialisez."
    if b == 'renommable' and not (ph == 'hors_ligne' and f['dbf'] and not f['panne']): return "Mettez d'abord TBS_RMAN hors ligne."
    if b == 'en_panne' and ph != 'panne': return "Aucune panne en cours."
    if b == 'hors_ligne' and ph not in ('panne', 'hors_ligne'): return "RESTORE se fait quand le tablespace est hors ligne et pas encore restauré."
    if b == 'a_recuperer' and not (ph in ('restaure', 'hors_ligne') and f['dbf']): return "Il faut d'abord RESTORE, tablespace hors ligne."
    if b == 'hors_ligne_fichier' and not (ph in ('hors_ligne', 'restaure', 'recupere') and f['dbf']): return "Il faut un tablespace hors ligne dont le fichier est présent."
    if b == 'verifiable' and not (ph == 'normal' and e['panne'] and e['panne'].get('fichier_perdu')): return "Disponible après une panne et la remise en ligne."
    return None


class Executeur:
    def __init__(self, surveillance):
        self.s = surveillance
        self.verrou = threading.Lock()
        self.travail = None
        self.journal = self._charger()
        self.compteur = 0
        self.direct = None                       # sonde V3.1 : voit les operations tapees dans un terminal

    def _charger(self):
        import json
        try:
            return json.loads((labo.DATA / 'operations.json').read_text(encoding='utf-8'))
        except (OSError, ValueError):
            return []

    def _signaler(self):
        with self.s.verrou:
            self.s.version += 1
            self.s.verrou.notify_all()

    def lancer(self, cle):
        if not self.verrou.acquire(blocking=False):
            raise PermissionError("Une autre opération est en cours dans l'application.")
        try:
            raison = empechement(cle, self.s.etat) or (self.direct and self.direct.bloque())
            if raison:
                raise PermissionError(raison)
        except Exception:
            self.verrou.release()
            raise
        o = dict(OPS[cle])
        # Numeros reels des jeux de cette demonstration, lus dans Oracle : jamais figes.
        jeux, seq = self.s.etat.get('jeux') or [], []
        if o['scenario'] == 'entreprise':
            v = self.s.etat['v3']
            jeux, seq = v['jeux'], [x['sequence'] for x in v['sequences']]
        valeurs = {'{JEUX}': ', '.join(str(j['cle']) for j in jeux), '{SEQ_A}': str(min(seq, default='')), '{SEQ_B}': str(max(seq, default=''))}
        for cle_, valeur in valeurs.items():
            o['commandes'] = [c.replace(cle_, valeur) for c in o['commandes']]
        self.travail = dict(id=uuid.uuid4().hex[:8], operation=cle, titre=o['titre'], outil=o['outil'], commandes=o['commandes'],
                            statut='en cours', debut=self.s.etat.get('heure_base') or time.strftime('%Y-%m-%d %H:%M:%S'), duree=None, octets=None, lignes=[],
                            session=self.s.etat.get('session'), scenario=o['scenario'])
        threading.Thread(target=self._executer, args=(o, self.travail), daemon=True).start()
        self._signaler()
        return self.travail

    def _taille(self):
        return (self.s.etat.get('total_sauvegardes') or {}).get('octets', 0)

    def _executer(self, o, t):
        import json
        t0, avant, dernier = time.time(), self._taille(), [0.0]

        def sortie(ligne):
            if ligne:
                t['lignes'].append(ligne)
                if time.time() - dernier[0] > 0.4:
                    dernier[0] = time.time()
                    self._signaler()
        try:
            if o['outil'] == 'RMAN':
                code = labo.rman(o['commandes'], sortie)
                ok = code == 0 and not any('RMAN-00569' in l for l in t['lignes'])
            elif o['outil'] == 'SQL':
                code = labo.sqlplus(o['commandes'], sortie, tolerer=o['tolere'])
                erreurs = [l for l in t['lignes'] if l.startswith(('ORA-', 'SP2-'))]
                ok = any('ORA-01157' in l for l in erreurs) if o['tolere'] else code == 0 and not erreurs
            else:
                ok = True
                for c in o['commandes']:
                    if labo.diffuser(c.split(), '', sortie) != 0:
                        ok = False
                        break
        except Exception as e:
            sortie('Connexion interrompue : %s' % e)
            ok = False
        t['duree'] = round(time.time() - t0, 1)
        if o['id'] == 'reinitialiser' and ok:
            self.s.demande_session = t['session']
        self.s.reveil.set()
        time.sleep(2.5)                          # laisse la surveillance relire Oracle
        if o['outil'] == 'RMAN' and self._taille() > avant:
            t['octets'] = self._taille() - avant
        if o['id'] == 'verifier_donnees':
            # Le resultat vient de la comparaison actuelle, jamais d'une verification plus ancienne.
            e = self.s.etat
            v, c = e.get('verification'), e.get('comparaison') or {}
            lignes = '%s lignes identiques sur %s' % (c.get('identiques', '?'), c.get('avant', '?'))
            ok = ok and bool(v) and bool(c) and not c['modifie'] and c['differences'] == 0
            sortie('Récupération réussie : toutes les lignes sont identiques à la référence.' if ok
                   else 'ECHEC : données modifiées depuis la vérification de %s (%s).' % (horloge.afficher(v['heure'])[11:], lignes) if v
                   else 'ECHEC : récupération non prouvée (%s) : %s.' % (lignes, ' ; '.join(e.get('manques') or ['aucune panne complète constatée'])))
        if o['id'] in ('reinitialiser', 'v3_session') and ok:
            t['session'] = self.s.etat.get('session')      # la reinitialisation ouvre la nouvelle demonstration
        t['statut'] = 'réussie' if ok else 'échec'
        self.journal = ([{k: v for k, v in t.items() if k != 'lignes'} | {'lignes': t['lignes'][-300:]}] + self.journal)[:120]
        (labo.DATA / 'operations.json').write_text(json.dumps(self.journal, ensure_ascii=False), encoding='utf-8')
        self.verrou.release()
        self._signaler()
