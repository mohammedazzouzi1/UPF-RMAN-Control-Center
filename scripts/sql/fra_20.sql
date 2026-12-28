-- Agrandit la zone de recuperation (FRA) a 20 Go, base ouverte. Aucune sauvegarde n'est touchee.
WHENEVER SQLERROR EXIT FAILURE
ALTER SYSTEM SET db_recovery_file_dest_size = 20G SCOPE=BOTH;
SHOW PARAMETER db_recovery_file
