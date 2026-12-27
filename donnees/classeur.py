"""Lecteur minimal du classeur officiel « Online Retail.xlsx » : bibliotheque standard seulement, aucune ligne ignoree."""
import datetime as dt
import io
import re
import zipfile
from decimal import Decimal
from xml.etree.ElementTree import iterparse

NS = '{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'
ENTETE = ['InvoiceNo', 'StockCode', 'Description', 'Quantity', 'InvoiceDate', 'UnitPrice', 'CustomerID', 'Country']
ORIGINE = dt.datetime(1899, 12, 30)


def _textes(z):
    t = []
    with z.open('xl/sharedStrings.xml') as f:
        for _, e in iterparse(f):
            if e.tag == NS + 'si':
                t.append(''.join(x.text or '' for x in e.iter(NS + 't')))
                e.clear()
    return t


def nombre(v):
    """Valeur decimale affichee par Excel : 2.5499999999999998 est le nombre binaire de 2.55."""
    return Decimal(repr(float(v)))


def lignes(zip_officiel):
    """Rend (numero de ligne du classeur, 8 valeurs). Cellule vide = None. Les textes ne sont jamais corriges."""
    with zipfile.ZipFile(zip_officiel) as exterieur:
        nom = next(n for n in exterieur.namelist() if n.lower().endswith('.xlsx'))
        z = zipfile.ZipFile(io.BytesIO(exterieur.read(nom)))
    textes = _textes(z)
    with z.open('xl/worksheets/sheet1.xml') as f:
        for _, e in iterparse(f):
            if e.tag != NS + 'row':
                continue
            v = [None] * 8
            for c in e:
                col = ord(re.match(r'[A-Z]+', c.get('r'))[0]) - 65
                x = c.find(NS + 'v')
                genre = c.get('t')
                if x is None or x.text is None:
                    if genre == 'inlineStr':
                        v[col] = ''.join(t.text or '' for t in c.iter(NS + 't'))
                    continue
                v[col] = textes[int(x.text)] if genre == 's' else x.text if genre in ('str', 'e', 'b') else nombre(x.text)
            n = int(e.get('r'))
            e.clear()
            if n == 1:
                if v != ENTETE:
                    raise ValueError('Entete inattendue : %s' % v)
                continue
            yield n, v


def horodatage(v):
    """Numero de serie Excel -> date, arrondie a la seconde (la source est a la minute)."""
    return ORIGINE + dt.timedelta(seconds=round(float(v) * 86400))
