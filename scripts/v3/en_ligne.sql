ALTER SESSION SET CONTAINER = XEPDB1;
ALTER TABLESPACE tbs_ventes ONLINE;
SELECT tablespace_name, status FROM dba_tablespaces WHERE tablespace_name = 'TBS_VENTES';
SELECT * FROM v$recover_file;
SELECT numero, COUNT(*) AS lignes, SUM(montant) AS montant_gbp, ROUND(SUM(montant) * 13.16, 2) AS montant_mad FROM boutique.lignes WHERE numero = '581587' GROUP BY numero;
ALTER SESSION SET CONTAINER = CDB$ROOT;
