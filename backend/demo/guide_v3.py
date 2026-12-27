"""Parcours guide du mode Entreprise : 14 etapes. Les commandes affichees sont celles que l'application execute."""
import entreprise

RUN = 'docker exec {C} bash /labo/scripts/v3/%s'
T = entreprise.TBS
PDB = 'ALTER SESSION SET CONTAINER = XEPDB1;'


def etapes(conteneur):
    e = []

    def s(op, fen, titre, cmd, pourquoi, params, attendu, darija, dire):
        e.append(dict(numero=len(e) + 1, operation='v3_' + op, fen=fen, titre=titre, cmd=[c.replace('{C}', conteneur) for c in cmd], pourquoi=pourquoi, params=params,
                      attendu=attendu, darija=darija, dire=dire, resultat_reference='', note_reference=None))

    s('controle', 'SQL', 'Contrôler le laboratoire et le lot A',
      ['SELECT name, log_mode, open_mode FROM v$database;', PDB, 'SELECT lot, factures, lignes FROM boutique.imports ORDER BY lot;', 'ALTER SESSION SET CONTAINER = CDB$ROOT;'],
      'Partir d’un état connu : la boutique contient déjà les ventes de décembre 2010 à octobre 2011.',
      [('ARCHIVELOG', 'Oracle garde une copie des journaux : indispensable pour tout récupérer'), ('boutique.imports', 'table qui note chaque lot chargé')],
      'ARCHIVELOG, READ WRITE, lot A : 21 423 factures et 431 673 lignes.',
      'L-boutique fiha les ventes 7tal octobre, w l-base f ARCHIVELOG.', 'Notre boutique contient de vraies ventes : 431 673 lignes de factures sont déjà dans Oracle.')
    s('niveau0', 'RMAN', 'Sauvegarde de niveau 0', ["BACKUP INCREMENTAL LEVEL 0 TABLESPACE %s TAG 'V3_N0';" % T],
      'Faire la copie de base du tablespace des ventes. Elle contient seulement le lot A.',
      [('INCREMENTAL LEVEL 0', 'tous les blocs utilisés ; base des niveaux 1'), ('TABLESPACE %s' % T, 'seulement les ventes, dans la PDB XEPDB1'), ('TAG', 'nom facile à retrouver')],
      'Finished backup, puis Autobackup du control file.', 'Niveau 0 : l-copie l-kamla dyal les ventes.', 'Je fais la sauvegarde de base du tablespace des ventes.')
    s('lot_b', 'SQL', 'Novembre : valider le lot B', ['@/labo/scripts/v3/lot_B.sql'],
      'La boutique continue de vendre après la sauvegarde.',
      [('@fichier', 'exécute un script SQL'), ('une seule transaction', 'tout le lot est validé, ou rien')],
      'Lot B valide : 3462 factures, 84711 lignes.', 'Zadou les ventes dyal novembre mora niveau 0.', 'Les ventes de novembre arrivent après le niveau 0 : elles ne sont pas dans cette sauvegarde.')
    s('niveau1', 'RMAN', 'Sauvegarde de niveau 1 différentielle', ["BACKUP INCREMENTAL LEVEL 1 TABLESPACE %s TAG 'V3_N1';" % T],
      'Sauvegarder seulement les blocs changés depuis le niveau 0.',
      [('INCREMENTAL LEVEL 1', 'différentielle par défaut : depuis le dernier niveau 1 ou 0')],
      'Finished backup. Elle est environ cinq fois plus petite que le niveau 0.', 'Niveau 1 kay-copier ghir li tbeddel.', 'Le niveau 1 est plus petit : il contient seulement les changements de novembre.')
    s('lot_c', 'SQL', 'Décembre : valider le lot C et archiver le journal',
      ['@/labo/scripts/v3/lot_C.sql', '@/labo/scripts/v3/facture_temoin.sql', 'ALTER SYSTEM ARCHIVE LOG CURRENT;'],
      'Ces ventes ne sont dans AUCUNE sauvegarde. Elles existent seulement dans le fichier et dans les journaux redo.',
      [('facture 581587', 'notre témoin : la toute dernière vente de la boutique'), ('ARCHIVE LOG CURRENT', 'ferme le journal en cours et l’archive ; se lance dans CDB$ROOT')],
      'Lot C valide : 1015 factures, 25525 lignes. Facture 581587 : 15 lignes, 249.45 GBP d’origine, soit 3282.76 MAD.',
      'Had les ventes ma kaynin f 7ta backup, ghir f les journaux.', 'La facture 581587 est validée après la dernière sauvegarde. Peut-on la retrouver si le fichier est perdu ?')
    s('reference', 'PS', 'Figer la référence de toutes les lignes', [RUN % 'figer_reference.sh'],
      'Garder une preuve indépendante : toutes les lignes, triées par clé, sont écrites hors de la base avec leur empreinte.',
      [('SHA-256', 'empreinte : un seul caractère changé donne une autre valeur'), ('ORDER BY clé', 'même ordre à chaque fois : la méthode est reproductible')],
      'Une empreinte par table, puis « Reference de la session … figee ».', 'Kan-khebbiw copie dyal ga3 les lignes b l-empreinte dyalha bach nqarnou men be3d.',
      'Avant l’incident, je fige une photographie complète, gardée hors du fichier de données.')
    s('valider', 'RMAN', 'Relire N0, N1 et les journaux nécessaires', ['LIST BACKUP OF TABLESPACE %s;' % T, 'VALIDATE BACKUPSET {JEUX};', 'RESTORE ARCHIVELOG FROM SEQUENCE {SEQ_A} UNTIL SEQUENCE {SEQ_B} VALIDATE;'],
      'Ne jamais provoquer une panne sans avoir relu tout ce qui servira à la reprise.',
      [('VALIDATE BACKUPSET', 'relit en entier les deux jeux ; leurs numéros sont les « BS Key » de LIST BACKUP'), ('FROM SEQUENCE … UNTIL SEQUENCE', 'les journaux écrits entre le niveau 1 et la dernière vente'), ('VALIDATE', 'lit sans rien restaurer')],
      'validation complete pour chaque jeu, puis scanning archived log pour chaque journal.', 'Kan-t2ekkdou belli les backups w les journaux kaytqraw mezyan.',
      'RMAN relit les deux sauvegardes et les journaux : j’ai tout ce qu’il faut pour récupérer.')
    s('hors_ligne', 'SQL', 'Mettre le tablespace des ventes hors ligne', ['@/labo/scripts/v3/hors_ligne.sql'],
      'Le script contrôle le fichier et les sauvegardes de la session, puis coupe l’accès aux ventes seulement.',
      [('OFFLINE IMMEDIATE', 'coupe sans écrire dans le fichier : RECOVER sera obligatoire'), ('contrôles', 'bon fichier, seulement la boutique, niveaux 0 et 1 présents')],
      'Controles reussis, TBS_VENTES OFFLINE.', 'Kan-tfiw ghir les ventes, l-base mazal khddama.', 'Seul le tablespace des ventes est arrêté ; le reste de la base continue.')
    s('panne', 'PS', 'Simuler la perte du fichier', [RUN % 'panne.sh'],
      'Renommer le seul fichier ventes01.dbf. Rien n’est supprimé et SYSTEM, SYSAUX et UNDO ne sont pas touchés.',
      [('mv -nv', 'renomme sans jamais écraser un ancien fichier, et affiche ce qui est fait')],
      "'ventes01.dbf' -> 'ventes01.PANNE'.", 'Bddelna smiyt l-fichier, bhal ila tkhser.', 'Le fichier des ventes devient introuvable pour Oracle.')
    s('erreur', 'SQL', 'Constater l’erreur Oracle', [PDB, 'ALTER TABLESPACE tbs_ventes ONLINE;', 'SELECT COUNT(*) FROM boutique.lignes;', 'ALTER SESSION SET CONTAINER = CDB$ROOT;'],
      'Montrer que la panne est réelle : Oracle refuse la remise en ligne et la lecture.',
      [('ORA-01157', 'Oracle ne trouve plus le fichier'), ('ORA-00376', 'les ventes ne peuvent pas être lues')],
      'ORA-01157, ORA-01110, puis ORA-00376. Ces erreurs sont voulues.', 'Oracle ma lqach l-fichier : les ventes ma kaytqrawch.', 'Voici l’erreur réelle : les ventes sont indisponibles.')
    s('restore', 'RMAN', 'RESTORE : ramener le fichier', ['RESTORE TABLESPACE %s;' % T],
      'Recopier le fichier depuis le niveau 0. À ce moment, il contient seulement les ventes jusqu’à octobre.',
      [('RESTORE', 'remet le fichier physique, pas encore les derniers changements')], 'restoring datafile …, Finished restore.', 'RESTORE kay-rje3 l-fichier mn niveau 0.',
      'RESTORE ramène le fichier, dans l’état du niveau 0.')
    s('recover', 'RMAN', 'RECOVER : rejouer les changements', ['RECOVER TABLESPACE %s;' % T],
      'Appliquer le niveau 1 (novembre), puis les journaux redo (décembre), jusqu’à la dernière vente validée.',
      [('niveau 1', 'ramène novembre'), ('journaux redo', 'ramènent décembre, donc la facture témoin')], 'media recovery complete, Finished recover.', 'RECOVER kay-zid novembre w décembre mn les journaux.',
      'RECOVER applique le niveau 1, puis rejoue les journaux jusqu’à la facture 581587.')
    s('en_ligne', 'SQL', 'Remettre en ligne et contrôler', [PDB, 'ALTER TABLESPACE tbs_ventes ONLINE;', "SELECT tablespace_name, status FROM dba_tablespaces WHERE tablespace_name = 'TBS_VENTES';", 'SELECT * FROM v$recover_file;',
      entreprise.SQL_TEMOIN, 'ALTER SESSION SET CONTAINER = CDB$ROOT;'],
      'Rouvrir les ventes et chercher la facture témoin.', [('v$recover_file', 'fichiers qui attendent encore une récupération : doit être vide'), ('* %s' % entreprise.devise.TAUX['taux'], 'conversion en dirhams à l’affichage ; la valeur d’origine reste en GBP')],
      'ONLINE, no rows selected, facture 581587 : 15 lignes, 3282.76 MAD.', 'L-facture rj3at : 15 lignes, 3282.76 dirham.', 'La facture validée après la dernière sauvegarde est revenue.')
    s('comparer', 'PS', 'Comparer toutes les données', [RUN % 'comparer.sh'],
      'Une facture ne suffit pas : on relit toutes les lignes dans Oracle et on les compare une par une à la référence.',
      [('identiques / modifiées / manquantes / ajoutées', 'résultat pour chaque table'), ('aucun CSV source', 'les données viennent seulement de RESTORE et RECOVER')],
      '541909 lignes identiques, 0 différence.', 'Qarenna ga3 les lignes : ma da3 walou, ma tbeddel walou.', 'Les 541 909 lignes sont identiques : aucune vente validée n’est perdue.')
    return e
