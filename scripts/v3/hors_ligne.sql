-- Garde-fous : un seul fichier, le bon chemin, seulement la boutique, niveaux 0 et 1 de cette session presents.
SET FEEDBACK OFF
ALTER SESSION SET CONTAINER = XEPDB1;
SET SERVEROUTPUT ON
DECLARE n NUMBER; f NUMBER; debut NUMBER;
BEGIN
  SELECT COUNT(*), MAX(d.file#) INTO n, f FROM v$datafile d JOIN v$tablespace t ON t.ts# = d.ts# AND t.con_id = d.con_id
   WHERE t.name = 'TBS_VENTES' AND d.name = '/opt/oracle/oradata/XE/XEPDB1/ventes01.dbf';
  IF n <> 1 THEN RAISE_APPLICATION_ERROR(-20001, 'Fichier de la boutique introuvable : arret.'); END IF;
  SELECT COUNT(*) INTO n FROM dba_segments WHERE tablespace_name = 'TBS_VENTES' AND owner <> 'BOUTIQUE';
  IF n <> 0 THEN RAISE_APPLICATION_ERROR(-20002, 'Objets etrangers dans TBS_VENTES : arret.'); END IF;
  SELECT MAX(scn) KEEP (DENSE_RANK LAST ORDER BY session_id) INTO debut FROM boutique.sessions;
  SELECT COUNT(DISTINCT b.incremental_level) INTO n FROM v$backup_datafile b JOIN v$datafile d ON d.file# = b.file# AND d.creation_change# = b.creation_change#
   WHERE d.file# = f AND b.incremental_level IN (0, 1) AND b.checkpoint_change# >= debut;
  IF n <> 2 THEN RAISE_APPLICATION_ERROR(-20003, 'Niveau 0 ou niveau 1 de cette session absent : arret.'); END IF;
  dbms_output.put_line('Controles reussis : fichier ' || f || ', niveaux 0 et 1 de la session presents.');
END;
/
SET FEEDBACK ON
ALTER TABLESPACE tbs_ventes OFFLINE IMMEDIATE;
SELECT tablespace_name, status FROM dba_tablespaces WHERE tablespace_name = 'TBS_VENTES';
ALTER SESSION SET CONTAINER = CDB$ROOT;
