# Relit en entier les jeux N0 et N1 de CETTE session et les journaux necessaires a RECOVER. Rien n'est restaure.
source /labo/scripts/v3/commun.sh
ETAT=$(lirep "select status from dba_tablespaces where tablespace_name='TBS_VENTES';"); [ "$ETAT" = ONLINE ] || arret "TBS_VENTES n'est pas en ligne ($ETAT)"
DEBUT=$(lirep 'select max(scn) keep (dense_rank last order by session_id) from boutique.sessions;' | tr -d '[:space:]')
FINC=$(lirep "select nvl(max(scn_fin),0) from boutique.imports where lot='C';" | tr -d '[:space:]'); [ "$FINC" -gt 0 ] || arret "le lot C n'est pas charge"
J="(select s.recid cle, b.incremental_level niveau, b.checkpoint_change# scn from v\$backup_datafile b join v\$backup_set s on s.set_stamp=b.set_stamp and s.set_count=b.set_count
 join v\$backup_piece p on p.set_stamp=s.set_stamp and p.set_count=s.set_count and p.status='A' join v\$datafile d on d.file#=b.file# and d.creation_change#=b.creation_change#
 where d.name='$DBF' and b.incremental_level in (0,1) and b.checkpoint_change#>=$DEBUT)"
N0=$(lire "select max(cle) from $J where niveau=0;" | tr -d '[:space:]'); [[ $N0 =~ ^[0-9]+$ ]] || arret 'aucun niveau 0 dans cette session'
CLES=$(lire "select listagg(cle, ', ') within group (order by cle) from $J where cle>=$N0;"); [[ $CLES == *,* ]] || arret 'aucun niveau 1 apres le niveau 0'
S1=$(lire "select max(scn) from $J where cle>=$N0;" | tr -d '[:space:]'); [ "$S1" -lt "$FINC" ] || arret 'une sauvegarde contient deja le lot C : la demonstration ne prouverait rien'
A=$(lire "select min(sequence#) from v\$archived_log where next_change#>$S1 and status='A' and dest_id=1;" | tr -d '[:space:]')
B=$(lire "select min(sequence#) from v\$archived_log where next_change#>$FINC and status='A' and dest_id=1;" | tr -d '[:space:]')
[[ $A =~ ^[0-9]+$ && $B =~ ^[0-9]+$ ]] || arret "le journal du lot C n'est pas encore archive : ALTER SYSTEM ARCHIVE LOG CURRENT"
N=$(lire "select count(distinct sequence#) from v\$archived_log where sequence# between $A and $B and status='A';" | tr -d '[:space:]'); [ "$N" -eq $((B - A + 1)) ] || arret "un journal manque entre $A et $B"
echo "Niveau 0 et niveau 1 de cette session : $CLES"; echo "Journaux necessaires : sequences $A a $B"
printf 'VALIDATE BACKUPSET %s;\nRESTORE ARCHIVELOG FROM SEQUENCE %s UNTIL SEQUENCE %s VALIDATE;\n' "$CLES" "$A" "$B" | rman target /
