cd /labo/resultats
echo "AVANT la panne :"; grep '|' avant.txt
echo "APRES la recuperation :"; grep '|' apres.txt
test "$(grep -c '|' avant.txt)" = 6 || { echo "Il n'y a pas 6 lignes avant la panne"; exit 1; }
diff avant.txt apres.txt || { echo "DONNEES DIFFERENTES"; exit 1; }
sha256sum avant.txt apres.txt
echo "DONNEES IDENTIQUES : les 6 clients sont recuperes."
