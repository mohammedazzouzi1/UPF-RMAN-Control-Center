# Source unique du guide manuel : les commandes ecrites dans le guide sont celles qui sont testees ici.
#   python -I docs/guide.py test    execute les commandes dans le labo et enregistre les sorties reelles
#   python -I docs/guide.py         (re)ecrit docs/GUIDE_PRATIQUE.md
import json, os, re, shlex, subprocess, sys, time
ici = os.path.dirname(os.path.abspath(__file__))
C = 'RMAN_GROUPE_4'
DBF = '/opt/oracle/oradata/XE/XEPDB1/tbs_rman01.dbf'
PAN = '/opt/oracle/oradata/XE/XEPDB1/tbs_rman01.PANNE'
PDB = 'ALTER SESSION SET CONTAINER = XEPDB1;'
S = []
def s(qui, fen, titre, cmd, pourquoi, params, attendu, darija, dire):
    S.append(dict(qui=qui, fen=fen, titre=titre, cmd=cmd, pourquoi=pourquoi, params=params, attendu=attendu, darija=darija, dire=dire))
M, H = 'Partie 3', 'Partie 5'

s(M,'SQL','Vérifier le point de départ',
 ['SELECT name, log_mode, open_mode FROM v$database;','SHOW PARAMETER db_recovery_file_dest','SELECT COUNT(*) AS objets_demo FROM cdb_users WHERE username = \'RMAN_DEMO\';'],
 "Prouver que la base est prête et qu'il n'y a pas d'ancien objet de démonstration.",
 [('v$database','vue qui décrit la base'),('log_mode','ARCHIVELOG ou NOARCHIVELOG'),('SHOW PARAMETER','affiche un réglage')],
 "ARCHIVELOG, READ WRITE, FRA /opt/oracle/fra, 0 objet.",
 "Kan-t2ekkdou belli l-base f ARCHIVELOG w ma kayn walou qdim.",
 "La base est en mode ARCHIVELOG et la zone de récupération est configurée.")
s(M,'SQL','Créer le tablespace de démonstration',
 [PDB, "CREATE TABLESPACE tbs_rman DATAFILE '%s' SIZE 20M;" % DBF],
 "Isoler nos données dans un seul fichier : la panne ne touchera que lui.",
 [('ALTER SESSION SET CONTAINER','entrer dans la base pluggable XEPDB1'),('TABLESPACE tbs_rman','espace logique'),('DATAFILE','le fichier réel sur le disque'),('SIZE 20M','taille du fichier : 20 Mo')],
 "Session altered. Tablespace created.",
 "Sawbna blassa khassa b les données dyalna, f fichier wa7ed.",
 "Je crée un tablespace réservé à la démonstration.")
s(M,'SQL','Créer l\'utilisateur RMAN_DEMO',
 [PDB, 'CREATE USER rman_demo NO AUTHENTICATION DEFAULT TABLESPACE tbs_rman QUOTA UNLIMITED ON tbs_rman;'],
 "Avoir un propriétaire pour la table, sans mot de passe à gérer.",
 [('NO AUTHENTICATION','personne ne peut se connecter avec ce compte'),('DEFAULT TABLESPACE','ses objets vont dans tbs_rman'),('QUOTA UNLIMITED','droit d\'utiliser la place de ce tablespace')],
 "User created.",
 "Had l-compte ghir moul table, ma 3ndou mot de passe.",
 "Le compte possède la table mais ne permet aucune connexion.")
s(M,'SQL','Créer la table CLIENTS',
 [PDB, 'CREATE TABLE rman_demo.clients (id NUMBER PRIMARY KEY, nom VARCHAR2(30) NOT NULL, etape VARCHAR2(30) NOT NULL) TABLESPACE tbs_rman;'],
 "Avoir des données faciles à vérifier.",
 [('PRIMARY KEY','identifiant unique'),('VARCHAR2(30)','texte de 30 caractères maximum'),('NOT NULL','valeur obligatoire'),('TABLESPACE tbs_rman','la table est dans notre fichier')],
 "Table created.",
 "Table fiha l-id, smiya, w f ach mn marhala tzadet.",
 "La table est stockée dans le tablespace TBS_RMAN.")
s(M,'SQL','Insérer les clients 1 et 2',
 [PDB, "INSERT INTO rman_demo.clients VALUES (1,'Amine','avant niveau 0');", "INSERT INTO rman_demo.clients VALUES (2,'Sara','avant niveau 0');", 'COMMIT;', 'SELECT * FROM rman_demo.clients ORDER BY id;'],
 "Ces deux lignes seront contenues dans la sauvegarde de niveau 0.",
 [('INSERT INTO … VALUES','ajoute une ligne'),('COMMIT','valide définitivement'),('ORDER BY id','affiche dans l\'ordre')],
 "2 lignes, Commit complete.",
 "Zdna Amine w Sara w dernna COMMIT bach ytsajlou.",
 "Deux clients sont validés avant la première sauvegarde.")
s(M,'RMAN','Sauvegarde de niveau 0',
 ["BACKUP INCREMENTAL LEVEL 0 TABLESPACE XEPDB1:TBS_RMAN TAG 'DEMO_N0';"],
 "C'est la sauvegarde de base : elle contient tous les blocs utilisés.",
 [('BACKUP','sauvegarder'),('INCREMENTAL LEVEL 0','base de la stratégie incrémentale'),('TABLESPACE XEPDB1:TBS_RMAN','le tablespace TBS_RMAN de la PDB XEPDB1'),('TAG','nom facile à retrouver')],
 "Starting backup, Finished backup, puis Control File and SPFILE Autobackup.",
 "Niveau 0 hiya l-copie l-kamla, l-assas.",
 "Je fais la sauvegarde de base de niveau 0.")
s(M,'SQL','Insérer les clients 3 et 4',
 [PDB, "INSERT INTO rman_demo.clients VALUES (3,'Yassine','avant niveau 1');", "INSERT INTO rman_demo.clients VALUES (4,'Imane','avant niveau 1');", 'COMMIT;'],
 "Créer des changements après le niveau 0.", [('COMMIT','sans lui, les lignes ne sont pas définitives')],
 "1 row created (2 fois), Commit complete.",
 "Jdad mora niveau 0.", "J'ajoute deux clients après la sauvegarde de base.")
s(M,'RMAN','Sauvegarde de niveau 1',
 ["BACKUP INCREMENTAL LEVEL 1 TABLESPACE XEPDB1:TBS_RMAN TAG 'DEMO_N1';"],
 "Sauvegarder seulement les blocs changés depuis le niveau 0.",
 [('LEVEL 1','blocs modifiés depuis la dernière sauvegarde de niveau 1 ou 0 (différentielle)'),('TAG','DEMO_N1')],
 "Finished backup ; la sauvegarde est beaucoup plus petite.",
 "Niveau 1 kat-copier ghir li tbeddel.",
 "Le niveau 1 ne copie que les blocs modifiés.")
s(M,'SQL','Insérer les clients 5 et 6, puis archiver le journal',
 [PDB, "INSERT INTO rman_demo.clients VALUES (5,'Omar','apres les sauvegardes');", "INSERT INTO rman_demo.clients VALUES (6,'Nora','apres les sauvegardes');", 'COMMIT;',
  'ALTER SESSION SET CONTAINER = CDB$ROOT;', 'ALTER SYSTEM ARCHIVE LOG CURRENT;', PDB, 'SELECT * FROM rman_demo.clients ORDER BY id;'],
 "Ces deux clients ne sont dans aucune sauvegarde : ils seront récupérés grâce aux journaux redo.",
 [('ALTER SYSTEM ARCHIVE LOG CURRENT','ferme le journal courant et l\'archive'),('CDB$ROOT','cette commande se lance à la racine')],
 "Commit complete, System altered, 6 lignes.",
 "Omar w Nora ma kaynin f 7ta backup : ghadi yrj3ou b les archives.",
 "Les six clients sont validés ; les deux derniers ne sont que dans les journaux.")
s(M,'RMAN','Valider les sauvegardes avant la panne',
 ['LIST BACKUP OF TABLESPACE XEPDB1:TBS_RMAN;', 'RESTORE TABLESPACE XEPDB1:TBS_RMAN VALIDATE;', 'VALIDATE BACKUPSET {JEUX};', "RESTORE ARCHIVELOG FROM TIME 'SYSDATE-1/24' VALIDATE;"],
 "Ne jamais provoquer une panne sans savoir que la sauvegarde est lisible.",
 [('LIST BACKUP','liste les deux niveaux ; la colonne « BS Key » donne leurs numéros'),('RESTORE … VALIDATE','relit la sauvegarde que RESTORE utilisera (ici le niveau 0), sans rien restaurer'),('VALIDATE BACKUPSET n°, n°','relit en entier les jeux indiqués : niveau 0 et niveau 1. Les numéros changent à chaque démonstration'),("SYSDATE-1/24",'journaux de la dernière heure')],
 "DEMO_N0 et DEMO_N1 listés, puis « validation complete » pour chaque jeu relu.",
 "Qbel ma n-khesrou chi 7aja, kan-t2ekkdou belli l-backup khddam.",
 "Je liste les deux niveaux, puis RMAN relit en entier le niveau 0 et le niveau 1 : les deux sauvegardes sont lisibles.")
s(H,'SQL','Contrôler le fichier puis mettre le tablespace hors ligne',
 [PDB, "SELECT file_name FROM dba_data_files WHERE tablespace_name = 'TBS_RMAN';", "SELECT owner, segment_name FROM dba_segments WHERE tablespace_name = 'TBS_RMAN';", 'ALTER TABLESPACE tbs_rman OFFLINE IMMEDIATE;'],
 "Vérifier qu'on va toucher le bon fichier, qui contient seulement nos objets.",
 [('dba_data_files','liste des fichiers'),('dba_segments','objets stockés'),('OFFLINE IMMEDIATE','coupe l\'accès sans écrire dans le fichier (exige ARCHIVELOG)')],
 "Le chemin tbs_rman01.dbf, seulement RMAN_DEMO, Tablespace altered.",
 "Kan-chofou l-fichier w chkoun fih, 3ad kan-tfiw l-tablespace.",
 "Je vérifie que seul notre objet est concerné, puis je mets le tablespace hors ligne.")
s(H,'PS','Simuler la panne (renommer le fichier)',
 ['docker exec %s mv -nv %s %s' % (C, DBF, PAN)],
 "Simuler la perte du fichier sans rien détruire.",
 [('docker exec RMAN_GROUPE_4','exécuter dans notre conteneur'),('mv ancien nouveau','renommer'),('-n','ne jamais écraser un ancien fichier .PANNE'),('-v','affiche le renommage réellement fait'),('.PANNE','le fichier existe toujours sous ce nom')],
 "Une ligne « 'tbs_rman01.dbf' -> 'tbs_rman01.PANNE' ». Si rien ne s'affiche, un ancien .PANNE existe : réinitialiser d'abord.",
 "Bddelna smiyt l-fichier, bhal ila tms7, walakin nqdrou nrj3ouh.",
 "Je simule la perte du fichier de données.")
s(H,'SQL','Constater l\'erreur Oracle',
 [PDB, 'ALTER TABLESPACE tbs_rman ONLINE;', 'SELECT * FROM rman_demo.clients;'],
 "Montrer au professeur que la panne est réelle.", [('ONLINE','essaie de rouvrir le fichier')],
 "ORA-01157, ORA-01110 puis ORA-00376. Ces erreurs sont voulues.",
 "Oracle ma lqach l-fichier : hadi hiya l-panne.",
 "Oracle signale qu'il ne trouve plus le fichier de données.")
s(H,'RMAN','Restaurer le fichier',
 ['RESTORE TABLESPACE XEPDB1:TBS_RMAN;'],
 "Recopier le fichier depuis la sauvegarde de niveau 0.", [('RESTORE','remet le fichier physique, pas encore les derniers changements')],
 "restoring datafile …, restore complete.",
 "RESTORE kay-rje3 l-fichier mn l-backup.",
 "RESTORE recrée le fichier à partir de la sauvegarde.")
s(H,'RMAN','Récupérer les changements',
 ['RECOVER TABLESPACE XEPDB1:TBS_RMAN;'],
 "Appliquer le niveau 1 puis les journaux redo.", [('RECOVER','rejoue les changements jusqu\'au dernier COMMIT')],
 "DEMO_N1 utilisé, media recovery complete.",
 "RECOVER kay-zid ga3 li tbeddel mora l-backup.",
 "RECOVER applique la sauvegarde de niveau 1 et les journaux.")
s(H,'SQL','Remettre en ligne et vérifier les six clients',
 [PDB, 'ALTER TABLESPACE tbs_rman ONLINE;', 'SELECT * FROM rman_demo.clients ORDER BY id;', 'SELECT * FROM v$recover_file;'],
 "Prouver que rien n'est perdu.", [('v$recover_file','fichiers qui ont encore besoin d\'une récupération ; doit être vide')],
 "Tablespace altered, 6 lignes, no rows selected.",
 "Rj3ou les 6 clients kif ma kanou qbel l-panne, ma da3 ta enregistrement.",
 "Les six clients sont récupérés, sans aucune perte.")

# Les cinq parties : voir docs/11_PARTIES.md
for _i in [1, 2, 3, 4]: S[_i - 1]["qui"] = "Partie 1"
for _i in [5, 6, 7, 8]: S[_i - 1]["qui"] = "Partie 2"
for _i in [9, 10]: S[_i - 1]["qui"] = "Partie 3"
for _i in [11, 12, 13]: S[_i - 1]["qui"] = "Partie 4"
for _i in [14, 15, 16]: S[_i - 1]["qui"] = "Partie 5"

def lancer(x):
    x = dict(x, cmd=[c.replace('{JEUX}', jeux()) if '{JEUX}' in c else c for c in x['cmd']])
    if x['fen'] == 'PS':
        r = subprocess.run(shlex.split(x['cmd'][0]), capture_output=True, text=True)
        return (r.stdout + r.stderr).strip() or '(aucun message, code %d)' % r.returncode
    if x['fen'] == 'SQL':
        cmd = ['docker','exec','-i',C,'sqlplus','-S','/nolog']; entree = ['connect / as sysdba','set linesize 100 pagesize 100 tab off'] + x['cmd'] + ['exit']
    else:
        cmd = ['docker','exec','-i',C,'rman','target','/']; entree = x['cmd'] + ['exit']
    return subprocess.run(cmd, input='\n'.join(entree)+'\n', capture_output=True, text=True).stdout

def jeux():
    # Comme a la main : on lit la colonne BS Key de LIST BACKUP, dernier niveau 0 puis les niveaux 1 qui suivent.
    o = subprocess.run(['docker','exec','-i',C,'rman','target','/'], input='LIST BACKUP OF TABLESPACE XEPDB1:TBS_RMAN;\nexit\n', capture_output=True, text=True).stdout
    l = [(int(k), v) for k, v in re.findall(r'^(\d+)\s+Incr\s+([01])\s', o, re.M)]
    zero = max(k for k, v in l if v == '0')
    return ', '.join(str(k) for k, v in sorted(l) if k >= zero)

def resume(txt):
    l = [a.rstrip() for a in txt.splitlines() if a.strip()]
    l = [a for a in l if not re.match(r'(Recovery Manager|Copyright|RMAN>|\s*\d+>|connected to|using |allocated|input |Version )', a)]
    if len(l) > 24:
        cle = re.compile(r'Finished|media recovery|complete|DEMO_N|restoring|ORA-|Autobackup|Starting')
        l = [a for a in l if cle.search(a)][:24]
    return '\n'.join(a[:150] for a in l)

sorties = os.path.join(ici, 'sorties_manuelles.json')
if sys.argv[1:] == ['test']:
    res = []; t0 = time.time()
    for n, x in enumerate(S, 1):
        o = lancer(x); res.append(o)
        err = re.findall(r'(ORA-\d{5}|RMAN-00569|SP2-\d{4})', o)
        voulu = 'Constater' in x['titre']
        print(n, x['titre'], '->', sorted(set(err)) or 'sans erreur', flush=True)
        if (voulu and 'ORA-01157' not in err) or (not voulu and err): print(o); sys.exit('ECHEC etape %d' % n)
    six = re.findall(r'^\s*[1-6] (Amine|Sara|Yassine|Imane|Omar|Nora)\b', res[-1], re.M)
    if len(six) != 6: print(res[-1]); sys.exit('ECHEC : %d clients' % len(six))
    vieux = json.load(open(sorties, encoding='utf-8'))
    json.dump(dict(vieux, secondes=round(time.time()-t0), sorties=res, notes={}, dates={}), open(sorties,'w',encoding='utf-8'), ensure_ascii=False, indent=1)
    print('SUCCES : 6 clients, %d s de machine' % round(time.time()-t0)); sys.exit()

R = json.load(open(sorties, encoding='utf-8'))
ou = {'SQL':'Fenêtre **SQL*Plus** (invite `SQL>`), utilisateur SYS en SYSDBA','RMAN':'Fenêtre **RMAN** (invite `RMAN>`), connecté à la base `target`','PS':'Fenêtre **PowerShell** du PC'}
lang = {'SQL':'sql','RMAN':'text','PS':'powershell'}
L = [open(os.path.join(ici,'entete.md'), encoding='utf-8').read()]
courant = None
for n, x in enumerate(S, 1):
    if x['qui'] != courant:
        courant = x['qui']; L.append('\n---\n\n# %s\n' % courant)
    L.append('## Étape %d — %s\n' % (n, x['titre']))
    L.append('**Où :** %s.\n' % ou[x['fen']])
    L.append('```%s\n%s\n```\n' % (lang[x['fen']], '\n'.join(x['cmd']).replace('{JEUX}', '<n° niveau 0>, <n° niveau 1>')))
    L.append('**Pourquoi :** %s\n' % x['pourquoi'])
    L.append('**Paramètres :**\n' + '\n'.join('- `%s` : %s' % p for p in x['params']) + '\n')
    L.append('**Résultat attendu :** %s\n' % x['attendu'])
    L.append('**Résultat réellement obtenu (test du %s) :**\n```text\n%s\n```\n' % (R.get('dates', {}).get(str(n), '26/12'), resume(R['sorties'][n-1])))
    if str(n) in R.get('notes', {}): L.append('**Note :** %s\n' % R['notes'][str(n)])
    L.append('**Darija :** %s\n' % x['darija'])
    L.append('**À dire au professeur :** « %s »\n' % x['dire'])
L.append(open(os.path.join(ici,'fin.md'), encoding='utf-8').read())
open(os.path.join(ici,'GUIDE_PRATIQUE.md'),'w',encoding='utf-8').write('\n'.join(L))
print('guide ecrit :', len(S), 'etapes')
