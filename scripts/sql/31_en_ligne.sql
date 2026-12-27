WHENEVER SQLERROR EXIT FAILURE
ALTER SESSION SET CONTAINER = XEPDB1;
ALTER TABLESPACE tbs_rman ONLINE;
SELECT tablespace_name, status FROM dba_tablespaces WHERE tablespace_name = 'TBS_RMAN';
SELECT * FROM rman_demo.clients ORDER BY id;
SELECT * FROM v$recover_file;
SET ECHO OFF HEADING OFF FEEDBACK OFF TERMOUT OFF
SPOOL /labo/resultats/apres.txt
SELECT id||'|'||nom||'|'||etape FROM rman_demo.clients ORDER BY id;
SPOOL OFF
