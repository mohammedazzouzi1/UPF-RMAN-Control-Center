# Ouvre une nouvelle demonstration : retire les lots B et C, garde le lot A et TOUTES les sauvegardes.
source /labo/scripts/v3/commun.sh
[ "$(lirep "select status from dba_tablespaces where tablespace_name='TBS_VENTES';")" = ONLINE ] || arret "TBS_VENTES n'est pas en ligne : terminez RESTORE, RECOVER et la remise en ligne"
[ -f "$DBF" ] || arret "fichier absent : $DBF"
if [ -e "$PANNE" ]; then [ "$(stat -c %i "$PANNE")" != "$(stat -c %i "$DBF")" ] || arret 'fichiers confondus'; rm -f "$PANNE"; echo "Ancienne copie ventes01.PANNE retiree (le fichier restaure est en service)."; fi
printf '%s\n' 'alter session set container=XEPDB1;' 'whenever sqlerror exit failure rollback' 'begin' \
 "  delete from boutique.lignes where numero in (select numero from boutique.factures where lot in ('B','C'));" "  delete from boutique.factures where lot in ('B','C');" \
 "  delete from boutique.produits where lot in ('B','C');" "  delete from boutique.clients where lot in ('B','C');" "  delete from boutique.imports where lot in ('B','C');" \
 '  insert into boutique.sessions select max(session_id)+1, sysdate, dbms_flashback.get_system_change_number from boutique.sessions;' '  commit;' 'end;' '/' | sqlplus -S / as sysdba | grep -E 'ORA-|SP2-' && arret 'nouvelle session impossible'
echo "Session $(session_v3) ouverte. Lots presents : $(lirep "select listagg(lot,', ') within group (order by lot) from boutique.imports;")"
