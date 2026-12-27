# PANNE SIMULEE : renommage reversible du seul fichier de la boutique. Rien n'est supprime.
source /labo/scripts/v3/commun.sh
[ -f "$DBF" ] || arret "fichier absent : $DBF"
[ ! -e "$PANNE" ] || arret 'un ancien fichier ventes01.PANNE existe : ouvrez une nouvelle session'
[ "$(lire "select count(*) from v\$datafile d join v\$containers c on c.con_id=d.con_id where c.name='XEPDB1' and d.name='$DBF';" | tr -d '[:space:]')" = 1 ] || arret "ce fichier n'est pas connu de cette base"
[ "$(lirep "select status from dba_tablespaces where tablespace_name='TBS_VENTES';")" = OFFLINE ] || arret "TBS_VENTES doit d'abord etre hors ligne"
ls "$R"/session_*/avant/empreintes.json >/dev/null 2>&1 || arret "aucune reference figee : la recuperation ne pourrait pas etre prouvee"
mv -nv "$DBF" "$PANNE"; [ ! -e "$DBF" ] && [ -e "$PANNE" ] || arret 'le renommage a echoue'
ls -l /opt/oracle/oradata/XE/XEPDB1/
