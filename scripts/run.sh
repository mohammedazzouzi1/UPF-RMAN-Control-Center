#!/bin/bash
# Execute un ou plusieurs scripts DANS le conteneur, garde un log, s'arrete a la premiere erreur.
#   bash /labo/scripts/run.sh preparation | demo | reinitialiser | repetition | <fichier>
{   # lu en entier avant de demarrer : le modifier pendant une execution ne la casse pas
set -o pipefail
S=/labo/scripts; J=/labo/journaux
export NLS_LANG=AMERICAN_AMERICA.AL32UTF8

un() {
  local f=$1 log t0 code
  local p; p=$(ls "$S/$f" "$S/sql/$f" "$S/rman/$f" "$S/bash/$f" 2>/dev/null | head -1)
  [[ $f == v3_* ]] && p=$(ls "$S/v3/${f#v3_}" 2>/dev/null)                 # scenario Entreprise : prefixe obligatoire
  [ -n "$p" ] || { echo "Script introuvable : $f"; exit 1; }
  log=$J/$(date +%Y%m%d_%H%M%S)_${f%.*}.log
  t0=$(date +%s%3N)
  echo; echo "=================== $f ==================="
  { echo "----- COMMANDES -----"; cat "$p"; echo "----- SORTIE REELLE -----"; } > "$log"
  case $f in
    *.sql)  printf 'connect / as sysdba\nset sqlprompt "SQL> " echo on linesize 120 pagesize 100 tab off trimspool on\n@%s\nexit\n' "$p" \
              | sqlplus -L /nolog 2>&1 | tee -a "$log" ;;
    *.rman) rman target / cmdfile="$p" 2>&1 | tee -a "$log" ;;
    *.sh)   bash -v "$p" 2>&1 | tee -a "$log" ;;
  esac
  code=$?
  local sortie; sortie=$(sed -n '/^----- SORTIE REELLE -----$/,$p' "$log")
  if [[ $f == *erreur_attendue* ]]; then
    grep -q 'ORA-01157' <<<"$sortie" || { echo "ECHEC : l'erreur ORA-01157 attendue n'apparait pas"; exit 1; }
    echo ">>> ERREUR ATTENDUE obtenue : la panne est bien simulee."
  elif [ $code -ne 0 ] || grep -Eq '^(ORA-[0-9]{5}|SP2-[0-9]{4})|RMAN-00569' <<<"$sortie"; then
    echo "ECHEC dans $f (code $code). Log : $log"; exit 1
  fi
  echo "$(date '+%F %T');$f;$(( $(date +%s%3N) - t0 ))" >> "$J/chronometre_ms.csv"
}

PREPARATION="00_verifier.sql 01_fra.sql 02_config.rman 03_sauvegarde_avant.rman 04_archivelog.sql 05_sauvegarde_apres.rman"
DEMO="10a_tablespace.sql 10b_utilisateur.sql 10c_table_clients.sql 10d_clients_1_2.sql 11_niveau0.rman 12_clients_3_4.sql 13_niveau1.rman 14_clients_5_6.sql 15_valider.rman 15b_valider_jeux.sh
      20_hors_ligne.sql 21_panne.sh 22_erreur_attendue.sql 30a_restore.rman 30b_recover.rman 31_en_ligne.sql 32_comparer.sh"
RAZ="90_reinitialiser.sql 91_nettoyer.sh"

case $1 in
  preparation)   liste=$PREPARATION ;;
  demo)          liste=$DEMO ;;
  reinitialiser) liste=$RAZ ;;
  repetition)    liste="$RAZ $DEMO" ;;
  *)             liste="$*" ;;
esac
debut=$(date +%s)
for f in $liste; do un "$f"; done
echo; echo "TERMINE ($1) en $(( $(date +%s) - debut )) secondes"
exit 0
}
