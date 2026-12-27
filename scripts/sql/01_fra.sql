-- Zone de recuperation (FRA) : d'abord la taille, ensuite le dossier.
WHENEVER SQLERROR EXIT FAILURE
ALTER SYSTEM SET db_recovery_file_dest_size = 10G SCOPE=BOTH;
ALTER SYSTEM SET db_recovery_file_dest = '/opt/oracle/fra' SCOPE=BOTH;
SHOW PARAMETER db_recovery_file
