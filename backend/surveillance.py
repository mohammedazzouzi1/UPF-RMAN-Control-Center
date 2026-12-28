"""Lit l'etat REEL d'Oracle toutes les deux secondes. Rien n'est invente ni simule."""
import datetime as dt, json, re, shutil, threading
import horloge, labo, preuves
from entreprise import Entreprise
from session import Session, ErreurOracle

FICHIER_ETAT = labo.DATA / 'etat.json'
FICHIER_SCENARIO = labo.DATA / 'scenario.txt'
SCENARIOS = ('entreprise', 'six')
D = "to_char(%s,'YYYY-MM-DD HH24:MI:SS')"


def J(colonnes):
    """'nom expr, ...' -> json_object('nom' value expr, ...)."""
    paires = ', '.join("'%s' value %s" % (n, x) for n, x in colonnes)
    return 'json_object(%s returning varchar2(4000))' % paires


class Surveillance:
    def __init__(self):
        self.verrou = threading.Condition()
        self.etat, self.version = {'chargement': True}, 0
        self.reveil = threading.Event()
        self.cdb, self.pdb = Session(None), Session('XEPDB1')
        try:
            self.memoire = json.loads(FICHIER_ETAT.read_text(encoding='utf-8'))
        except (OSError, ValueError):
            self.memoire = {}
        self.heure_bon = None                   # heure de la derniere lecture reussie des clients
        self.demande_session = None              # numero de session a clore apres une reinitialisation reussie

        try:
            self.scenario = FICHIER_SCENARIO.read_text().strip()
        except OSError:
            self.scenario = ''
        if self.scenario not in SCENARIOS:
            self.scenario = SCENARIOS[0]
        self.v3 = Entreprise(self)

    def changer(self, scenario):
        """Change de scenario. Refuse tant que le scenario actif a un tablespace hors ligne : aucun melange possible."""
        if scenario not in SCENARIOS:
            raise PermissionError('Scénario inconnu.')
        if scenario != self.scenario and self.etat.get('phase') not in ('normal', 'absent'):
            raise PermissionError('Terminez d’abord la récupération du scénario en cours : son tablespace est hors ligne.')
        self.scenario = scenario
        FICHIER_SCENARIO.write_text(scenario)
        self.reveil.set()

    def demarrer(self):
        threading.Thread(target=self._boucle, daemon=True).start()

    def _boucle(self):
        while True:
            try:
                etat = self.lire()
            except Exception as e:                       # la surveillance ne doit jamais s'arreter
                self.cdb.fermer()
                self.pdb.fermer()
                etat = {'erreur': str(e).split('\n')[0], 'conteneur': labo.etat_conteneur()}
            etat.setdefault('scenario', self.scenario)           # le scenario REELLEMENT lu, jamais celui qui vient d'etre choisi
            etat['session'] = self.memoire.get('session') if etat['scenario'] == 'six' else 'V3-%s' % (self.v3.memoire.get('session') or {}).get('id')
            with self.verrou:
                stable = lambda d: {k: v for k, v in d.items() if k != 'heure_base'}
                if stable(etat) != stable(self.etat):
                    self.etat, self.version = etat, self.version + 1
                    self.verrou.notify_all()
                elif 'heure_base' in etat:
                    self.etat['heure_base'] = etat['heure_base']      # l'heure doit rester a jour (journal)
            self.reveil.wait(2)
            self.reveil.clear()

    def _sauver(self):
        FICHIER_ETAT.write_text(json.dumps(self.memoire, ensure_ascii=False), encoding='utf-8')

    def lire(self):
        e = {'conteneur': labo.etat_conteneur()}
        if not e['conteneur']['actif']:
            self.cdb.fermer()
            self.pdb.fermer()
            e['erreur'] = e['conteneur']['message'] or 'Le conteneur est arrêté'
            return e
        c = self.cdb
        e['instance'] = c.une("select %s from v$instance" % J([('nom', 'instance_name'), ('statut', 'status'), ('version', 'version_full')]))
        e['base'] = c.une("select %s from v$database" % J([('nom', 'name'), ('log_mode', 'log_mode'), ('open_mode', 'open_mode')]))
        p = c.une("select %s from v$pdbs where name='XEPDB1'" % J([('nom', 'name'), ('open_mode', 'open_mode'), ('con', 'con_id')]))
        e['pdb'], pdb = p, int(p['con'])
        if p['open_mode'] != 'READ WRITE':
            # XEPDB1 pas encore ouverte : les vues sont incompletes, on n'efface surtout pas la memoire du scenario.
            e['erreur'] = 'XEPDB1 n’est pas encore ouverte (%s)' % p['open_mode']
            return e
        heure = c.une("select %s from dual" % J([('h', D % 'sysdate')]))['h']
        e['heure_base'], e['decalage'] = heure, horloge.mesurer(heure)       # l'affichage est converti, jamais les donnees
        e['disque_libre'] = shutil.disk_usage(labo.WEB).free // 1073741824       # la FRA peut grandir : le vrai disque compte aussi
        n = J([('n', 'count(*)')])
        e['sauvegardes'] = c.lignes("select %s from v$backup_set s join v$backup_piece p on p.set_stamp=s.set_stamp and p.set_count=s.set_count "
                  "order by p.completion_time desc, s.recid desc fetch first 60 rows only"
                  % J([('id', 's.recid'), ('type', 's.backup_type'), ('niveau', 's.incremental_level'), ('tag', 'p.tag'),
                       ('octets', 'p.bytes'), ('fin', D % 'p.completion_time'), ('statut', 'p.status')]))
        t = c.une("select %s from v$backup_piece where status='A'"
                  % J([('nombre', 'count(*)'), ('octets', 'nvl(sum(bytes),0)'), ('derniere', D % 'max(completion_time)')]))
        e['total_sauvegardes'] = t
        e['fra'] = c.une("select %s from v$recovery_file_dest" % J([('dossier', 'name'), ('limite', 'space_limit'),
                  ('utilise', 'space_used'), ('fichiers', 'number_of_files')]))
        e['historique'] = c.lignes("select %s from v$rman_status where operation<>'RMAN' and operation not like 'LIST%%' "
                  "and operation not like 'CONTROL FILE%%' order by start_time desc fetch first 40 rows only"
                  % J([('operation', 'operation'), ('statut', 'status'), ('objet', 'object_type'), ('debut', D % 'start_time'),
                       ('fin', D % 'end_time'), ('octets', 'output_bytes')]))
        e['rman_en_cours'] = bool(c.une("select %s from v$rman_status where status like 'RUNNING%%' and operation<>'RMAN'" % n)['n'])
        # Lectures supplementaires (lecture seule) pour le schema d'architecture et la FRA.
        e['redo'] = c.une("select %s from v$log where status='CURRENT'" % J([('groupe', 'group#'), ('sequence', 'sequence#'), ('octets', 'bytes'),
                  ('groupes', '(select count(*) from v$log)')]))
        e['archives'] = c.une("select %s from v$archived_log where status='A'"
                  % J([('nombre', 'count(*)'), ('sequence', 'max(sequence#)'), ('dernier', D % 'max(completion_time)')]))
        e['fra_detail'] = c.lignes("select %s from v$flash_recovery_area_usage where number_of_files>0"
                  % J([('type', 'file_type'), ('pct', 'percent_space_used'), ('fichiers', 'number_of_files')]))
        cours = c.lignes("select %s from v$rman_status where status like 'RUNNING%%' and operation<>'RMAN' order by start_time desc fetch first 1 rows only"
                  % J([('operation', 'operation'), ('objet', 'object_type')]))
        e['rman_operation'] = cours[0] if cours else None
        e['scenario'] = scenario = self.scenario
        if scenario == 'entreprise':
            self.v3.lire(e, pdb, heure)
        else:
            self._lire_six(e, c, pdb, heure)
        return e

    def _lire_six(self, e, c, pdb, heure):
        """Scenario pedagogique a six clients (V2.2, inchange)."""
        ts = c.une("select %s from cdb_tablespaces where con_id=%d and tablespace_name='TBS_RMAN'"
                   % (J([('nom', 'tablespace_name'), ('statut', 'status')]), pdb))
        f = c.une("select %s from v$datafile d join v$tablespace t on t.ts#=d.ts# and t.con_id=d.con_id "
                  "join v$datafile_header h on h.file#=d.file# where t.name='TBS_RMAN' and d.con_id=%d"
                  % (J([('num', 'd.file#'), ('nom', 'd.name'), ('statut', 'd.status'), ('scn', 'd.creation_change#'),
                        ('cree', D % 'd.creation_time'), ('erreur', 'h.error'), ('a_recuperer', 'h.recover'),
                        ('octets', 'd.bytes')]), pdb))
        e['tablespace'], e['datafile'] = ts or None, f or None
        num, scn = int(f.get('num', -1)), int(f.get('scn', -1))
        n = J([('n', 'count(*)')])
        e['a_recuperer'] = c.une("select %s from v$recover_file where file#=%d" % (n, num))['n']
        e['utilisateur_demo'] = bool(c.une("select %s from cdb_users where con_id=%d and username='RMAN_DEMO'" % (n, pdb))['n'])
        e['table_clients'] = bool(c.une("select %s from cdb_tables where con_id=%d and owner='RMAN_DEMO' and table_name='CLIENTS'" % (n, pdb))['n'])
        e['niveaux'] = [r['n'] for r in c.lignes("select distinct %s from v$backup_datafile where file#=%d and creation_change#=%d "
                  "and incremental_level is not null" % (J([('n', 'incremental_level')]), num, scn))]
        # Jeux de sauvegarde du fichier ACTUEL (numero de fichier et date de creation), avec le nom complet de la piece.
        e['jeux'] = c.lignes("select %s from v$backup_datafile b join v$backup_set s on s.set_stamp=b.set_stamp and s.set_count=b.set_count "
                  "join v$backup_piece p on p.set_stamp=s.set_stamp and p.set_count=s.set_count "
                  "where b.file#=%d and b.creation_change#=%d and b.incremental_level in (0,1) and p.status='A' order by s.recid"
                  % (J([('cle', 's.recid'), ('niveau', 'b.incremental_level'), ('etiquette', 'p.tag'), ('piece', 'p.handle'), ('fin', D % 'p.completion_time')]), num, scn))
        # Pieces relues jusqu'au bout par un VALIDATE termine sans erreur, tape dans l'application ou dans un terminal.
        lus = c.lignes("select %s from v$rman_status r join (select rman_status_recid i, rman_status_stamp t, filename from v$backup_async_io where type='INPUT' and status='FINISHED' "
                  "union select rman_status_recid, rman_status_stamp, filename from v$backup_sync_io where type='INPUT' and status='FINISHED') x on x.i=r.recid and x.t=r.stamp "
                  "where r.operation like '%%VALIDATE%%' and r.status='COMPLETED' and r.start_time>=(select creation_time from v$datafile where file#=%d) order by r.start_time"
                  % (J([('heure', D % 'r.start_time'), ('piece', 'x.filename')]), num)) if e['jeux'] else []
        cles = {j['piece']: j['cle'] for j in e['jeux']}
        e['lectures'] = [dict(cle=cles[l['piece']], heure=l['heure']) for l in lus if l['piece'] in cles]
        e['clients'], e['erreur_clients'], e['erreurs_clients'] = None, None, []
        if e['table_clients']:
            try:
                e['clients'] = self.pdb.lignes("select %s from rman_demo.clients order by id"
                                               % J([('id', 'id'), ('nom', 'nom'), ('etape', 'etape')]))
            except ErreurOracle as err:
                e['erreur_clients'], e['erreurs_clients'] = str(err), list(err.lignes)
        _, out = labo.docker('exec', labo.CONTENEUR, 'sh', '-c',
                             'test -f %s && echo DBF $(stat -c %%i %s); test -f %s && echo PANNE $(stat -c %%i %s); true'
                             % (labo.DBF, labo.DBF, labo.PANNE, labo.PANNE), delai=15)
        vus = dict(l.split()[:2] for l in out.splitlines() if l.startswith(('DBF ', 'PANNE ')))
        e['fichiers'] = dict(dbf='DBF' in vus, panne='PANNE' in vus, inode_dbf=vus.get('DBF'), inode_panne=vus.get('PANNE'))
        # Etape 13 : la remise en ligne refusee est ecrite par Oracle dans son journal d'alerte (application ou terminal).
        p = self.memoire.get('panne') or {}
        if ts and ts['statut'] == 'OFFLINE' and not e['fichiers']['dbf'] and not (p.get('erreurs') or {}).get('en_ligne'):
            _, alerte = labo.docker('exec', labo.CONTENEUR, 'tail', '-n', '400', labo.ALERTE, delai=15)
            borne = (dt.datetime.fromisoformat(heure) - dt.timedelta(seconds=15)).isoformat(sep=' ')
            e['tentative'] = preuves.tentative_en_ligne(alerte, num, p['heure'] if p and not p.get('retour') else borne)
        self._scenario(e, heure)

    def _scenario(self, e, heure):
        """Deduit la phase du scenario et conserve les preuves de la demonstration en cours."""
        m, avant = self.memoire, json.dumps(self.memoire, sort_keys=True)
        f, ts = e['datafile'], e['tablespace']

        # Une session = une demonstration. Elle change quand le fichier de demonstration disparait ou est remplace
        # (application ou terminal), ou apres une reinitialisation demandee sur un laboratoire deja vide.
        def nouvelle_session():
            n = m.get('session', 0) + 1
            m.clear()
            m['session'] = n
        demande, self.demande_session = self.demande_session, None
        if 'session' not in m or demande == m['session']:
            nouvelle_session()
        if not f or not ts:
            if m.get('scn'):
                nouvelle_session()
            phase = 'absent'
        else:
            if m.get('scn') != f['scn']:
                if m.get('scn'):
                    nouvelle_session()
                m['scn'] = f['scn']
            hors_ligne = ts['statut'] == 'OFFLINE'
            fic, p = e['fichiers'], m.get('panne')
            if hors_ligne and (not p or p.get('retour')):
                # Nouvelle mise hors ligne. « heure » est seulement la borne de recherche dans l'historique RMAN (marge de 15 s) ;
                # « observe » est le debut reellement observe, le seul utilise pour les durees.
                borne = (dt.datetime.fromisoformat(heure) - dt.timedelta(seconds=15)).isoformat(sep=' ')
                if p:
                    borne = max(borne, p['retour'])
                    if m.get('verifie'):
                        m.setdefault('bilans', []).append(dict(heure=m['verifie']['heure'], clients=len(m['verifie']['apres'])))
                m['panne'] = p = dict(heure=borne, observe=heure, reference=m.get('dernier_bon'), reference_heure=self.heure_bon,
                                      jeux=preuves.chaine(e.get('jeux')), fichier_perdu=False)
                m.pop('verifie', None)
            if fic['dbf'] and not (p and p.get('fichier_perdu') and not p.get('retour')):
                m['inode'] = fic.get('inode_dbf')              # identite du fichier avant la panne
            if p and hors_ligne:
                if not fic['dbf']:
                    p['fichier_perdu'] = True
                    p['panne_vue'] = p.get('panne_vue') or fic['panne']
                    if fic['panne'] and m.get('inode') and fic.get('inode_panne') == m['inode']:
                        p.setdefault('renomme', heure)
                if p['fichier_perdu'] and not fic['dbf']:
                    err = p.setdefault('erreurs', {})
                    lues = [l for l in e.get('erreurs_clients') or [] if re.search(r'\bfile %d\b' % f['num'], l)]
                    if lues and not err.get('lecture'):
                        err['lecture'] = dict(heure=heure, lignes=lues)
                    if e.get('tentative') and not err.get('en_ligne'):
                        err['en_ligne'] = e['tentative']
            if p:
                depuis = [h for h in e['historique'] if h['debut'] >= p['heure'] and h['statut'].startswith('COMPLETED')]
                for cle, prefixe in (('restore', 'RESTORE'), ('recover', 'RECOVER')):
                    h = next((h for h in depuis if h['operation'].startswith(prefixe) and 'VALIDATE' not in h['operation']), None)
                    if cle == 'restore' and p.get('fichier_perdu') and not fic['dbf']:
                        h = None                               # un RESTORE qui n'a pas ramene notre fichier ne compte pas
                    if h and not p.get('retour'):              # sinon on garde la valeur deja constatee (l'historique est limite)
                        p[cle], p[cle + '_fin'] = h['debut'], h['fin']
                    else:
                        p.setdefault(cle, None)
            # Etape 10 : pieces reellement relues par un VALIDATE termine, avant la panne eventuelle.
            q = preuves.scenario(p)
            suivis = {str(j['cle']) for j in (q.get('jeux') if q else None) or preuves.chaine(e.get('jeux'))}
            for l in e.get('lectures') or []:
                if str(l['cle']) in suivis and not (q and l['heure'] >= q.get('observe', q['heure'])):
                    m.setdefault('lectures', {}).setdefault(str(l['cle']), l['heure'])
            if hors_ligne:
                if not fic['dbf']:
                    phase = 'panne'
                elif preuves.recover_valable(p):
                    phase = 'recupere'
                elif p.get('restore'):
                    phase = 'restaure'
                else:
                    phase = 'hors_ligne'
            else:
                phase = 'normal'
                if p:
                    p.setdefault('retour', heure)
                if e['clients'] is not None:
                    if p and not m.get('verifie') and not preuves.manques(e, p):
                        m['verifie'] = dict(heure=heure, apres=e['clients'])
                    m['dernier_bon'], self.heure_bon = e['clients'], heure
        e['phase'] = phase
        e['panne'] = p = preuves.scenario(m.get('panne'))      # une mise hors ligne annulee sans perte n'est pas une panne
        e['verification'] = m.get('verifie')                   # bilan horodate, jamais modifie ensuite
        e['comparaison'] = preuves.comparaison(e, p, m.get('verifie'))
        e['manques'] = preuves.manques(e, p) if p and phase == 'normal' and p.get('fichier_perdu') and not m.get('verifie') else []
        e['bilans'] = m.get('bilans') or []
        e['jeux'] = preuves.chaine(e.get('jeux'))              # jeux actuels, utilises dans les commandes
        e['etapes'] = preuves.etapes(e, m)
        e['controle'] = preuves.controle(e, m)
        e['prochaine'] = preuves.prochaine(e['etapes'])
        e['dernier_etat_connu'] = m.get('dernier_bon')
        if json.dumps(m, sort_keys=True) != avant:
            self._sauver()
