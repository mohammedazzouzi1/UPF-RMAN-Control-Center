"""Tape les commandes du mode Entreprise dans les fenetres ouvertes par OUVRIR_SQLPLUS.bat et OUVRIR_RMAN.bat (vrai pseudo-terminal Windows).

L'application doit suivre toute seule. A lancer sur une session neuve (RESET_LAB.ps1)."""
import http.cookiejar, json, os, sys, time, urllib.request
from pathlib import Path
R = Path(__file__).resolve().parents[1]; os.chdir(R)
esp = {'__file__': str(R / 'tests' / 'test_terminaux.py')}
exec((R / 'tests' / 'test_terminaux.py').read_text(encoding='utf-8').split('journal = []')[0], esp); Terminal, labo = esp['Terminal'], esp['labo']
web = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar())); U = 'http://127.0.0.1:' + labo.reglage('APP_PORT', '8323')
def api(u, d=None): return json.load(web.open(urllib.request.Request(U + u, data=json.dumps(d).encode() if d else None, headers={'X-RMAN': '1', 'Content-Type': 'application/json'})))
api('/api/connexion', {'mot_de_passe': (R / 'data' / 'MOT_DE_PASSE_ADMIN.txt').read_text().strip()})
def suivi(voulu, nom):
    fin = time.time() + 30
    while time.time() < fin:
        s = ''.join({'validee': 'V', 'a_confirmer': '?', 'attente': '.'}[x['statut']] for x in api('/api/etat')['etat'].get('etapes') or [])
        if s.startswith(voulu): print('OK  ' + nom + ' : ' + s, flush=True); return
        time.sleep(0.5)
    sys.exit('ECHEC ' + nom + ' : ' + s)
suivi('V.............', 'session neuve')
q = Terminal(f'cmd /c ""{R / "OUVRIR_SQLPLUS.bat"}""'); q.attendre('SQL>'); m = Terminal(f'cmd /c ""{R / "OUVRIR_RMAN.bat"}""'); m.attendre('RMAN>')
m.taper("BACKUP INCREMENTAL LEVEL 0 TABLESPACE XEPDB1:TBS_VENTES TAG 'V3_N0';", 'Finished Control File'); suivi('VV', 'niveau 0 tape dans RMAN')
q.taper('@/labo/scripts/v3/lot_B.sql', '84711 lignes'); suivi('VVV', 'lot B tape dans SQL*Plus')
q.taper('@/labo/scripts/v3/lot_B.sql', 'ORA-20010'); print('OK  lot B retape : refuse, la fenetre reste ouverte')
m.taper("BACKUP INCREMENTAL LEVEL 1 TABLESPACE XEPDB1:TBS_VENTES TAG 'V3_N1';", 'Finished Control File'); suivi('VVVV', 'niveau 1 tape dans RMAN')
q.taper('@/labo/scripts/v3/lot_C.sql', '25525 lignes'); q.taper('@/labo/scripts/v3/facture_temoin.sql', '3282.76'); q.taper('ALTER SYSTEM ARCHIVE LOG CURRENT;', 'System altered'); suivi('VVVVV', 'lot C, facture temoin et archivage tapes dans SQL*Plus')
q.taper('EXIT', 'Disconnected'); q.envoyer('\r'); m.taper('EXIT', 'Recovery Manager complete'); m.envoyer('\r'); print('OK  fenetres fermees normalement')
