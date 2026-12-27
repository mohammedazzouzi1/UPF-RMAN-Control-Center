-- Supprime UNIQUEMENT TBS_RMAN et RMAN_DEMO, apres controle. Les sauvegardes restent.
WHENEVER SQLERROR EXIT FAILURE
SET ECHO OFF
ALTER SESSION SET CONTAINER = XEPDB1;
DECLARE n NUMBER;
BEGIN
  SELECT COUNT(*) INTO n FROM dba_segments
   WHERE (tablespace_name = 'TBS_RMAN' AND owner <> 'RMAN_DEMO')
      OR (owner = 'RMAN_DEMO' AND tablespace_name <> 'TBS_RMAN');
  IF n > 0 THEN RAISE_APPLICATION_ERROR(-20004, 'Objets inattendus : refus.'); END IF;
  SELECT COUNT(*) INTO n FROM dba_tablespaces WHERE tablespace_name = 'TBS_RMAN';
  IF n = 1 THEN EXECUTE IMMEDIATE 'DROP TABLESPACE tbs_rman INCLUDING CONTENTS AND DATAFILES'; END IF;
  SELECT COUNT(*) INTO n FROM dba_users WHERE username = 'RMAN_DEMO';
  IF n = 1 THEN EXECUTE IMMEDIATE 'DROP USER rman_demo CASCADE'; END IF;
END;
/
PROMPT Objets de demonstration supprimes.
