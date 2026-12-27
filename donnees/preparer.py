"""Prepare les trois lots chronologiques a partir du classeur officiel UCI. Relancable : memes fichiers, memes empreintes.

    python donnees/preparer.py              utilise donnees/source/online_retail.zip, sinon le telecharge une fois
    python donnees/preparer.py chemin.zip   utilise un fichier local fourni par l'utilisateur, apres controle

Source : D. Chen (2015), Online Retail, UCI Machine Learning Repository, DOI 10.24432/C5BW33, licence CC BY 4.0.
"""
import collections
import datetime as dt
import hashlib
import json
import re
import shutil
import sys
import urllib.request
from decimal import Decimal
from pathlib import Path

ICI = Path(__file__).resolve().parent
sys.path.insert(0, str(ICI))
import classeur

SOURCE = ICI / 'source' / 'online_retail.zip'
ADRESSE = 'https://archive.ics.uci.edu/static/public/352/online+retail.zip'
SHA_CLASSEUR = '43465a06f2ccf7c8b5bd2892bc7defb52f97487934fe93b16ae4c3936424676d'      # « Online Retail.xlsx » telecharge le 27/12/2026
ATTENDU = 541909
LIMITES = (('A', dt.datetime(2011, 11, 1)), ('B', dt.datetime(2011, 12, 1)), ('C', dt.datetime.max))
TABLES = ('clients', 'produits', 'factures', 'lignes')
SEP = '|'


def empreinte_classeur(zip_):
    import zipfile
    with zipfile.ZipFile(zip_) as z:
        nom = next((n for n in z.namelist() if n.lower().endswith('.xlsx')), None)
        return hashlib.sha256(z.read(nom)).hexdigest() if nom else None


def source(fourni=None):
    """Fichier verifie : celui fourni, sinon la copie locale, sinon un seul telechargement."""
    if fourni:
        if empreinte_classeur(fourni) != SHA_CLASSEUR:
            raise SystemExit('Ce fichier n\'est pas le classeur officiel attendu : rien n\'est prepare.')
        SOURCE.parent.mkdir(parents=True, exist_ok=True)
        if Path(fourni).resolve() != SOURCE:
            shutil.copyfile(fourni, SOURCE)
    if not SOURCE.exists():
        print('Telechargement unique de la source officielle (24 Mo)...')
        partiel = SOURCE.with_suffix('.partiel')
        SOURCE.parent.mkdir(parents=True, exist_ok=True)
        with urllib.request.urlopen(ADRESSE, timeout=60) as r, partiel.open('wb') as f:
            shutil.copyfileobj(r, f)
        partiel.replace(SOURCE)
    if empreinte_classeur(SOURCE) != SHA_CLASSEUR:
        raise SystemExit('La copie locale de la source est abimee ou differente. Fournissez un fichier verifie.')
    return SOURCE


def texte(v):
    """Code ou numero : 536365.0 lu par Excel redevient 536365. Un vrai texte reste tel quel (casse, espaces)."""
    return None if v is None else v if isinstance(v, str) else format(v.quantize(Decimal(1)) if v == v.to_integral() else v, 'f')


def decimal(v):
    t = format(v.normalize(), 'f')
    return '0' if t in ('-0', '') else t


def genre(numero):
    return {'C': 'ANNULATION', 'A': 'AJUSTEMENT'}.get(numero[0], 'VENTE')


def lire(zip_):
    """Lignes normalisees : (id source, facture, code, description, quantite, date, prix, client, pays)."""
    for n, (fac, code, des, qte, date, prix, cli, pays) in classeur.lignes(zip_):
        yield n, texte(fac), texte(code), texte(des), int(qte), classeur.horodatage(date), prix, texte(cli), pays


def repartir(lignes):
    """Regroupe par lot SANS couper de facture : le lot est celui de la premiere date de la facture."""
    lignes = list(lignes)
    debut, entete = {}, {}
    for l in lignes:
        debut[l[1]] = min(l[5], debut.get(l[1], l[5]))
        if entete.setdefault(l[1], (l[7], l[8])) != (l[7], l[8]):
            raise ValueError('Facture %s avec plusieurs clients ou pays' % l[1])
    lot = {f: next(nom for nom, fin in LIMITES if d < fin) for f, d in debut.items()}
    vus_c, vus_p, lots = set(), set(), {}
    for nom, _ in LIMITES:
        du_lot = [l for l in lignes if lot[l[1]] == nom]
        clients, descriptions = {}, collections.OrderedDict()
        for l in du_lot:
            if l[7] and l[7] not in vus_c:
                clients.setdefault(l[7], l[8])                             # pays de la premiere facture
            if l[2] not in vus_p:
                descriptions.setdefault(l[2], collections.Counter())
                if l[3] is not None and l[3].strip():
                    descriptions[l[2]][l[3]] += 1
        vus_c |= set(clients); vus_p |= set(descriptions)
        lots[nom] = dict(
            clients=sorted(((int(c), p) for c, p in clients.items())),
            produits=sorted((c, min(d, key=lambda x: (-d[x], x)) if d else None) for c, d in descriptions.items()),
            factures=sorted((f, debut[f].strftime('%Y-%m-%d %H:%M:%S'), entete[f][0], entete[f][1], genre(f), nom) for f in {l[1] for l in du_lot}),
            lignes=[(l[0], l[1], l[2], l[3], l[4], l[5].strftime('%Y-%m-%d %H:%M:%S'), decimal(l[6])) for l in du_lot])
    return lots


def bilan(lignes):
    """Compteurs du lot. Montants exacts, en GBP. Lignes, factures, clients et produits sont comptes a part."""
    m = [l[4] * l[6] for l in lignes]
    return dict(lignes=len(lignes), factures=len({l[1] for l in lignes}), clients=len({l[7] for l in lignes if l[7]}), produits=len({l[2] for l in lignes}),
                ventes=decimal(sum((x for x in m if x > 0), Decimal(0))), retours=decimal(sum((x for x in m if x < 0), Decimal(0))), net=decimal(sum(m, Decimal(0))))


def anomalies(lignes):
    prix0 = sum(l[6] == 0 for l in lignes)
    dates = collections.defaultdict(set)
    for l in lignes:
        dates[l[1]].add(l[5])
    return {'lignes sans client': sum(l[7] is None for l in lignes), 'lignes sans description': sum(l[3] is None for l in lignes),
            'lignes a quantite negative': sum(l[4] < 0 for l in lignes), 'factures d annulation (C)': len({l[1] for l in lignes if l[1][0] == 'C'}),
            'factures d ajustement (A)': len({l[1] for l in lignes if l[1][0] == 'A'}), 'lignes a prix nul': prix0, 'lignes a prix negatif': sum(l[6] < 0 for l in lignes),
            'repetitions exactes conservees': len(lignes) - len({l[1:] for l in lignes}), 'factures a plusieurs horaires': sum(len(d) > 1 for d in dates.values()),
            'codes differant seulement par la casse': len({l[2] for l in lignes}) - len({l[2].upper() for l in lignes}), 'lignes rejetees': 0}


def temoin(lignes):
    """Facture temoin : la derniere vente de la source avec un client connu et des montants tous positifs."""
    dernieres = collections.OrderedDict()
    for l in lignes:
        dernieres.setdefault(l[1], []).append(l)
    ok = [(max(x[5] for x in v), f) for f, v in dernieres.items() if genre(f) == 'VENTE' and v[0][7] and all(x[4] * x[6] > 0 for x in v) and len(v) >= 5]
    f = max(ok)[1]
    return dict(numero=f, client=dernieres[f][0][7], pays=dernieres[f][0][8], date=dernieres[f][0][5].strftime('%Y-%m-%d %H:%M:%S'), lignes=len(dernieres[f]),
                montant=decimal(sum((x[4] * x[6] for x in dernieres[f]), Decimal(0))))


def ecrire(dossier, lots):
    empreintes = {}
    for nom, tables in lots.items():
        for t in TABLES:
            corps = ''.join(SEP.join('' if v is None else str(v) for v in r) + '\n' for r in tables[t]).encode('utf-8')
            f = dossier / ('%s_%s.csv' % (nom, t))
            f.write_bytes(corps)
            empreintes[f.name] = dict(lignes=len(tables[t]), sha256=hashlib.sha256(corps).hexdigest())
    return empreintes


def preparer(fourni=None, dossier=None):
    dossier = Path(dossier or ICI / 'lots')
    zip_ = source(fourni)
    lignes = list(lire(zip_))
    if len(lignes) != ATTENDU:
        raise SystemExit('%d lignes lues au lieu de %d : arret.' % (len(lignes), ATTENDU))
    mauvais = [l[0] for l in lignes for v in l[1:] if isinstance(v, str) and re.search(r'[\x00-\x1f|]', v)]
    if mauvais:
        raise SystemExit('Caractere interdit aux lignes %s' % mauvais[:5])
    lots = repartir(lignes)
    dossier.mkdir(parents=True, exist_ok=True)
    empreintes = ecrire(dossier, lots)
    du_lot = {n: {f[0] for f in t['factures']} for n, t in lots.items()}
    m = dict(source=dict(titre='Online Retail', auteur='D. Chen (2015)', doi='10.24432/C5BW33', licence='CC BY 4.0', adresse='https://archive.ics.uci.edu/dataset/352/online+retail', sha256_classeur=SHA_CLASSEUR),
             total=bilan(lignes), lots={n: bilan([l for l in lignes if l[1] in du_lot[n]]) for n in lots}, anomalies=anomalies(lignes), temoin=temoin(lignes), fichiers=empreintes)
    (dossier / 'manifeste.json').write_text(json.dumps(m, ensure_ascii=False, indent=1), encoding='utf-8')
    return m


if __name__ == '__main__':
    m = preparer(*sys.argv[1:2])
    print('%(lignes)d lignes, %(factures)d factures, %(clients)d clients, %(produits)d produits, net %(net)s GBP' % m['total'])
    for n, b in m['lots'].items():
        print('  lot %s : %6d lignes, %5d factures, net %s GBP' % (n, b['lignes'], b['factures'], b['net']))
    print('  facture temoin : %(numero)s, %(lignes)d lignes, %(montant)s GBP, client %(client)s, %(pays)s' % m['temoin'])
