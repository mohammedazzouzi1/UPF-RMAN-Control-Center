"""Mode Entreprise : boutique en ligne (donnees UCI Online Retail). Lecture reelle d'Oracle et operations fixes."""
import json, re, time
import datetime as dt
from pathlib import Path
import devise, labo, preuves, preuves_v3 as pv
from session import ErreurOracle

DBF = '/opt/oracle/oradata/XE/XEPDB1/ventes01.dbf'
PANNE = '/opt/oracle/oradata/XE/XEPDB1/ventes01.PANNE'
MEMOIRE, IDENTITE = labo.DATA / 'etat_v3.json', labo.DATA / 'identite_v3.json'
RESULTATS = labo.WEB / 'resultats' / 'v3'
MANIFESTE = labo.WEB / 'donnees' / 'lots' / 'manifeste.json'
TEMOIN = '581587'
DISQUE_MINI = 3                                 # Go libres sur le PC, en plus de la limite de la FRA
SQL_TEMOIN = ("SELECT numero, COUNT(*) AS lignes, SUM(montant) AS montant_gbp, ROUND(SUM(montant) * %s, 2) AS montant_mad "
              "FROM boutique.lignes WHERE numero = '%s' GROUP BY numero;" % (devise.TAUX['taux'], TEMOIN))
D = "to_char(%s,'YYYY-MM-DD HH24:MI:SS')"
TBS = 'XEPDB1:TBS_VENTES'


def J(colonnes):
    return 'json_object(%s returning varchar2(4000))' % ', '.join("'%s' value %s" % c for c in colonnes)


def _json(f):
    try:
        return json.loads(f.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return None


def dossier_resultats(montages):
    """Dossier reellement monte dans le conteneur : la V3.1 suit aussi un laboratoire installe depuis une autre copie du projet."""
    source = next((m['Source'] for m in montages if m['Destination'] == '/labo/resultats'), '')
    d = re.match(r'^(?:/run/desktop/mnt/host|/host_mnt)/([a-z])/(.*)$', source)
    chemin = Path('%s:/%s' % (d[1].upper(), d[2]) if d else source) if source else None
    return chemin / 'v3' if chemin and chemin.is_dir() else labo.WEB / 'resultats' / 'v3'


def identite_docker():
    """Vrai seulement si le conteneur et ses deux volumes appartiennent au projet V3 regle dans .env."""
    projet = labo.reglage('COMPOSE_PROJECT_NAME', 'upf_rman_v3')
    code, out = labo.docker('inspect', '-f', '{{json .Config.Labels}}\n{{json .Mounts}}', labo.CONTENEUR, delai=10)
    if code:
        return 'conteneur illisible'
    etiquettes, montages = (json.loads(x) for x in out.strip().split('\n')[:2])
    volumes = {m['Destination']: m.get('Name') for m in montages}
    global RESULTATS
    RESULTATS = dossier_resultats(montages)
    if etiquettes.get('com.docker.compose.project') != projet:
        return 'ce conteneur n’appartient pas au projet %s' % projet
    for chemin, nom in (('/opt/oracle/oradata', projet + '_oradata'), ('/opt/oracle/fra', projet + '_fra')):
        if volumes.get(chemin) != nom:
            return 'le volume %s n’est pas %s' % (volumes.get(chemin), nom)
    return None


class Entreprise:
    def __init__(self, surveillance):
        self.s = surveillance
        self.memoire = _json(MEMOIRE) or {}
        self.manifeste = _json(MANIFESTE)
        self.cache = dict(marque=None, empreinte=None, tableau=None, quand=0.0)
        self.controle = (0.0, 'pas encore controlee')

    # ---- identite : conteneur, volumes, base (DBID) et PDB
    def _identite(self, dbid):
        if time.time() - self.controle[0] > 20:
            probleme = identite_docker()
            if not probleme:
                connu = _json(IDENTITE)
                if not connu:
                    IDENTITE.write_text(json.dumps(dict(dbid=dbid, pdb='XEPDB1')), encoding='utf-8')
                elif connu['dbid'] != dbid:
                    probleme = 'la base (DBID %s) n’est pas celle enregistrée à l’installation (%s)' % (dbid, connu['dbid'])
            self.controle = (time.time(), probleme)
        return self.controle[1]

    def lire(self, e, pdb, heure):
        c, r = self.s.cdb, dict(base=e['base'])
        probleme = self._identite(c.une('select %s from v$database' % J([('d', 'dbid')]))['d'])
        r['identite'] = not probleme
        ts = c.une("select %s from cdb_tablespaces where con_id=%d and tablespace_name='TBS_VENTES'" % (J([('nom', 'tablespace_name'), ('statut', 'status')]), pdb)) or None
        f = c.une("select %s from v$datafile d left join v$datafile_header h on h.file#=d.file# where d.name='%s' and d.con_id=%d"
                  % (J([('num', 'd.file#'), ('nom', 'd.name'), ('scn', 'd.creation_change#'), ('cree', D % 'd.creation_time'), ('statut', 'd.status'), ('octets', 'd.bytes'), ('erreur', 'h.error')]), DBF, pdb)) or None
        r['tablespace'], r['datafile'] = ts, f
        _, out = labo.docker('exec', labo.CONTENEUR, 'sh', '-c', 'for x in %s %s; do test -f $x && echo $x $(stat -c %%i $x); done; true' % (DBF, PANNE), delai=15)
        vus = dict(l.split()[:2] for l in out.splitlines() if l.startswith('/'))
        r['fichiers'] = dict(dbf=DBF in vus, panne=PANNE in vus, inode_dbf=vus.get(DBF), inode_panne=vus.get(PANNE))
        m = self.memoire
        avant = json.dumps(m, sort_keys=True)
        if ts and f:
            self._sauvegardes(c, r, f)
            if ts['statut'] == 'ONLINE':
                self._tables(r)
            else:
                self.cache['signature'] = None                       # au retour en ligne, tout est relu
                try:
                    self.s.pdb.une('select %s from boutique.lignes where ligne_id=2' % J([('n', 'ligne_id')]))
                except ErreurOracle as err:
                    r['erreurs_lecture'] = [l for l in err.lignes if re.search(r'\bfile %d\b' % f['num'], l)]
                if not r['fichiers']['dbf'] and not ((m.get('panne') or {}).get('erreurs') or {}).get('en_ligne'):
                    p = m.get('panne') or {}
                    borne = p['heure'] if p and not p.get('retour') else (dt.datetime.fromisoformat(heure) - dt.timedelta(seconds=15)).isoformat(sep=' ')
                    _, alerte = labo.docker('exec', labo.CONTENEUR, 'tail', '-n', '400', labo.ALERTE, delai=15)
                    r['tentative'] = preuves.tentative_en_ligne(alerte, f['num'], borne, 'TBS_VENTES')
            r['historique'] = self._historique(c, e['historique'])
            ident = (r.get('session') or m.get('session') or {}).get('id')
            dossier = RESULTATS / ('session_%s' % ident)
            r['reference'], r['comparaison'] = _json(dossier / 'avant' / 'empreintes.json'), _json(dossier / 'comparaison.json')
            r['apres'] = _json(dossier / 'apres' / 'empreintes.json') if r['comparaison'] else None
        phase = pv.avancer(m, r, heure)
        if json.dumps(m, sort_keys=True) != avant:
            MEMOIRE.write_text(json.dumps(m, ensure_ascii=False), encoding='utf-8')
        etapes = pv.etapes(m, r, phase)
        p = pv._panne(m)
        jeux = pv.chaine(r.get('jeux'), (m.get('session') or {}).get('scn', 0)) if ts and f else []
        en_ligne = phase == 'normal'
        if en_ligne and self.cache['tableau']:
            m_dernier = dict(heure=self.cache['heure'], tableau=self.cache['tableau'])
        else:
            m_dernier = None
        e['phase'], e['etapes'], e['prochaine'], e['jeux'] = phase, etapes, pv.prochaine(etapes), jeux
        e['v3'] = dict(identite=probleme, tablespace=ts, datafile=f, fichiers=r['fichiers'], a_recuperer=r.get('a_recuperer'), session=m.get('session'), imports=m.get('imports'),
                       panne=p, etapes=etapes, prochaine=pv.prochaine(etapes), manques=pv.manques(m, r) if p and p.get('perdu') and en_ligne and not m.get('verifie') else [],
                       jeux=[dict(j, relu=(m.get('lectures') or {}).get(str(j['cle']))) for j in jeux],
                       sequences=[dict(sequence=x, relu=(m.get('journaux') or {}).get(str(x))) for x in m.get('sequences') or []],
                       reference=m.get('reference'), comparaison=r.get('comparaison'), apres=r.get('apres'), verification=m.get('verifie'), bilan=pv.bilan(m, r),
                       tableau=self.cache['tableau'] if en_ligne else None, lu=self.cache.get('heure') if en_ligne else None,
                       dernier=m_dernier or (dict(heure=self.cache['heure'], tableau=self.cache['tableau']) if self.cache['tableau'] else None), manifeste=self.manifeste)

    def _sauvegardes(self, c, r, f):
        num, scn = int(f['num']), int(f['scn'])
        jointure = ("from v$backup_datafile b join v$backup_set s on s.set_stamp=b.set_stamp and s.set_count=b.set_count join v$backup_piece p on p.set_stamp=s.set_stamp "
                    "and p.set_count=s.set_count where b.file#=%d and b.creation_change#=%d and p.status='A'" % (num, scn))
        r['jeux'] = c.lignes('select %s %s and b.incremental_level in (0,1) order by s.recid' % (J([('cle', 's.recid'), ('niveau', 'b.incremental_level'), ('scn', 'b.checkpoint_change#'),
                             ('etiquette', 'p.tag'), ('piece', 'p.handle'), ('octets', 'p.bytes'), ('fin', D % 'p.completion_time')]), jointure))
        r['sauvegardes_fichier'] = c.lignes('select %s %s order by s.recid desc fetch first 20 rows only' % (J([('cle', 's.recid'), ('scn', 'b.checkpoint_change#')]), jointure))
        r['a_recuperer'] = c.une('select %s from v$recover_file where file#=%d' % (J([('n', 'count(*)')]), num))['n']
        io = ("select rman_status_recid i, rman_status_stamp t, filename from v$backup_%s_io where type='%s' and status='FINISHED'")
        cles = {j['piece']: j['cle'] for j in r['jeux']}
        lus = c.lignes("select %s from v$rman_status r join (%s union %s) x on x.i=r.recid and x.t=r.stamp where r.operation like '%%VALIDATE%%' and r.status='COMPLETED' "
                       "and r.start_time>=(select creation_time from v$datafile where file#=%d) order by r.start_time"
                       % (J([('heure', D % 'r.start_time'), ('piece', 'x.filename')]), io % ('async', 'INPUT'), io % ('sync', 'INPUT'), num)) if r['jeux'] else []
        r['lectures'] = [dict(cle=cles[l['piece']], heure=l['heure']) for l in lus if l['piece'] in cles]
        r['journaux'] = c.lignes("select %s from v$archived_log where status='A' and dest_id=1 order by sequence# desc fetch first 200 rows only"
                                 % J([('sequence', 'sequence#'), ('premier', 'first_change#'), ('suivant', 'next_change#')]))
        r['journaux_relus'] = c.lignes("select %s from v$rman_status r join v$rman_output o on o.rman_status_recid=r.recid and o.rman_status_stamp=r.stamp "
                                       "join v$archived_log a on o.output like '%%scanning archived log '||a.name||'%%' where r.operation like '%%VALIDATE%%' and r.status='COMPLETED' and a.name is not null "
                                       "order by r.start_time" % J([('sequence', 'a.sequence#'), ('heure', D % 'r.start_time')]))
        self._restaures = {x['i'] for x in c.lignes("select distinct %s from (%s union %s) where filename='%s'" % (J([('i', 'i')]), io % ('async', 'OUTPUT'), io % ('sync', 'OUTPUT'), DBF))}

    def _historique(self, c, commun):
        recid = {(h['operation'], h['debut']): h['i'] for h in c.lignes("select %s from v$rman_status where operation like 'RESTORE%%' order by start_time desc fetch first 20 rows only"
                 % J([('i', 'recid'), ('operation', 'operation'), ('debut', D % 'start_time')]))}
        return [dict(h, notre_fichier=recid.get((h['operation'], h['debut'])) in self._restaures) for h in commun]

    def _tables(self, r):
        b = self.s.pdb
        try:
            r['session'] = b.une('select %s from boutique.sessions order by session_id desc fetch first 1 rows only' % J([('id', 'session_id'), ('debut', D % 'debut'), ('scn', 'scn')])) or None
            r['imports'] = {l.pop('lot'): l for l in b.lignes('select %s from boutique.imports' % J([('lot', 'lot'), ('session', 'session_id'), ('heure', D % 'heure'), ('scn', 'scn'), ('scn_fin', 'scn_fin'),
                            ('clients', 'clients'), ('produits', 'produits'), ('factures', 'factures'), ('lignes', 'lignes')]))}
            signature = json.dumps([r['session'], r['imports']], sort_keys=True)
            if signature != self.cache.get('signature'):          # un lot ou une session vient de changer : relire tout de suite
                self.cache.update(signature=signature, quand=0.0)
            r['empreinte'] = self._empreinte(b)
        except ErreurOracle as err:                              # objets pas encore crees, ou panne arrivee pendant la lecture
            r['session'] = r.get('session')
            r['erreurs_lecture'] = list(err.lignes)

    def _empreinte(self, b):
        """Empreinte du CONTENU, recalculee seulement quand Oracle signale un bloc modifie. Le tableau de bord suit."""
        k = self.cache
        if k['empreinte'] and time.time() - k['quand'] < 6:
            return k['empreinte']
        k['quand'] = time.time()
        marque = b.une('select %s from dual' % J([(t, "(select count(*)||'-'||max(ora_rowscn) from boutique.%s)" % t) for t in ('clients', 'produits', 'factures', 'lignes')]))
        if marque != k['marque']:
            h = lambda t, x: "(select count(*)||'-'||nvl(sum(ora_hash(%s)),0) from boutique.%s)" % (x, t)
            k['empreinte'] = b.une('select %s from dual' % J([
                ('clients', h('clients', "client_id||'|'||pays||'|'||lot")), ('produits', h('produits', "code||'|'||description||'|'||lot")),
                ('factures', h('factures', "numero||'|'||to_char(date_facture,'YYYYMMDDHH24MISS')||'|'||client_id||'|'||pays||'|'||genre||'|'||lot")),
                ('lignes', h('lignes', "ligne_id||'|'||numero||'|'||code||'|'||description||'|'||quantite||'|'||to_char(date_ligne,'YYYYMMDDHH24MISS')||'|'||prix"))]))
            k['tableau'], k['marque'] = self._tableau(b), marque
        k['heure'] = b.une('select %s from dual' % J([('h', D % 'sysdate')]))['h']
        return k['empreinte']

    def _tableau(self, b):
        gbp = lambda x: "to_char(nvl(%s,0),'FM999999990.000')" % x             # valeur exacte : la conversion en MAD se fait a l'affichage
        pos, neg = 'sum(case when l.montant>0 then l.montant end)', 'sum(case when l.montant<0 then l.montant end)'
        joint = 'boutique.lignes l join boutique.factures f on f.numero=l.numero'
        t = b.une('select %s from boutique.lignes l' % J([('lignes', 'count(*)'), ('ventes', gbp(pos)), ('retours', gbp(neg)), ('net', gbp('sum(l.montant)'))]))
        t.update(b.une('select %s from dual' % J([('factures', "(select count(*) from boutique.factures where genre='VENTE')"), ('annulations', "(select count(*) from boutique.factures where genre='ANNULATION')"),
                 ('ajustements', "(select count(*) from boutique.factures where genre='AJUSTEMENT')"), ('clients', '(select count(*) from boutique.clients)'), ('produits', '(select count(*) from boutique.produits)'),
                 ('sans_client', '(select count(*) from boutique.factures where client_id is null)'), ('derniere', "(select %s from boutique.factures)" % (D % 'max(date_facture)'))])))
        t['jours'] = b.lignes('select %s from %s group by trunc(f.date_facture) order by trunc(f.date_facture)' % (J([('jour', "to_char(trunc(f.date_facture),'YYYY-MM-DD')"), ('ventes', gbp(pos)), ('retours', gbp(neg)), ('lot', 'min(f.lot)')]), joint))
        t['lots'] = b.lignes('select %s from %s group by f.lot order by f.lot' % (J([('lot', 'f.lot'), ('lignes', 'count(*)'), ('factures', 'count(distinct f.numero)'), ('net', gbp('sum(l.montant)'))]), joint))
        t['produits_tete'] = b.lignes("select %s from boutique.lignes l join boutique.produits p on p.code=l.code where regexp_like(l.code,'^[0-9]') group by l.code order by sum(l.montant) desc fetch first 8 rows only"
                                      % J([('code', 'l.code'), ('nom', 'max(trim(p.description))'), ('net', gbp('sum(l.montant)')), ('unites', 'sum(l.quantite)')]))
        t['pays'] = b.lignes('select %s from %s group by f.pays order by sum(l.montant) desc fetch first 10 rows only' % (J([('pays', 'f.pays'), ('net', gbp('sum(l.montant)')), ('factures', 'count(distinct f.numero)')]), joint))
        t['temoin'] = facture(b, TEMOIN)
        return t


def facture(b, numero):
    if not re.fullmatch(r'[AC]?\d{6}', numero):
        return None
    f = b.une("select %s from boutique.factures f where numero='%s'" % (J([('numero', 'numero'), ('date', D % 'date_facture'), ('client', 'client_id'), ('pays', 'pays'), ('genre', 'genre'), ('lot', 'lot'),
              ('montant', "(select to_char(sum(montant),'FM999999990.000') from boutique.lignes l where l.numero=f.numero)")]), numero))
    if f:
        f['lignes'] = b.lignes("select %s from boutique.lignes where numero='%s' order by ligne_id" % (J([('id', 'ligne_id'), ('code', 'code'), ('nom', 'trim(description)'), ('quantite', 'quantite'),
                               ('prix', "to_char(prix,'FM999999990.000')"), ('montant', "to_char(montant,'FM999999990.000')")]), numero))
    return f or None


# ---- operations fixes du mode Entreprise
def ajouter(op):
    v, run = '@/labo/scripts/v3/', 'bash /labo/scripts/v3/'
    pdb = 'ALTER SESSION SET CONTAINER = XEPDB1;'
    op('v3_controle', 'Contrôler le laboratoire', 'SQL', ['SELECT name, log_mode, open_mode FROM v$database;', pdb, 'SELECT lot, factures, lignes FROM boutique.imports ORDER BY lot;'], 'Lecture seule : mode ARCHIVELOG et lots présents.', 'ARCHIVELOG, lot A présent.', 'lecture')
    op('v3_lot_a', 'Charger le lot A (hors séance)', 'SQL', [v + 'lot_A.sql'], 'Ventes de décembre 2010 à octobre 2011, en une seule transaction.', '431 673 lignes validées.', 'lot_a', True)
    op('v3_niveau0', 'Sauvegarde de niveau 0', 'RMAN', ["BACKUP INCREMENTAL LEVEL 0 TABLESPACE %s TAG 'V3_N0';" % TBS], 'Copie de base : tous les blocs utilisés du tablespace des ventes.', 'Finished backup.', 'n0')
    op('v3_lot_b', 'Valider les ventes de novembre', 'SQL', [v + 'lot_B.sql'], 'Lot B : 3 462 factures ajoutées après le niveau 0.', '84 711 lignes validées.', 'lot_b')
    op('v3_niveau1', 'Sauvegarde de niveau 1', 'RMAN', ["BACKUP INCREMENTAL LEVEL 1 TABLESPACE %s TAG 'V3_N1';" % TBS], 'Différentielle : seulement les blocs changés depuis le niveau 0.', 'Finished backup.', 'n1')
    op('v3_lot_c', 'Valider les dernières ventes', 'SQL', [v + 'lot_C.sql', v + 'facture_temoin.sql', 'ALTER SYSTEM ARCHIVE LOG CURRENT;'], 'Lot C : décembre 2011, dans aucune sauvegarde. Le journal est ensuite archivé.', '25 525 lignes, facture 581587 : 15 lignes, 3282.76 MAD.', 'lot_c')
    op('v3_reference', 'Figer la référence', 'SCRIPT', [run + 'figer_reference.sh'], 'Écrit toutes les lignes, triées par clé, hors du fichier de données, avec leur empreinte SHA-256.', 'Référence figée.', 'reference')
    op('v3_valider', 'Relire N0, N1 et les journaux', 'RMAN', ['LIST BACKUP OF TABLESPACE %s;' % TBS, 'VALIDATE BACKUPSET {JEUX};', 'RESTORE ARCHIVELOG FROM SEQUENCE {SEQ_A} UNTIL SEQUENCE {SEQ_B} VALIDATE;'],
       'RMAN relit en entier les sauvegardes de cette session et les journaux nécessaires, sans rien restaurer.', 'validation complete.', 'relire')
    op('v3_hors_ligne', 'Mettre TBS_VENTES hors ligne', 'SQL', [v + 'hors_ligne.sql'], 'Contrôle le fichier et les sauvegardes de la session, puis coupe l’accès aux ventes.', 'TBS_VENTES OFFLINE.', 'hors_ligne', True)
    op('v3_panne', 'Simuler la perte du fichier', 'SCRIPT', [run + 'panne.sh'], 'Renomme seulement ventes01.dbf. Réversible, rien n’est supprimé.', "'ventes01.dbf' -> 'ventes01.PANNE'", 'panne', True)
    op('v3_erreur', 'Constater l’erreur Oracle', 'SQL', [pdb, 'ALTER TABLESPACE tbs_ventes ONLINE;', 'SELECT COUNT(*) FROM boutique.lignes;'], 'Oracle refuse la remise en ligne et la lecture.', 'ORA-01157, ORA-01110, ORA-00376 (voulues).', 'erreur', tolere=True)
    op('v3_restore', 'RESTORE', 'RMAN', ['RESTORE TABLESPACE %s;' % TBS], 'Recopie le fichier depuis le niveau 0.', 'Finished restore.', 'restore', True)
    op('v3_recover', 'RECOVER', 'RMAN', ['RECOVER TABLESPACE %s;' % TBS], 'Applique le niveau 1, puis rejoue les journaux jusqu’à la dernière vente validée.', 'media recovery complete.', 'recover', True)
    op('v3_en_ligne', 'Remettre les ventes en ligne', 'SQL', [pdb, 'ALTER TABLESPACE tbs_ventes ONLINE;', "SELECT tablespace_name, status FROM dba_tablespaces WHERE tablespace_name = 'TBS_VENTES';", 'SELECT * FROM v$recover_file;',
       SQL_TEMOIN], 'Rouvre les ventes et contrôle qu’aucun fichier n’attend une récupération.', 'ONLINE, no rows selected, facture 581587 : 15 lignes, 3282.76 MAD.', 'en_ligne')
    op('v3_comparer', 'Comparer toutes les données', 'SCRIPT', [run + 'comparer.sh'], 'Relit toutes les lignes dans Oracle et les compare une par une à la référence. Aucun CSV source n’est utilisé.', '0 différence.', 'comparer')
    op('v3_session', 'Nouvelle démonstration', 'SCRIPT', [run + 'nouvelle_session.sh'], 'Retire les lots B et C et la copie .PANNE. Le lot A et toutes les sauvegardes restent.', 'Session ouverte.', 'session', True)


def empechement(besoin, e):
    v = e.get('v3')
    if not v:
        return 'Le mode Entreprise n’est pas actif.'
    if v['identite']:
        return 'Action refusée : %s.' % v['identite']
    if e.get('rman_en_cours'):
        return 'Une opération RMAN est déjà en cours (terminal ou application).'
    ph, lots, f = e['phase'], set(v['imports'] or {}), v['fichiers']
    ok = lambda n: v['etapes'][n - 1]['statut'] == 'validee'
    panne = bool(v['panne'])
    fra = e.get('fra') or {}
    if besoin in ('n0', 'n1') and e.get('disque_libre', 99) < DISQUE_MINI:
        return 'Disque du PC presque plein (moins de %d Go libres) : sauvegarde refusée.' % DISQUE_MINI
    if besoin in ('n0', 'n1') and fra and fra['limite'] - fra['utilise'] < 6e8:
        return 'Zone de récupération presque pleine : sauvegarde refusée.'
    if besoin.startswith('lot_') and panne:
        return 'Interdit après la panne : les ventes doivent revenir par RESTORE et RECOVER, pas par un nouvel import.'
    if besoin not in ('panne', 'erreur', 'restore', 'recover', 'en_ligne') and ph != 'normal':
        return 'Les ventes sont hors ligne.' if ph != 'absent' else 'La boutique n’est pas encore créée : lancez INSTALL.ps1.'
    if besoin == 'lecture': return None
    if besoin == 'lot_a': return 'Le lot A est déjà chargé.' if 'A' in lots else None
    if 'A' not in lots: return 'Chargez d’abord le lot A.'
    if besoin == 'n0': return 'Le lot B est déjà chargé : le niveau 0 doit venir avant.' if 'B' in lots else None
    if besoin == 'lot_b': return 'Le lot B est déjà chargé.' if 'B' in lots else None if ok(2) else 'Il faut d’abord la sauvegarde de niveau 0.'
    if besoin == 'n1': return 'Chargez d’abord le lot B.' if 'B' not in lots else 'Le lot C est déjà chargé : le niveau 1 doit venir avant.' if 'C' in lots else None
    if besoin == 'lot_c': return 'Le lot C est déjà chargé.' if 'C' in lots else None if ok(4) else 'Il faut d’abord la sauvegarde de niveau 1.'
    if besoin == 'reference': return 'La référence de cette session est déjà figée.' if v['reference'] else None if ok(5) else 'Validez d’abord le lot C et archivez son journal.'
    if besoin == 'relire': return None if ok(5) and not panne else 'Validez d’abord le lot C et archivez son journal.' if not panne else 'La relecture se fait avant la panne.'
    if besoin == 'hors_ligne':
        if panne: return 'Une panne a déjà eu lieu dans cette session : ouvrez une nouvelle démonstration.'
        if f['panne']: return 'Un ancien fichier ventes01.PANNE existe : ouvrez une nouvelle démonstration.'
        return None if ok(6) and ok(7) else 'Figez la référence et relisez les sauvegardes avant la panne.'
    if besoin == 'panne': return None if ph == 'hors_ligne' and f['dbf'] and not f['panne'] else 'Mettez d’abord TBS_VENTES hors ligne.'
    if besoin == 'erreur': return None if ph == 'panne' else 'Aucune panne en cours.'
    if besoin == 'restore': return None if ph == 'panne' else 'RESTORE se fait quand le fichier est perdu.'
    if besoin == 'recover': return None if ph == 'restaure' else 'Il faut d’abord RESTORE.'
    if besoin == 'en_ligne': return None if ph == 'recupere' else 'Il faut d’abord RESTORE puis RECOVER.'
    if besoin == 'comparer': return None if v['reference'] else 'Aucune référence figée dans cette session.'
    return None
