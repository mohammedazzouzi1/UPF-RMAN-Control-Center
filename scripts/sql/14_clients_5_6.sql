-- Deux clients valides APRES la derniere sauvegarde.
WHENEVER SQLERROR EXIT FAILURE
ALTER SESSION SET CONTAINER = XEPDB1;
INSERT INTO rman_demo.clients VALUES (5, 'Omar', 'apres les sauvegardes');
INSERT INTO rman_demo.clients VALUES (6, 'Nora', 'apres les sauvegardes');
COMMIT;
ALTER SESSION SET CONTAINER = CDB$ROOT;
ALTER SYSTEM ARCHIVE LOG CURRENT;
SELECT sequence#, status, archived FROM v$log ORDER BY sequence#;
SELECT MAX(sequence#) AS derniere_archive FROM v$archived_log;
ALTER SESSION SET CONTAINER = XEPDB1;
SELECT * FROM rman_demo.clients ORDER BY id;
SET ECHO OFF HEADING OFF FEEDBACK OFF TERMOUT OFF
SPOOL /labo/resultats/avant.txt
SELECT id||'|'||nom||'|'||etape FROM rman_demo.clients ORDER BY id;
SPOOL OFF
