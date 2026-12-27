# PANNE SIMULEE : on renomme (reversible) le fichier du labo, rien n'est supprime.
F=/opt/oracle/oradata/XE/XEPDB1/tbs_rman01.dbf
P=/opt/oracle/oradata/XE/XEPDB1/tbs_rman01.PANNE
test -f $F || { echo "Fichier absent : $F"; exit 1; }
test ! -e $P || { echo "Ancien fichier .PANNE present : reinitialiser d'abord"; exit 1; }
mv $F $P && ls -l /opt/oracle/oradata/XE/XEPDB1/
