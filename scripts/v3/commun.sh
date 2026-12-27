# Outils partages. Tout est lu dans Oracle au moment de l'appel : aucune cle, sequence ou date figee.
export NLS_LANG=AMERICAN_AMERICA.AL32UTF8
DBF=/opt/oracle/oradata/XE/XEPDB1/ventes01.dbf
PANNE=/opt/oracle/oradata/XE/XEPDB1/ventes01.PANNE
R=/labo/resultats/v3
arret() { echo "ARRET : $1"; exit 1; }
# lire "requete" : une seule valeur, en racine (CDB) ; lirep : dans XEPDB1
lire()  { printf 'set heading off feedback off pagesize 0 linesize 4000 tab off\n%s\n' "$1" | sqlplus -S / as sysdba | sed '/^$/d;s/[[:space:]]*$//'; }
lirep() { lire "alter session set container=XEPDB1;
$1"; }
session_v3() { local s; s=$(lirep 'select max(session_id) from boutique.sessions;' | tr -d '[:space:]'); [[ $s =~ ^[0-9]+$ ]] || arret "session illisible : $s"; echo "$s"; }
