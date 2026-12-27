# Relit entierement les jeux de niveau 0 et de niveau 1 du fichier ACTUEL. Rien n'est restaure.
# Les numeros (BS Key) sont lus dans Oracle a chaque fois : ils changent a chaque demonstration.
JEUX=$(sqlplus -S / as sysdba <<'SQL'
set heading off feedback off pagesize 0
with j as (select s.recid cle, b.incremental_level niveau from v$backup_datafile b
  join v$backup_set s on s.set_stamp=b.set_stamp and s.set_count=b.set_count
  join v$backup_piece p on p.set_stamp=s.set_stamp and p.set_count=s.set_count and p.status='A'
  join v$datafile d on d.file#=b.file# and d.creation_change#=b.creation_change#
  where d.name='/opt/oracle/oradata/XE/XEPDB1/tbs_rman01.dbf' and b.incremental_level in (0,1))
select listagg(cle, ', ') within group (order by cle) from j where cle >= (select max(cle) from j where niveau=0);
SQL
)
JEUX=$(echo $JEUX)
case $JEUX in *,*) echo "Jeux a relire : $JEUX" ;; *) echo "Niveau 0 ou niveau 1 absent : arret."; exit 1 ;; esac
echo "VALIDATE BACKUPSET $JEUX;" | rman target /
