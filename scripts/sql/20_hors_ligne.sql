-- Garde-fou : un seul fichier, le bon chemin, seulement nos objets, niveaux 0 et 1 presents.
WHENEVER SQLERROR EXIT FAILURE
SET ECHO OFF
DECLARE n NUMBER; f NUMBER; pdb NUMBER;
BEGIN
  SELECT con_id INTO pdb FROM v$containers WHERE name = 'XEPDB1';
  SELECT COUNT(*), MAX(d.file#) INTO n, f FROM v$datafile d
    JOIN v$tablespace t ON t.ts# = d.ts# AND t.con_id = d.con_id
   WHERE t.name = 'TBS_RMAN' AND d.con_id = pdb
     AND d.name = '/opt/oracle/oradata/XE/XEPDB1/tbs_rman01.dbf';
  IF n <> 1 THEN RAISE_APPLICATION_ERROR(-20001, 'Fichier du labo introuvable : arret.'); END IF;
  SELECT COUNT(*) INTO n FROM cdb_segments
   WHERE con_id = pdb AND tablespace_name = 'TBS_RMAN' AND owner <> 'RMAN_DEMO';
  IF n <> 0 THEN RAISE_APPLICATION_ERROR(-20002, 'Objets etrangers dans TBS_RMAN : arret.'); END IF;
  SELECT COUNT(DISTINCT b.incremental_level) INTO n FROM v$backup_datafile b
    JOIN v$datafile d ON d.file# = b.file# AND d.creation_change# = b.creation_change#
   WHERE d.file# = f AND b.incremental_level IN (0, 1);
  IF n <> 2 THEN RAISE_APPLICATION_ERROR(-20003, 'Sauvegardes niveau 0 et 1 absentes : arret.'); END IF;
END;
/
SET ECHO ON
ALTER SESSION SET CONTAINER = XEPDB1;
ALTER TABLESPACE tbs_rman OFFLINE IMMEDIATE;
SELECT tablespace_name, status FROM dba_tablespaces WHERE tablespace_name = 'TBS_RMAN';
