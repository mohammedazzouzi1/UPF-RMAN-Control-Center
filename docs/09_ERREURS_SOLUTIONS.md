# Erreurs et solutions

| Ce que vous voyez | Solution |
|---|---|
| « l'exécution de scripts est désactivée » | `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` |
| « Docker Desktop n'est pas installé » | installer Docker Desktop puis redémarrer |
| Moteur Docker arrêté | ouvrir Docker Desktop, attendre « Engine running » |
| WSL absent | PowerShell administrateur : `wsl --install`, puis redémarrer |
| Téléchargement de l'image refusé | vérifier Internet ; se connecter à https://container-registry.oracle.com si Oracle le demande |
| Port 1523 ou 8323 occupé | changer `ORACLE_PORT` ou `APP_PORT` dans `.env` |
| La base reste « starting » longtemps | attendre ; `docker logs RMAN_G4_V3` |
| « Une autre base Oracle tourne déjà » | arrêter vous-même l'autre laboratoire, ou libérer 4 Go de mémoire |
| « n'appartient pas à ce projet » ou « Le volume … est » | un autre laboratoire utilise ces noms ; changer les noms dans `.env`, rien n'est modifié |
| `ORA-20010`, `ORA-20011` | lot déjà chargé, ou lot précédent absent ; rien n'est modifié |
| « Interdit après la panne » | normal : les ventes doivent revenir par RESTORE et RECOVER |
| « Affichage interrompu. Nouvelle lecture de l’état réel… » | attendre deux secondes : la page se recharge seule. Sinon, touche F5. Oracle n'est pas touché |
| « ARRET : … » | un contrôle a refusé l'action ; lire la raison qui suit |
| « À confirmer » | une preuve manque ; lire la raison, on peut continuer |
| Un paquet Python est bloqué (Smart App Control) | **ne pas désactiver la protection** ; utiliser Python 3.12 officiel et signaler le message au groupe |
| « Un ancien fichier .PANNE existe » | `RESET_LAB.ps1` |
| Mot de passe de l'interface oublié | arrêter l'application, supprimer le dossier `data`, relancer : un nouveau est créé |
| Heure différente dans SQL*Plus | normal : Oracle a une heure de plus que le PC. L'application affiche l'heure du PC |
| « L'historique de cette démonstration n'est pas disponible ici » | la V3.1 a été ouverte pendant une panne ; terminer, puis ouvrir une nouvelle démonstration |
| « Disque du PC presque plein » | libérer de la place sur C: (3 Go au minimum) avant une sauvegarde |
| V3.0 relancée après la V3.1 : « Contrôle final en échec » dans `INSTALLER.bat` | la V3.0 attend une FRA de 10 Go ; ne pas réinstaller, utiliser `DEMARRER_APPLICATION.bat` |
| FRA presque pleine | ne plus lancer de sauvegarde complète ; demander de l'aide avant tout `DELETE BACKUP` |

Ne lancez jamais `docker compose down -v` ni `docker volume rm` : la base et les sauvegardes seraient effacées.
