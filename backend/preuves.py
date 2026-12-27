"""Regles de validation du scenario. Fonctions pures, testees sans Oracle (tests/test_preuves.py).

Principe : une etape n'est validee que sur une preuve de la demonstration en cours. Sans preuve : « a confirmer ».
"""
import re

SIX = {1, 2, 3, 4, 5, 6}


def chaine(jeux):
    """Dernier niveau 0 du fichier actuel et les niveaux 1 faits ensuite : ce que RESTORE puis RECOVER peuvent utiliser."""
    zeros = [j['cle'] for j in jeux or [] if j['niveau'] == 0]
    if not zeros:
        return []
    base = max(zeros)
    return sorted((j for j in jeux if j['cle'] == base or (j['niveau'] == 1 and j['cle'] > base)), key=lambda j: j['cle'])


def tentative_en_ligne(alerte, num, depuis, tablespace='TBS_RMAN'):
    """Cherche dans le journal d'alerte un ALTER TABLESPACE ... ONLINE refuse avec ORA-01157, depuis l'instant donne."""
    heure, trouve, codes = None, None, []
    for l in (alerte or '').splitlines():
        t = re.match(r'(\d{4}-\d\d-\d\d)T(\d\d:\d\d:\d\d)', l)
        if t:
            heure = t[1] + ' ' + t[2]
        elif heure and heure >= depuis:
            if re.search(r'ORA-0*1157 signalled during:\s*ALTER\s+TABLESPACE\s+"?%s"?\s+ONLINE' % tablespace, l, re.I):
                trouve = heure
            m = re.search(r'(ORA-01157|ORA-01110):.*data file %d\b.*' % num, l)
            if m and m[0] not in codes:
                codes.append(m[0])
    return dict(heure=trouve, lignes=sorted(codes, reverse=True)) if trouve and any(c.startswith('ORA-01157') for c in codes) else None


def scenario(p):
    """La panne en cours ou terminee ; None si le tablespace a seulement ete mis hors ligne puis remis en ligne sans perte."""
    return p if p and (p.get('fichier_perdu') or not p.get('retour')) else None


def controle(e, m):
    """Etape 10 : pour chaque jeu utile, l'heure de sa relecture ou None."""
    p, lus = scenario(m.get('panne')), m.get('lectures') or {}
    jeux = p['jeux'] if p and p.get('jeux') else chaine(e.get('jeux'))
    return [dict(j, relu=lus.get(str(j['cle']))) for j in jeux]


def recover_valable(p):
    """RECOVER ne compte que s'il suit le dernier RESTORE."""
    return bool(p.get('recover')) and (not p.get('restore') or p['recover'] >= p['restore'])


def manques(e, p):
    """Conditions du scenario guide qui ne sont pas remplies. Liste vide = recuperation RMAN prouvee."""
    ref, m = p.get('reference') or [], []
    if not SIX <= {c['id'] for c in ref}:
        m.append('la référence d’avant panne n’a pas les six clients prévus')
    if not p.get('fichier_perdu'):
        m.append('aucune perte du fichier constatée')
    if not p.get('restore'):
        m.append('RESTORE pas constaté')
    if not recover_valable(p) or not p.get('restore'):
        m.append('RECOVER après RESTORE pas constaté')
    if (e.get('tablespace') or {}).get('statut') != 'ONLINE':
        m.append('tablespace pas en ligne')
    if e.get('a_recuperer') != 0:
        m.append('un fichier demande encore une récupération')
    if e.get('clients') is None or e['clients'] != ref:
        m.append('lignes différentes de la référence')
    return m


def comparaison(e, p, verifie):
    """Comparaison ACTUELLE des lignes avec la reference, recalculee a chaque lecture, separee de la reussite du scenario."""
    if not p or not p.get('reference') or e.get('clients') is None or e.get('phase') != 'normal':
        return None
    avant, apres = ({c['id']: c for c in l} for l in (p['reference'], e['clients']))
    identiques = sum(apres.get(i) == c for i, c in avant.items())
    return dict(avant=len(avant), apres=len(apres), identiques=identiques,
                differences=len(avant) - identiques + len(set(apres) - set(avant)),
                modifie=bool(verifie) and e['clients'] != verifie['apres'])


def etapes(e, m):
    """Statut des 16 etapes : validee, a_confirmer (avec la raison) ou attente."""
    p = scenario(m.get('panne')) or {}
    actif = bool(p)
    perdu = bool(p.get('fichier_perdu'))
    lignes = (p.get('reference') if perdu else e.get('clients')) or p.get('reference') or m.get('dernier_bon') or []
    ids = {c['id'] for c in lignes}
    niveaux = set(e.get('niveaux') or [])
    jeux = controle(e, m)
    relus = [j for j in jeux if j['relu']]
    deux = {j['niveau'] for j in jeux} == {0, 1}
    err = p.get('erreurs') or {}
    b = e.get('base') or {}

    faits = [b.get('log_mode') == 'ARCHIVELOG' and b.get('open_mode') == 'READ WRITE', bool(e.get('tablespace')), bool(e.get('utilisateur_demo')),
             bool(e.get('table_clients')), {1, 2} <= ids, 0 in niveaux, {3, 4} <= ids, 1 in niveaux, {5, 6} <= ids,
             deux and len(relus) == len(jeux), actif, perdu and bool(p.get('renomme')), bool(err.get('en_ligne')),
             perdu and bool(p.get('restore')), perdu and bool(p.get('restore')) and recover_valable(p), bool(m.get('verifie')) and e['phase'] == 'normal']
    raisons = {}
    if not faits[9]:
        if relus:
            raisons[10] = 'relu : %s ; pas relu : %s' % (
                ', '.join('niveau %d (n° %s)' % (j['niveau'], j['cle']) for j in relus),
                ', '.join('niveau %d (n° %s)' % (j['niveau'], j['cle']) for j in jeux if j not in relus) or 'niveau 1 absent')
        elif actif:
            raisons[10] = 'aucune relecture de ces sauvegardes constatée avant la panne'
    if not faits[11] and perdu:
        raisons[12] = ('un fichier .PANNE existe, mais rien ne prouve que c’est l’ancien tbs_rman01.dbf' if p.get('panne_vue')
                       else 'le fichier est introuvable, mais aucune copie tbs_rman01.PANNE n’a été constatée')
    if not faits[12] and perdu:
        raisons[13] = ('lecture refusée par Oracle, mais aucune remise en ligne refusée (ORA-01157) constatée' if err.get('lecture')
                       else 'le fichier est introuvable, mais aucune erreur Oracle n’a encore été lue')
    return [dict(numero=n, statut='validee' if ok else 'a_confirmer' if n in raisons else 'attente', raison=None if ok else raisons.get(n))
            for n, ok in enumerate(faits, 1)]


def prochaine(liste):
    """Premiere etape a faire. Une etape « a confirmer » deja depassee ne bloque pas la suite. None = termine.

    L'etape 12 « a confirmer » veut dire que le fichier est deja perdu : on passe a la suite.
    """
    derniere = max((x['numero'] for x in liste if x['statut'] == 'validee'), default=0)
    return next((x['numero'] for x in liste if x['statut'] != 'validee' and not (x['statut'] == 'a_confirmer' and (x['numero'] < derniere or x['numero'] == 12))), None)
