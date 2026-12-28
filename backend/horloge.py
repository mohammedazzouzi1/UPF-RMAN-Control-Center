"""Heure affichee = heure legale du PC.

L'image Oracle date de 2021 : pour elle, Casablanca est encore a GMT+1. Le Maroc est revenu a GMT le 20 septembre 2026
(decret 2.26.530). Oracle garde donc une heure de plus que Windows. L'horloge d'Oracle, les donnees et les fichiers de preuve ne sont
JAMAIS modifies : seul l'affichage est converti, avec l'ecart mesure en direct.
"""
import datetime as dt

DECALAGE = 0                                    # minutes : heure d'Oracle moins heure du PC
FORMAT = '%Y-%m-%d %H:%M:%S'


def mesurer(heure_oracle, maintenant=None):
    """Ecart arrondi au quart d'heure : une petite difference de secondes entre les deux horloges ne compte pas."""
    global DECALAGE
    ecart = dt.datetime.fromisoformat(heure_oracle) - (maintenant or dt.datetime.now())
    DECALAGE = round(ecart.total_seconds() / 900) * 15
    return DECALAGE


def afficher(h):
    """'2026-12-28 19:04:55' (Oracle) -> '2026-12-28 18:04:55' (PC). Vide reste vide."""
    return (dt.datetime.fromisoformat(h) - dt.timedelta(minutes=DECALAGE)).strftime(FORMAT) if h else h
