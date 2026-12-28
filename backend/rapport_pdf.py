"""Rapport PDF de la reprise, ecrit sans aucune dependance. Tout vient des preuves enregistrees ; une preuve absente reste « A confirmer »."""
import zlib
import horloge
from devise import TAUX, mad

L, H, M = 595, 842, 46                      # A4 en points
ROUGE, NOIR, GRIS, VERT, ORANGE = (.78, .27, .20), (.16, .15, .14), (.42, .42, .45), (.02, .45, .33), (.70, .40, .02)
# Largeurs Helvetica (millièmes) des caractères courants ; les autres valent 556.
LARG = {**{c: 278 for c in " .,:;!/|'"}, **{c: 222 for c in 'ijl'}, **{c: 333 for c in '-()rt'}, **{c: 500 for c in 'ckszvxyJ'}, **{c: 722 for c in 'wCDHNRU'}, **{c: 667 for c in 'ABEKPSVXY'}, **{c: 833 for c in 'mM'}, 'I': 278, 'W': 944, 'G': 778, 'O': 778, 'Q': 778, 'F': 611, 'T': 611, 'Z': 611, '—': 1000}


def largeur(t, corps, gras=False):
    return sum(LARG.get(c, 556) for c in t) * corps / 1000 * (1.06 if gras else 1)


class Pdf:
    def __init__(self):
        self.pages, self.y = [], 0
        self.page()

    def page(self):
        self.pages.append([]); self.y = H - M

    def _t(self, x, y, t, corps, gras, couleur):
        t = str(t).replace('’', "'").replace('…', '...').replace('→', '->').replace('\u202f', ' ').replace('\xa0', ' ')
        b = t.encode('cp1252', 'replace').replace(b'\\', b'\\\\').replace(b'(', b'\\(').replace(b')', b'\\)')
        self.pages[-1].append(b'BT /F%d %g Tf %.2f %.2f %.2f rg %.1f %.1f Td (%s) Tj ET' % (2 if gras else 1, corps, *couleur, x, y, b))

    def place(self, h):
        if self.y - h < M + 20:
            self.page()

    def texte(self, t, corps=10, gras=False, couleur=NOIR, retrait=0, apres=4):
        mots, ligne = str(t).split(' '), ''
        for m in mots + [None]:
            if m is None or largeur((ligne + ' ' + m).strip(), corps, gras) > L - 2 * M - retrait:
                self.place(corps * 1.4); self.y -= corps * 1.35
                self._t(M + retrait, self.y, ligne, corps, gras, couleur); ligne = m or ''
            else:
                ligne = (ligne + ' ' + m).strip()
        self.y -= apres

    def titre(self, t):
        self.place(60); self.y -= 10
        self.texte(t, 13, True, ROUGE, apres=5)
        self.pages[-1].append(b'%.2f %.2f %.2f RG .8 w %d %.1f m %d %.1f l S' % (*ROUGE, M, self.y, L - M, self.y)); self.y -= 6

    def tableau(self, entete, lignes, parts):
        x0 = [M + (L - 2 * M) * sum(parts[:i]) for i in range(len(parts))]
        for k, r in enumerate([entete] + lignes):
            corps, cellules = 9, []
            for i, c in enumerate(r):
                couleur = NOIR
                if isinstance(c, tuple):
                    c, couleur = c
                place, mots, l = (L - 2 * M) * parts[i] - 6, str(c).split(' '), ['']
                for m in mots:
                    if l[-1] and largeur(l[-1] + ' ' + m, corps, k == 0) > place: l.append(m)
                    else: l[-1] = (l[-1] + ' ' + m).strip()
                cellules.append((l, couleur))
            h = max(len(c[0]) for c in cellules) * 11.5 + 5
            self.place(h)
            for i, (l, couleur) in enumerate(cellules):
                for n, t in enumerate(l):
                    self._t(x0[i], self.y - 11 - n * 11.5, t, corps, k == 0, GRIS if k == 0 else couleur)
            self.y -= h
            self.pages[-1].append(b'.85 .85 .87 RG .5 w %d %.1f m %d %.1f l S' % (M, self.y, L - M, self.y))
        self.y -= 6

    def octets(self, pied):
        for n, p in enumerate(self.pages, 1):
            p.append(b'BT /F1 8 Tf .42 .42 .45 rg %d 28 Td (%s) Tj ET' % (M, ('%s - page %d / %d' % (pied, n, len(self.pages))).encode('cp1252', 'replace')))
        objs = [b'<< /Type /Catalog /Pages 2 0 R >>', None, b'<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>', b'<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>']
        ref = []
        for p in self.pages:
            flux = zlib.compress(b'\n'.join(p))
            objs.append(b'<< /Length %d /Filter /FlateDecode >>\nstream\n%s\nendstream' % (len(flux), flux))
            objs.append(b'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 %d %d] /Resources << /Font << /F1 3 0 R /F2 4 0 R >> >> /Contents %d 0 R >>' % (L, H, len(objs)))
            ref.append(b'%d 0 R' % len(objs))
        objs[1] = b'<< /Type /Pages /Kids [%s] /Count %d >>' % (b' '.join(ref), len(ref))
        out, pos = b'%PDF-1.4\n%\xe2\xe3\xcf\xd3\n', []
        for i, o in enumerate(objs, 1):
            pos.append(len(out)); out += b'%d 0 obj\n%s\nendobj\n' % (i, o)
        x = len(out)
        return out + b'xref\n0 %d\n0000000000 65535 f \n' % (len(objs) + 1) + b''.join(b'%010d 00000 n \n' % p for p in pos) + b'trailer << /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n' % (len(objs) + 1, x)


def nombre(n): return f'{n:,}'.replace(',', ' ')
def duree(s): return 'à confirmer' if s is None else '%d s' % s if s < 60 else '%d min %02d s' % divmod(s, 60)
def heure(h): return horloge.afficher(h)[11:] if h else 'à confirmer'


def rapport(e):
    v, p = e['v3'], Pdf()
    b, ref, apres, comp, prouve = v['bilan'], v['reference'], v['apres'], v['comparaison'], bool(v['verification']) and not v['bilan']['modifie']
    p.texte('Rapport de reprise après incident', 20, True, apres=2)
    p.texte('Boutique en ligne sur Oracle Database 21c XE - Atelier 1 - Groupe 4 - UPF', 10.5, couleur=GRIS, apres=2)
    p.texte('Session n° %s, ouverte le %s. Rapport produit le %s (heure locale).' % (v['session']['id'] if v['session'] else '-', horloge.afficher(v['session']['debut']) if v['session'] else '-', horloge.afficher(e['heure_base'])), 10.5, couleur=GRIS, apres=8)
    p.texte('Question : une facture validée après la dernière sauvegarde peut-elle être retrouvée si le fichier des ventes devient inaccessible ?', 11.5, True, apres=6)
    if prouve:
        n = v['verification']['comparaison']['tables']['lignes']['identiques']
        p.texte('Réponse : oui, prouvé dans cette session. %s lignes sur %s sont identiques à la référence, et la facture %s est revenue avec ses %d lignes et son montant.' % (nombre(n), nombre(n), ref['temoin']['numero'], ref['temoin']['lignes']), 11.5, True, VERT, apres=4)
    else:
        raison = 'les données ont été modifiées depuis la vérification' if b['modifie'] else ' ; '.join(v['manques']) or 'le parcours n’est pas terminé'
        p.texte('Réponse : à confirmer. %s.' % (raison[0].upper() + raison[1:]), 11.5, True, ORANGE, apres=4)
    p.titre('1. Objectifs, durées observées et pertes mesurées')
    p.tableau(['Objectif fixé pour l’exercice', 'Observé dans cette session', 'Résultat'], [
        ['RPO : %s' % b['objectifs']['rpo'], 'Factures perdues : %s, lignes perdues : %s' % ((nombre(b['perte']['factures']), nombre(b['perte']['lignes'])) if b['perte'] else ('à confirmer',) * 2),
         ('Atteint', VERT) if prouve and not b['perte']['factures'] else ('À confirmer', ORANGE)],
        ['RTO : %s' % duree(b['objectifs']['rto']), 'Ventes indisponibles : %s' % duree(b['duree_indisponible']), ('Atteint', VERT) if b['duree_indisponible'] is not None and b['duree_indisponible'] <= b['objectifs']['rto'] and prouve else ('À confirmer', ORANGE)],
        ['', 'RESTORE : %s ; RECOVER : %s ; détection à preuve complète : %s' % (duree(b['restore']), duree(b['recover']), duree(b['duree_totale'])), '']], [.34, .48, .18])
    p.texte('Durées mesurées par l’application depuis la détection de la panne, temps de l’opérateur compris.', 8.5, couleur=GRIS)
    p.titre('2. Avant et après')
    diff = lambda t: ('à confirmer', ORANGE) if not comp else (nombre(sum(comp['tables'][t][k] for k in ('modifiees', 'manquantes', 'ajoutees'))), VERT if sum(comp['tables'][t][k] for k in ('modifiees', 'manquantes', 'ajoutees')) == 0 else ROUGE)
    x = lambda f, g: (f(ref) if ref else 'pas de référence', f(apres) if comp and apres else 'à confirmer', g)
    egal = lambda f: ('à confirmer', ORANGE) if not (ref and comp and apres) else ('identique', VERT) if f(ref) == f(apres) else ('différent', ROUGE)
    p.tableau(['Contenu lu dans Oracle', 'Avant (%s)' % heure(ref and ref['heure']), 'Après (%s)' % heure(comp and comp['heure']), 'Différences'],
              [[nom, *x(lambda r, t=t: nombre(r['tables'][t]['lignes']), diff(t))] for nom, t in (('Factures', 'factures'), ('Lignes de facture', 'lignes'), ('Clients identifiés', 'clients'), ('Produits', 'produits'))]
              + [['Montant net signé', *x(lambda r: mad(r['totaux']['net']), egal(lambda r: r['totaux']['net']))],
                 ['Facture témoin 581587', *x(lambda r: '%d lignes, %s' % (r['temoin']['lignes'], mad(r['temoin']['montant'])), egal(lambda r: r['temoin']))],
                 ['SHA-256 des lignes', *x(lambda r: r['tables']['lignes']['sha256'][:20] + '...', egal(lambda r: r['tables']['lignes']['sha256']))]], [.3, .26, .26, .18])
    p.texte('Méthode : toutes les lignes de toutes les tables sont écrites dans l’ordre de leur clé, avant la panne puis après la reprise, et comparées une par une. La référence est gardée hors du fichier de données. Aucun fichier source n’est réimporté.', 9)
    p.titre('3. Sauvegardes et journaux utilisés')
    p.tableau(['Élément', 'Numéro', 'Terminé', 'Relu avant la panne'], [['Niveau %d (%s)' % (j['niveau'], j['etiquette']), 'jeu %s, %.1f Mo' % (j['cle'], j['octets'] / 1048576), heure(j['fin']), (heure(j['relu']), VERT) if j['relu'] else ('À confirmer', ORANGE)] for j in v['jeux']]
              + [['Journal archivé', 'séquence %s' % s['sequence'], '-', (heure(s['relu']), VERT) if s['relu'] else ('À confirmer', ORANGE)] for s in v['sequences']], [.3, .28, .17, .25])
    p.titre('4. Erreurs Oracle réellement lues')
    err = (v['panne'] or {}).get('erreurs') or {}
    lues = [(k, l) for k in ('en_ligne', 'lecture') for l in (err.get(k) or {}).get('lignes', [])]
    for k, l in lues or [(None, 'Aucune erreur enregistrée dans cette session : à confirmer.')]:
        p.texte((heure(err[k]['heure']) + '  ' if k else '') + l, 9, couleur=NOIR if k else ORANGE, apres=1)
    p.titre('5. Preuves des 14 étapes')
    nom = dict(validee=('Prouvée', VERT), a_confirmer=('À confirmer', ORANGE), attente=('Pas faite', GRIS))
    p.tableau(['N°', 'Étape', 'Statut'], [[t['numero'], t['titre'] + (' - ' + t['raison'] if t['raison'] else ''), nom[t['statut']]] for t in v['etapes']], [.07, .75, .18])
    p.titre('6. Données')
    m = v['manifeste'] or {}
    p.texte('D. Chen (2015), Online Retail, UCI Machine Learning Repository, DOI 10.24432/C5BW33, licence CC BY 4.0. Ventes réelles du 01/12/2010 au 09/12/2011.', 9)
    p.texte('Transformations : trois lots chronologiques sans couper de facture, numéro de ligne source conservé, montants d’origine gardés en GBP dans Oracle. %s lignes rejetées.' % (m.get('anomalies') or {}).get('lignes rejetees', '-'), 9)
    p.texte('Montants affichés en dirhams : 1 GBP = %s MAD. %s, cours du %s, consulté le %s. Taux fixe : ce sont des équivalents à cette date, pas la valeur de l’époque des ventes. La comparaison avant / après porte sur les montants d’origine, sans arrondi.' % (TAUX['taux'].replace('.', ','), TAUX['source'], '/'.join(reversed(TAUX['date_cours'].split('-'))), '/'.join(reversed(TAUX['consulte_le'].split('-')))), 9)
    return p.octets('RMAN Control Center V3 - Groupe 4 - UPF - Atelier 1')
