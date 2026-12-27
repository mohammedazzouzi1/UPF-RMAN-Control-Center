-- Ferme le journal courant et l archive : les dernieres ventes sont maintenant dans un journal archive.
ALTER SESSION SET CONTAINER = CDB$ROOT;
ALTER SYSTEM ARCHIVE LOG CURRENT;
