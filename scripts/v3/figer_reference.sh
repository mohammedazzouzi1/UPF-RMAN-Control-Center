# Photographie complete AVANT la panne, gardee hors de la base. Une seule par session.
source /labo/scripts/v3/commun.sh
S=$(session_v3) || exit 1
[ "$(lirep "select count(*) from boutique.imports;" | tr -d '[:space:]')" = 3 ] || arret 'les trois lots A, B et C doivent etre charges'
[ ! -e "$R/session_$S/avant/empreintes.json" ] || arret "la reference de la session $S existe deja : elle n'est jamais remplacee"
bash /labo/scripts/v3/exporter.sh avant && echo "Reference de la session $S figee."
