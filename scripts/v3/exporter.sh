# exporter.sh avant|apres : ecrit TOUTES les lignes de toutes les tables, triees par cle, hors du fichier de donnees.
source /labo/scripts/v3/commun.sh
Q=$1; [[ $Q == avant || $Q == apres ]] || arret 'usage : exporter.sh avant|apres'
S=$(session_v3) || exit 1; D=$R/session_$S/$Q; T=/tmp/v3_$Q; rm -rf "$T"; mkdir -p "$T" "$D"
sortir() { printf "alter session set container=XEPDB1;\nalter session set nls_sort=BINARY;\nset heading off feedback off pagesize 0 linesize 500 trimspool on tab off termout off arraysize 5000 verify off define off\nspool $T/$1.csv\n$2\nspool off\n" | sqlplus -S / as sysdba >/dev/null; grep -m1 -E '^(ORA|SP2)-' "$T/$1.csv" && arret "lecture de $1 impossible"; return 0; }
sortir clients  "select client_id||'|'||pays||'|'||lot from boutique.clients order by client_id;" || exit 1
sortir produits "select code||'|'||description||'|'||lot from boutique.produits order by code;" || exit 1
sortir factures "select numero||'|'||to_char(date_facture,'YYYY-MM-DD HH24:MI:SS')||'|'||client_id||'|'||pays||'|'||genre||'|'||lot from boutique.factures order by numero;" || exit 1
sortir lignes   "select ligne_id||'|'||numero||'|'||code||'|'||description||'|'||quantite||'|'||to_char(date_ligne,'YYYY-MM-DD HH24:MI:SS')||'|'||rtrim(to_char(prix,'FM9999990.999'),'.') from boutique.lignes order by ligne_id;" || exit 1
sortir imports  "select lot||'|'||session_id||'|'||to_char(heure,'YYYY-MM-DD HH24:MI:SS')||'|'||scn||'|'||scn_fin||'|'||clients||'|'||produits||'|'||factures||'|'||lignes from boutique.imports order by lot;" || exit 1
TOT=$(lirep "select json_object('lignes' value count(*), 'factures' value count(distinct numero), 'ventes' value to_char(sum(case when montant>0 then montant else 0 end),'FM999999999990.000'), 'retours' value to_char(sum(case when montant<0 then montant else 0 end),'FM999999999990.000'), 'net' value to_char(sum(montant),'FM999999999990.000')) from boutique.lignes;")
TEM=$(lirep "select json_object('numero' value '581587', 'lignes' value count(*), 'montant' value to_char(nvl(sum(montant),0),'FM99990.00')) from boutique.lignes where numero='581587';")
{ printf '{"session":%s,"quand":"%s","heure":"%s","scn":%s,"tables":{' "$S" "$Q" "$(date '+%F %T')" "$(lire 'select current_scn from v$database;' | tr -d '[:space:]')"
  v=''; for t in clients produits factures lignes imports; do printf '%s"%s":{"lignes":%s,"sha256":"%s"}' "$v" $t "$(wc -l < $T/$t.csv)" "$(sha256sum $T/$t.csv | cut -d' ' -f1)"; v=,; done
  printf '},"totaux":%s,"temoin":%s}\n' "$TOT" "$TEM"; } > "$T/empreintes.json"
gzip -1 -f "$T"/*.csv && cp "$T"/*.csv.gz "$D/" && cp "$T/empreintes.json" "$D/empreintes.json.partiel" && mv -f "$D/empreintes.json.partiel" "$D/empreintes.json"
# resume lisible ; le detail complet est dans empreintes.json
sed 's/},"/\n/g' "$D/empreintes.json" | sed -nE 's/.*"?(clients|produits|factures|lignes|imports)":\{"lignes":([0-9]+),"sha256":"([0-9a-f]+)".*/\1 \2 \3/p' | while read -r t n h; do printf '%-9s %7d lignes  SHA-256 %s\n' "$t" "$n" "$h"; done
