-- Lecture seule : version, mode, PDB, zone de recuperation.
WHENEVER SQLERROR EXIT FAILURE
SELECT banner_full FROM v$version;
SELECT name, cdb, log_mode, open_mode FROM v$database;
ARCHIVE LOG LIST
SHOW PDBS
SHOW PARAMETER db_recovery_file
SELECT name FROM v$datafile ORDER BY file#;
SELECT COUNT(*) AS jeux_de_sauvegarde FROM v$backup_set;
