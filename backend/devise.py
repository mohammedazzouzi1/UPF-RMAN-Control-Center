"""Affichage en dirhams. Oracle garde les montants d'origine en GBP ; la conversion se fait une seule fois, sur la valeur exacte.

Le taux est fixe et documente (donnees/taux_mad.json) : memes resultats hors ligne et a chaque demonstration.
"""
import json
from decimal import ROUND_HALF_UP, Decimal
import labo

TAUX = json.loads((labo.WEB / 'donnees' / 'taux_mad.json').read_text(encoding='utf-8'))
VALEUR = Decimal(TAUX['taux'])


def convertir(gbp):
    """Montant GBP exact (texte ou Decimal) -> MAD arrondi au centime, une seule fois."""
    return (Decimal(str(gbp)) * VALEUR).quantize(Decimal('0.01'), ROUND_HALF_UP)


def mad(gbp):
    """1250000 -> « 1 250 000,00 MAD »."""
    return '{:,.2f}'.format(convertir(gbp)).replace(',', ' ').replace('.', ',') + ' MAD'
