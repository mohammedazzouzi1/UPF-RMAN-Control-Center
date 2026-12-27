# Relit toute la base et compare chaque ligne avec la reference figee avant la panne. Aucun fichier CSV source n'est utilise.
source /labo/scripts/v3/commun.sh
S=$(session_v3) || exit 1; D=$R/session_$S; [ -f "$D/avant/empreintes.json" ] || arret "aucune reference pour la session $S"
rm -f "$D/comparaison.json"
bash /labo/scripts/v3/exporter.sh apres >/dev/null || arret 'lecture des tables impossible'
PIRE=0; v=''; J=''
for t in clients produits factures lignes imports; do
  # cle = premier champ ; compte les lignes identiques, modifiees, manquantes, ajoutees et montre les premieres differences
  C=$(awk -F'|' -v av="gzip -dc $D/avant/$t.csv.gz" -v ap="gzip -dc $D/apres/$t.csv.gz" -v t=$t 'BEGIN{while((av|getline l)>0){split(l,x,"|");a[x[1]]=l;n++}
    while((ap|getline l)>0){split(l,x,"|");k=x[1];if(!(k in a)){aj++;if(d<5){d++;print "  + " t " " l > "/dev/stderr"}}else if(a[k]==l){id++;delete a[k]}else{mo++;if(d<5){d++;print "  ~ " t " avant " a[k] "\n    " t " apres " l > "/dev/stderr"};delete a[k]}}
    for(k in a){ma++;if(d<5){d++;print "  - " t " " a[k] > "/dev/stderr"}} printf "%d %d %d %d %d",n,id,mo,ma,aj}')
  read -r n id mo ma aj <<<"$C"; printf '%-9s reference %7d | identiques %7d | modifiees %d | manquantes %d | ajoutees %d\n' $t $n $id $mo $ma $aj
  PIRE=$((PIRE + mo + ma + aj)); J="$J$v\"$t\":{\"reference\":$n,\"identiques\":$id,\"modifiees\":$mo,\"manquantes\":$ma,\"ajoutees\":$aj}"; v=,
done
printf '{"session":%s,"heure":"%s","differences":%s,"tables":{%s}}\n' "$S" "$(date '+%F %T')" $PIRE "$J" > "$D/comparaison.partiel" && mv -f "$D/comparaison.partiel" "$D/comparaison.json"
[ $PIRE = 0 ] && echo 'DONNEES IDENTIQUES : toutes les lignes, toutes les cles, tous les champs et tous les montants.' || { echo "DIFFERENCES : $PIRE"; exit 1; }
