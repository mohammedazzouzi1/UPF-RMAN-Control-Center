"""Regles du mode Entreprise. Fonctions pures, testees sans Oracle (tests/test_preuves_v3.py).

r = faits lus maintenant dans Oracle et dans les fichiers de resultats ; m = memoire de la demonstration en cours.
Une etape n'est validee que sur une preuve de la session en cours. Sans preuve : « a confirmer ».
"""
import datetime as dt

TITRES = ['Contrôler le laboratoire et le lot A', 'Sauvegarde de niveau 0', 'Novembre : valider le lot B', 'Sauvegarde de niveau 1 différentielle',
          'Décembre : valider le lot C et archiver le journal', 'Figer la référence de toutes les lignes', 'Relire N0, N1 et les journaux nécessaires',
          'Mettre le tablespace des ventes hors ligne', 'Simuler la perte du fichier', 'Constater l’erreur Oracle', 'RESTORE : ramener le fichier',
          'RECOVER : rejouer les changements', 'Remettre en ligne et contrôler', 'Comparer toutes les données']
OBJECTIFS = dict(rpo='0 facture validée perdue', rto=600)          # objectifs pedagogiques de l'exercice, pas des mesures


def chaine(jeux, debut):
    """Dernier niveau 0 fait depuis le debut de la session, puis les niveaux 1 faits ensuite."""
    utiles = [j for j in jeux or [] if j['scn'] >= debut]
    zeros = [j['cle'] for j in utiles if j['niveau'] == 0]
    return sorted((j for j in utiles if j['cle'] == max(zeros) or (j['niveau'] == 1 and j['cle'] > max(zeros))), key=lambda j: j['cle']) if zeros else []


def journaux_necessaires(journaux, depuis, jusqua):
    """Sequences archivees qui couvrent sans trou les changements entre le niveau 1 et la validation du lot C. None = pas disponible."""
    utiles = sorted({(j['sequence'], j['premier'], j['suivant']) for j in journaux or [] if j['suivant'] > depuis and j['premier'] <= jusqua})
    if not utiles or utiles[0][1] > depuis or utiles[-1][2] <= jusqua or any(a[2] != b[1] for a, b in zip(utiles, utiles[1:])):
        return None
    return [u[0] for u in utiles]


def _panne(m):
    p = m.get('panne')
    return p if p and (p.get('perdu') or not p.get('retour')) else None


def recover_valable(p):
    return bool(p.get('restore')) and bool(p.get('recover')) and p['recover'] >= p['restore']


def avancer(m, r, heure):
    """Met la memoire a jour d'apres les faits. Change de session quand la base annonce une nouvelle session."""
    ts, fic = r.get('tablespace'), r['fichiers']
    s = r.get('session')
    fichier = (r.get('datafile') or {}).get('scn')
    if not ts or not r.get('datafile'):
        m.clear()
        return 'absent'
    if (s and s['id'] != (m.get('session') or {}).get('id')) or (m.get('fichier') not in (None, fichier)):
        m.clear()
    m['fichier'] = fichier
    if s:
        m['session'] = s
    if r.get('imports') is not None:
        m['imports'] = r['imports']
    hors_ligne = ts['statut'] != 'ONLINE'
    p = m.get('panne')
    debut = (m.get('session') or {}).get('scn', 0)
    if hors_ligne and (not p or p.get('retour')):
        borne = (dt.datetime.fromisoformat(heure) - dt.timedelta(seconds=15)).isoformat(sep=' ')
        p = m['panne'] = dict(heure=max(borne, p['retour']) if p else borne, observe=heure, jeux=chaine(r.get('jeux'), debut), perdu=False,
                              reference=(r.get('reference') or {}).get('heure'))
        m.pop('verifie', None)
    if fic['dbf'] and not (p and p.get('perdu') and not p.get('retour')):
        m['inode'] = fic.get('inode_dbf')
    if p and hors_ligne and not fic['dbf']:
        p['perdu'] = True
        p['copie_vue'] = p.get('copie_vue') or fic['panne']
        if fic['panne'] and m.get('inode') and fic.get('inode_panne') == m['inode']:
            p.setdefault('renomme', heure)
        err = p.setdefault('erreurs', {})
        if r.get('erreurs_lecture') and not err.get('lecture'):
            err['lecture'] = dict(heure=heure, lignes=r['erreurs_lecture'])
        if r.get('tentative') and not err.get('en_ligne'):
            err['en_ligne'] = r['tentative']
    if p and not p.get('retour'):
        faits = [h for h in r.get('historique') or [] if h['debut'] >= p['heure'] and h['statut'].startswith('COMPLETED') and 'VALIDATE' not in h['operation']]
        restore = next((h for h in faits if h['operation'].startswith('RESTORE') and h.get('notre_fichier')), None)
        recover = next((h for h in faits if h['operation'].startswith('RECOVER')), None)
        if restore and fic['dbf']:
            p['restore'], p['restore_fin'] = restore['debut'], restore['fin']
        if recover:
            p['recover'], p['recover_fin'] = recover['debut'], recover['fin']
    q = _panne(m)
    limite = q['observe'] if q else '9999'
    suivis = {str(j['cle']) for j in (q['jeux'] if q else chaine(r.get('jeux'), debut))}
    for l in r.get('lectures') or []:
        if str(l['cle']) in suivis and l['heure'] < limite:
            m.setdefault('lectures', {}).setdefault(str(l['cle']), l['heure'])
    for l in r.get('journaux_relus') or []:
        if l['heure'] < limite and l['heure'] >= (m.get('session') or {}).get('debut', ''):
            m.setdefault('journaux', {})[str(l['sequence'])] = l['heure']
    if q is None or not q.get('perdu'):                                 # les besoins sont figes des que le fichier est perdu
        n1 = max((j['scn'] for j in chaine(r.get('jeux'), debut) if j['niveau'] == 1), default=None)
        c = (m.get('imports') or {}).get('C')
        m['sequences'] = journaux_necessaires(r.get('journaux'), n1, c['scn_fin']) if n1 and c and c.get('scn_fin') else None
        m['apres_c'] = [j['cle'] for j in r.get('sauvegardes_fichier') or [] if c and j['scn'] > c['scn']]
    ref = r.get('reference')
    if ref and ref.get('session') == (m.get('session') or {}).get('id') and not (q and ref['heure'] > q['observe']):
        m['reference'] = ref
    if hors_ligne:
        return 'panne' if not fic['dbf'] else 'recupere' if recover_valable(p) else 'restaure' if p.get('restore') else 'hors_ligne'
    if p:
        p.setdefault('retour', heure)
    q = _panne(m)
    comp = r.get('comparaison')
    if q and not m.get('verifie') and comp and not manques(m, r, comp):
        m['verifie'] = dict(heure=comp['heure'], comparaison=comp, empreinte=r.get('empreinte'))
    elif m.get('verifie') and not m['verifie'].get('empreinte') and r.get('empreinte'):
        m['verifie']['empreinte'] = r['empreinte']
    return 'normal'


def manques(m, r, comp=None):
    """Ce qui manque pour declarer la reprise prouvee. Liste vide = prouvee."""
    p, l = _panne(m) or {}, []
    comp = comp or r.get('comparaison')
    if not m.get('reference'):
        l.append('aucune référence figée avant la panne')
    if not p.get('perdu'):
        l.append('aucune perte du fichier constatée')
    if not p.get('restore'):
        l.append('RESTORE de ce fichier pas constaté')
    if not recover_valable(p):
        l.append('RECOVER après RESTORE pas constaté')
    if (r.get('tablespace') or {}).get('statut') != 'ONLINE':
        l.append('tablespace pas en ligne')
    if r.get('a_recuperer') != 0:
        l.append('un fichier demande encore une récupération')
    if m.get('apres_c'):
        l.append('une sauvegarde contient déjà le lot C : la preuve ne porterait pas sur le redo')
    if not comp or comp.get('session') != (m.get('session') or {}).get('id') or comp['heure'] < (p.get('retour') or '9999'):
        l.append('comparaison complète pas encore faite')
    elif comp['differences']:
        l.append('%d différence(s) avec la référence' % comp['differences'])
    return l


def etapes(m, r, phase):
    s, imp, p = m.get('session') or {}, m.get('imports') or {}, _panne(m) or {}
    jeux = p['jeux'] if p.get('jeux') else chaine(r.get('jeux'), s.get('scn', 0)) if s else []
    n0 = next((j for j in jeux if j['niveau'] == 0), None)
    n1 = [j for j in jeux if j['niveau'] == 1]
    b, c, lus = imp.get('B'), imp.get('C'), m.get('lectures') or {}
    base, perdu, err = r.get('base') or {}, bool(p.get('perdu')), p.get('erreurs') or {}
    seq, relus = m.get('sequences'), m.get('journaux') or {}
    n0_bon = bool(n0) and (not b or n0['scn'] < b['scn'])
    n1_bon = bool(n1) and bool(b) and n1[-1]['scn'] > (b.get('scn_fin') or 0) and (not c or n1[-1]['scn'] < c['scn'])
    ref = m.get('reference')
    ref_bonne = bool(ref) and bool(c) and ref['scn'] > (c.get('scn_fin') or 10**18)
    jeux_lus = bool(jeux) and bool(n1) and all(str(j['cle']) in lus for j in jeux)
    seq_lues = bool(seq) and all(str(x) in relus for x in seq)
    faits = [base.get('log_mode') == 'ARCHIVELOG' and base.get('open_mode') == 'READ WRITE' and bool(r.get('identite')) and 'A' in imp,
             n0_bon, bool(b), n1_bon, bool(c) and bool(seq) and not m.get('apres_c'), ref_bonne, jeux_lus and seq_lues, bool(p), perdu and bool(p.get('renomme')),
             bool(err.get('en_ligne')), perdu and bool(p.get('restore')), perdu and recover_valable(p), perdu and phase == 'normal' and r.get('a_recuperer') == 0, bool(m.get('verifie')) and phase == 'normal']
    x = {}
    if not r.get('identite'):
        x[1] = 'identité du laboratoire V3 pas confirmée'
    if n0 and not n0_bon:
        x[2] = 'le niveau 0 a été fait après le lot B'
    if n1 and not n1_bon:
        x[4] = 'le niveau 1 ne se place pas entre le lot B et le lot C'
    if c and not faits[4]:
        x[5] = 'une sauvegarde contient déjà le lot C' if m.get('apres_c') else 'lot C validé, mais son journal n’est pas encore archivé'
    if ref and not ref_bonne:
        x[6] = 'la référence a été figée avant la fin du lot C'
    elif p and not ref:
        x[6] = 'aucune référence figée avant la panne'
    if not faits[6] and (p or any(str(j['cle']) in lus for j in jeux) or (seq and any(str(q) in relus for q in seq))):
        manque = ['niveau %d (n° %s)' % (j['niveau'], j['cle']) for j in jeux if str(j['cle']) not in lus] + ['journal %s' % q for q in seq or [] if str(q) not in relus]
        x[7] = 'pas relu : ' + (', '.join(manque) or 'niveau 1 ou journaux absents')
    if perdu and not faits[8]:
        x[9] = 'une copie .PANNE existe, mais rien ne prouve que c’est l’ancien fichier' if p.get('copie_vue') else 'fichier introuvable, mais aucune copie .PANNE constatée'
    if perdu and not faits[9]:
        x[10] = 'lecture refusée par Oracle, mais aucune remise en ligne refusée (ORA-01157) constatée' if err.get('lecture') else 'aucune erreur Oracle lue'
    if perdu and phase == 'normal' and not faits[13]:
        x[14] = ' ; '.join(manques(m, r)) or 'comparaison à relire'
    return [dict(numero=n, titre=TITRES[n - 1], statut='validee' if ok else 'a_confirmer' if n in x else 'attente', raison=None if ok else x.get(n)) for n, ok in enumerate(faits, 1)]


def prochaine(liste):
    fin = max((x['numero'] for x in liste if x['statut'] == 'validee'), default=0)
    return next((x['numero'] for x in liste if x['statut'] != 'validee' and not (x['statut'] == 'a_confirmer' and (x['numero'] < fin or x['numero'] == 9))), None)


def _s(a, b):
    return None if not a or not b else int((dt.datetime.fromisoformat(b) - dt.datetime.fromisoformat(a)).total_seconds())


def bilan(m, r):
    """Objectifs, durees observees et pertes mesurees, chacun a part. Rien n'est affiche sans comparaison complete."""
    p, v = _panne(m) or {}, m.get('verifie')
    t = (v or {}).get('comparaison', {}).get('tables', {})
    perte = {k: t[k]['manquantes'] for k in ('factures', 'lignes', 'clients', 'produits')} if v else None
    modifie = bool(v and v.get('empreinte') and r.get('empreinte') and v['empreinte'] != r['empreinte'])
    r1, r2 = _s(p.get('restore'), p.get('restore_fin')), _s(p.get('recover'), p.get('recover_fin'))
    return dict(objectifs=OBJECTIFS, detection=p.get('observe'), verification=(v or {}).get('heure'), remise_en_ligne=p.get('retour'),
                duree_indisponible=_s(p.get('observe'), p.get('retour')), duree_totale=_s(p.get('observe'), (v or {}).get('heure')), restore=r1, recover=r2,
                perte=perte, differences=(v or {}).get('comparaison', {}).get('differences'), modifie=modifie)
