-- La derniere vente de la boutique, avec un client connu et des montants tous positifs.
-- Oracle garde les livres sterling d'origine (GBP). 1 GBP = 13.16 MAD : Bank Al-Maghrib, cours de reference du 24/12/2026.
ALTER SESSION SET CONTAINER = XEPDB1;
SET LINESIZE 80 PAGESIZE 60 VERIFY OFF
DEFINE taux = 13.16
COLUMN pays FORMAT A8
COLUMN client FORMAT 999990
COLUMN lignes FORMAT 9990
COLUMN ligne FORMAT 999990
COLUMN code FORMAT A7
COLUMN produit FORMAT A31
COLUMN qte FORMAT 9990
COLUMN gbp FORMAT 9990.99
COLUMN mad FORMAT 99990.99
SELECT f.numero, TO_CHAR(f.date_facture, 'DD/MM/YYYY HH24:MI') AS date_facture, f.client_id AS client, f.pays, COUNT(*) AS lignes,
       SUM(l.montant) AS gbp, ROUND(SUM(l.montant) * &taux, 2) AS mad
  FROM boutique.factures f JOIN boutique.lignes l ON l.numero = f.numero WHERE f.numero = '581587'
 GROUP BY f.numero, f.date_facture, f.client_id, f.pays;
SELECT ligne_id AS ligne, code, TRIM(description) AS produit, quantite AS qte, montant AS gbp, ROUND(montant * &taux, 2) AS mad
  FROM boutique.lignes WHERE numero = '581587' ORDER BY ligne_id;
ALTER SESSION SET CONTAINER = CDB$ROOT;
