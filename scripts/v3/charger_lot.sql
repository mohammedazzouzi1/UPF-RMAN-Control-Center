-- Charge un lot en UNE seule transaction : tout ou rien. Un lot deja charge est refuse, sans doublon.
SET VERIFY OFF FEEDBACK OFF
ALTER SESSION SET CONTAINER = XEPDB1;
SET SERVEROUTPUT ON
DECLARE
  s NUMBER; n NUMBER; d NUMBER; c NUMBER; p NUMBER; f NUMBER; l NUMBER;
BEGIN
  SELECT COUNT(*) INTO n FROM boutique.imports WHERE lot = '&1';
  IF n > 0 THEN RAISE_APPLICATION_ERROR(-20010, 'Lot &1 deja charge : rien n''est modifie.'); END IF;
  SELECT COUNT(*) INTO n FROM boutique.imports WHERE lot < '&1';
  IF n <> ASCII('&1') - 65 THEN RAISE_APPLICATION_ERROR(-20011, 'Le lot precedent manque : chargez les lots dans l''ordre A, B, C.'); END IF;
  SELECT MAX(session_id) INTO s FROM boutique.sessions;
  d := dbms_flashback.get_system_change_number;
  INSERT INTO boutique.clients SELECT client_id, pays, '&1' FROM boutique.ext_clients EXTERNAL MODIFY (LOCATION ('&1._clients.csv')); c := SQL%ROWCOUNT;
  INSERT INTO boutique.produits SELECT code, description, '&1' FROM boutique.ext_produits EXTERNAL MODIFY (LOCATION ('&1._produits.csv')); p := SQL%ROWCOUNT;
  INSERT INTO boutique.factures SELECT numero, TO_DATE(date_facture, 'YYYY-MM-DD HH24:MI:SS'), TO_NUMBER(client_id), pays, genre, lot
    FROM boutique.ext_factures EXTERNAL MODIFY (LOCATION ('&1._factures.csv')); f := SQL%ROWCOUNT;
  INSERT INTO boutique.lignes (ligne_id, numero, code, description, quantite, date_ligne, prix)
    SELECT ligne_id, numero, code, description, quantite, TO_DATE(date_ligne, 'YYYY-MM-DD HH24:MI:SS'), TO_NUMBER(prix, '99999999D999', q'[NLS_NUMERIC_CHARACTERS='. ']')
    FROM boutique.ext_lignes EXTERNAL MODIFY (LOCATION ('&1._lignes.csv')); l := SQL%ROWCOUNT;
  INSERT INTO boutique.imports VALUES ('&1', s, SYSDATE, d, NULL, c, p, f, l);
  COMMIT;
  UPDATE boutique.imports SET scn_fin = dbms_flashback.get_system_change_number WHERE lot = '&1';     -- SCN lu apres le COMMIT des ventes
  COMMIT;
  dbms_output.put_line('Lot &1 valide : ' || f || ' factures, ' || l || ' lignes, ' || c || ' nouveaux clients, ' || p || ' nouveaux produits.');
EXCEPTION WHEN OTHERS THEN ROLLBACK; RAISE;
END;
/
SET FEEDBACK ON
ALTER SESSION SET CONTAINER = CDB$ROOT;
