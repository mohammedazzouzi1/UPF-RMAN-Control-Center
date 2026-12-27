"""Tests isoles de l'affichage en dirhams, sans Oracle.  python tests/test_devise.py"""
import json, re, sys
from decimal import Decimal as D
from pathlib import Path
WEB = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(WEB / 'backend')); sys.path.insert(0, str(WEB / 'donnees'))
import devise
r = []
def noter(nom, ok, detail=''): r.append(bool(ok)); print(('OK    ' if ok else 'ECHEC ') + nom + ('' if ok else ' | ' + str(detail)[:300]))
t = devise.TAUX
noter('taux fixe documente : valeur, source officielle, adresse, date du cours, date de consultation', t['taux'] == '13.16' and 'Bank Al-Maghrib' in t['source'] and t['adresse'].startswith('https://www.bkam.ma/') and t['date_cours'] == '2026-12-24' and t['consulte_le'] == '2026-12-27')
noter('format demande', devise.mad(D(1250000) / D('13.16')) == '1 250 000,00 MAD', devise.mad(D(1250000) / D('13.16')))
noter('montant net : 128 280 362,81 MAD', devise.mad('9747747.934') == '128 280 362,81 MAD', devise.mad('9747747.934'))
noter('facture temoin : 3 282,76 MAD', devise.mad('249.45') == '3 282,76 MAD', devise.mad('249.45'))
noter('montant negatif', devise.mad('-918936.610') == '-12 093 205,79 MAD', devise.mad('-918936.610'))
noter('chiffre d affaires + retours = net, au centime', devise.convertir('10666684.544') + devise.convertir('-918936.610') == devise.convertir('9747747.934'))
noter('un seul arrondi : partir du montant deja arrondi donnerait un autre total', devise.convertir('9747747.93') != devise.convertir('9747747.934'))
noter('arrondi au centime superieur a partir de la moitie', devise.convertir(D('0.005') / D('13.16') + D('0.0000000001')) == D('0.01') and devise.convertir('0') == 0)
scripts = (WEB / 'scripts/v3/facture_temoin.sql').read_text(encoding='utf-8') + (WEB / 'scripts/v3/en_ligne.sql').read_text(encoding='utf-8')
noter('terminal : meme taux que l application', re.findall(r'(?:taux = |\* )(\d+\.\d+)', scripts) == [t['taux']] * 2, re.findall(r'(?:taux = |\* )(\d+\.\d+)', scripts))
src = ''.join(f.read_text(encoding='utf-8') for f in (WEB / 'frontend/src').rglob('*.ts*'))
noter('interface : aucun taux ecrit en dur, aucun symbole de livre', t['taux'] not in src and '£' not in src)
noter('donnees preparees toujours en GBP', json.loads((WEB / 'donnees/lots/manifeste.json').read_text(encoding='utf-8'))['total']['net'] == '9747747.934' if (WEB / 'donnees/lots/manifeste.json').exists() else True)
print('%d / %d' % (sum(r), len(r))); sys.exit(0 if all(r) else 1)
