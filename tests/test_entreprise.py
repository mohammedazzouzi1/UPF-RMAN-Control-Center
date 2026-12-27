"""Tests reels du mode Entreprise : vraie base, vrai navigateur Edge, vraies commandes.  python tests/test_entreprise.py [web mixte robuste]"""
import gzip, hashlib, json, re, subprocess, sys, time, zlib
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

WEB = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(WEB / 'backend')); import devise, labo
C, URL = labo.CONTENEUR, 'http://127.0.0.1:' + labo.reglage('APP_PORT', '8323')
MDP = (WEB / 'data' / 'MOT_DE_PASSE_ADMIN.txt').read_text().strip()
RES = WEB / 'tests' / 'resultats_entreprise.jsonl'
externes, js = [], []
MEMBRES = re.compile((WEB / 'tests' / 'noms_interdits.txt').read_text(encoding='utf-8').strip() if (WEB / 'tests' / 'noms_interdits.txt').exists() else '(?!)', re.I)     # liste locale, jamais publiee
OPS = ['controle', 'niveau0', 'lot_b', 'niveau1', 'lot_c', 'reference', 'valider', 'hors_ligne', 'panne', 'erreur', 'restore', 'recover', 'en_ligne', 'comparer']
FICHIERS = ['niveau0.rman', 'lot_B.sql', 'niveau1.rman', 'lot_C.sql', 'archiver.sql', 'figer_reference.sh', 'valider.sh', 'hors_ligne.sql', 'panne.sh', 'erreur_attendue.sql', 'restore.rman', 'recover.rman', 'en_ligne.sql', 'comparer.sh']


def noter(s, nom, ok, detail=''):
    with RES.open('a', encoding='utf-8') as f: f.write(json.dumps(dict(heure=time.strftime('%H:%M:%S'), serie=s, test=nom, ok=bool(ok), detail=str(detail)[:300]), ensure_ascii=False) + '\n')
    print(('OK  ' if ok else 'ECHEC ') + s + ' | ' + nom + ('' if ok else ' | ' + str(detail)[:700]), flush=True)
    if not ok: raise AssertionError(nom)


def term(f):
    r = subprocess.run(['docker', 'exec', C, 'bash', '/labo/scripts/run.sh', 'v3_' + f], capture_output=True, text=True, encoding='utf-8', errors='replace')
    return r.returncode, r.stdout


def sql(*l):
    r = subprocess.run(['docker', 'exec', '-i', C, 'sqlplus', '-S', '/nolog'], input='\n'.join(['connect / as sysdba', 'set heading off feedback off pagesize 0 linesize 300', 'alter session set container=XEPDB1;', *l, 'exit']) + '\n', capture_output=True, text=True)
    return r.stdout.strip()


net = lambda t: re.sub(r'\s+', ' ', t).strip()
api = lambda pg, u: pg.request.get(URL + u).json()
etat = lambda pg: api(pg, '/api/etat')['etat']
post = lambda pg, u, d=None: pg.request.post(URL + u, headers={'X-RMAN': '1'}, data=d or {})
statuts = lambda e: ''.join({'validee': 'V', 'a_confirmer': '?', 'attente': '.'}[x['statut']] for x in e['etapes'])


def attendre(pg, f, delai=60):
    fin = time.time() + delai
    while time.time() < fin:
        e = etat(pg)
        try:
            if f(e): return e
        except (KeyError, TypeError): pass
        time.sleep(0.5)
    raise AssertionError('delai depasse ' + statuts(e) + ' ' + str(e.get('phase')))


def aller(pg, page): pg.goto(URL + '/#' + page); pg.wait_for_timeout(500)


def finir(pg):
    fin = time.time() + 200
    while (t := api(pg, '/api/etat')['travail'])['statut'] == 'en cours' and time.time() < fin: time.sleep(0.4)
    return t


def lancer(pg, s, op):
    fin = time.time() + 20                     # comme un utilisateur : le bouton doit d'abord devenir actif
    while api(pg, '/api/etat')['empechements']['v3_' + op] and time.time() < fin: time.sleep(0.4)
    r = post(pg, '/api/operations/v3_' + op, {'confirme': True}); t = finir(pg) if r.ok else {}
    noter(s, 'operation ' + op, r.ok and t['statut'] == 'réussie', r.text()[:200] if not r.ok else t['lignes'][-6:]); return t


def nouvelle(pg, s):
    if etat(pg)['phase'] != 'normal': raise AssertionError('le tablespace doit etre en ligne')
    lancer(pg, s, 'session'); e = attendre(pg, lambda e: statuts(e) == 'V' + '.' * 13); return e


def pdf(pg):
    b = pg.request.get(URL + '/api/v3/rapport.pdf').body()
    return b, b'\n'.join(zlib.decompress(x) for x in re.findall(rb'stream\n(.*?)\nendstream', b, re.S)).decode('cp1252').replace('\\', '')


MESURE = """() => { const p = [], dep = x => Math.max(x.scrollWidth - x.clientWidth, x.scrollHeight - x.clientHeight), c = document.querySelector('[data-presentation] [data-code]');
  if (c) { if (dep(c) > 1) p.push('commande coupee'); const n = s => s.replace(/\\s+/g, ' ').trim(), a = n([...c.children].map(l => l.textContent).join(' ')), b = n([...c.children].map(l => l.dataset.ligne).join(' ')); if (a !== b) p.push('texte different ' + a); if (parseFloat(getComputedStyle(c).fontSize) < 15.5) p.push('police petite') }
  if (document.documentElement.scrollHeight > innerHeight + 1) p.push('page qui defile');
  document.querySelectorAll('[data-presentation] main section').forEach(x => { if (dep(x) > 2) p.push('cadre trop plein ' + dep(x)) });
  const m = document.querySelector('[data-presentation] main > div'); if (m && dep(m) > 2) p.push('vue trop haute ' + dep(m)); return p }"""


def serie_web(pg):
    """Parcours entier avec les boutons du mode presentation, chronometre."""
    s = 'V3-web'; e = nouvelle(pg, s)
    aller(pg, 'boutique'); expect(pg.locator('[data-tuile="Facture témoin"]')).to_contain_text('à venir')
    noter(s, 'nouvelle session : lot A seul, chiffres lus dans Oracle', '431' in pg.locator('[data-tuile="Lignes de facture"]').inner_text() and pg.locator('[data-lot="B"]').inner_text().endswith('pas encore chargé'))
    aller(pg, 'presentation'); t0 = time.time()
    for n, op in enumerate(OPS, 1):
        pg.locator(f'[data-pas="{n}"]').click(); b = pg.get_by_role('button', name='Exécuter cette étape'); expect(b).to_be_enabled(timeout=30000); b.click()
        if pg.locator('[data-valider]').count(): pg.locator('[data-valider]').click()
        time.sleep(0.6); t = finir(pg); e = attendre(pg, lambda e: statuts(e)[n - 1] == 'V', 30)
        noter(s, f'etape {n} : bouton {op}, preuve lue', t['operation'] == 'v3_' + op and t['statut'] == 'réussie', (t['operation'], t['lignes'][-5:]))
        if n == 5:
            c = net(pg.locator('[data-resultat-direct]').inner_text()); noter(s, 'des que le lot C est valide, la facture temoin est affichee', e['v3']['tableau']['temoin'] and '15 lignes, 3 282,76 MAD' in c, c[:300])
            _, texte = pdf(pg); noter(s, 'rapport avant la panne : rien n est annonce', 'à confirmer' in texte.lower() and 'oui, prouvé' not in texte)
        if n == 9:
            aller(pg, 'boutique'); expect(pg.locator('[data-indisponible]')).to_be_visible(timeout=15000); tuiles = pg.locator('[data-tuile]')
            noter(s, 'pendant la panne : tous les indicateurs « Indisponible »', all('Indisponible' in tuiles.nth(i).inner_text() for i in range(tuiles.count())) and tuiles.count() == 8)
            noter(s, 'historique date explicitement', re.search(r'Historique, lu à \d\d:\d\d:\d\d avant l’incident', pg.locator('[data-dernier]').inner_text()))
            noter(s, 'pendant la panne : facture refusee, import refuse', pg.request.get(URL + '/api/v3/factures/581587').status == 409 and 'RESTORE et RECOVER' in post(pg, '/api/operations/v3_lot_c', {'confirme': True}).text())
            aller(pg, 'reprise'); noter(s, 'avant / apres pendant la panne : apres = Indisponible', pg.locator('[data-avant-apres-v3]').inner_text().count('Indisponible') == 7); aller(pg, 'presentation')
    noter(s, 'parcours complet chronometre (machine)', True, f'{time.time() - t0:.0f} s')
    e = etat(pg); b = e['v3']['bilan']; noter(s, '14 preuves, 0 perte, 541 909 lignes identiques', statuts(e) == 'V' * 14 and b['differences'] == 0 and b['perte'] == dict(factures=0, lignes=0, clients=0, produits=0) and e['v3']['verification']['comparaison']['tables']['lignes']['identiques'] == 541909, b)
    aller(pg, 'boutique'); pg.locator('[data-temoin]').click(); expect(pg.locator('[data-facture="581587"]')).to_contain_text('MAD'); noter(s, 'facture temoin retrouvee en deux actions : 15 lignes, 3 282,76 MAD', pg.locator('[data-facture] tbody tr').count() == 15 and net(pg.locator('[data-facture] [data-montant]').inner_text()) == '3 282,76 MAD')
    exact = sql("select to_char(sum(case when montant>0 then montant end),'FM999999990.000')||' '||to_char(sum(case when montant<0 then montant end),'FM999999990.000')||' '||to_char(sum(montant),'FM999999990.000') from boutique.lignes;").split()
    noter(s, 'Oracle garde les montants GBP d origine', exact == ['10666684.544', '-918936.610', '9747747.934'], exact)
    lu = [net(pg.locator(f'[data-tuile="{t}"]').inner_text()) for t in ('Chiffre d’affaires', 'Retours et corrections', 'Montant net signé', 'Facture témoin')]
    noter(s, 'indicateurs en MAD : conversion exacte des valeurs d Oracle', all(devise.mad(x) in y for x, y in zip(exact + ['249.45'], lu)), lu)
    deborde = pg.evaluate("""() => [...document.querySelectorAll('[data-tuile]')].filter(t => [...t.querySelectorAll('div')].some(d => d.scrollWidth > d.clientWidth + 1 || d.getBoundingClientRect().right > t.getBoundingClientRect().right - 8)).map(t => t.dataset.tuile)""")
    noter(s, 'aucun montant ne deborde de sa carte', not deborde, deborde)
    t = [x for x in api(pg, '/api/journal') if x['operation'] == 'v3_lot_c'][0]['lignes']; noter(s, 'facture au terminal : tableau entier sur 72 colonnes', sum(bool(re.match(r'\s+5419?\d+ 2', x)) and len(x) <= 73 and x.count('.') >= 2 for x in t) >= 14, [len(x) for x in t][-20:])
    pays = [x.split('|') for x in sql("select f.pays||'|'||to_char(sum(l.montant),'FM999999990.000') from boutique.lignes l join boutique.factures f on f.numero=l.numero group by f.pays order by sum(l.montant) desc fetch first 8 rows only;").splitlines()]
    page = net(pg.locator('main').inner_text()); noter(s, 'pays et produits en MAD', all(p.strip() + ' ' + devise.mad(m) in page for p, m in pays) and page.count(' MAD') > 40, page[-900:])
    sans = [p for p in ('boutique', 'reprise', 'demonstration', 'commandes') if (aller(pg, p), '£' in pg.locator('body').inner_text())[1]]; noter(s, 'aucun montant en livres dans l interface', not sans, sans)
    aller(pg, 'reprise'); l = [net(x) for x in pg.locator('[data-avant-apres-v3] tr', has_text='Montant net').locator('td').all_inner_texts()]; noter(s, 'avant / apres : meme montant en MAD', l[1] == l[2] == '128 280 362,81 MAD', l)
    v = etat(pg)['v3']; noter(s, 'avant / apres : meme montant d origine, sans arrondi', v['reference']['totaux'] == v['apres']['totaux'] and v['reference']['totaux']['net'] == '9747747.934')
    t = [x for x in api(pg, '/api/journal') if x['operation'] == 'v3_en_ligne'][0]['lignes']; noter(s, 'terminal : GBP d origine et MAD cote a cote', any('249.45' in x and '3282.76' in x for x in t), t[-6:])
    b, texte = pdf(pg); noter(s, 'rapport PDF : reprise prouvee, sans nom de membre', b.startswith(b'%PDF') and 'oui, prouvé' in texte and '541 909' in texte and texte.count('128 280 362,81 MAD') == 2 and texte.count('3 282,76 MAD') == 2 and 'Bank Al-Maghrib' in texte and '£' not in texte and not MEMBRES.search(texte))
    for theme in (0, 1):
        nom = 'sombre' if pg.locator('html.dark').count() else 'clair'
        aller(pg, 'presentation')
        for w, h in ((1280, 720), (1366, 768), (1920, 1080)):
            pg.set_viewport_size({'width': w, 'height': h}); pg.keyboard.press('1'); mal = []
            for n in range(1, 15): pg.locator(f'[data-pas="{n}"]').click(); pg.wait_for_timeout(90); mal += [(n, x) for x in pg.evaluate(MESURE)]
            for k in '23': pg.keyboard.press(k); pg.wait_for_timeout(300); mal += [('vue ' + k, x) for x in pg.evaluate(MESURE)]
            noter(s, f'presentation {nom} {w}x{h} : 14 etapes et 2 vues entieres', not mal, mal)
        pg.set_viewport_size({'width': 1600, 'height': 900}); pg.get_by_role('button', name='Changer de thème').click()
    vus = [p for p in ('boutique', 'reprise', 'demonstration', 'commandes', 'presentation') if (aller(pg, p), MEMBRES.search(pg.locator('body').inner_text()))[1]]
    noter(s, 'aucun nom de membre : pages et serveur', not vus and not MEMBRES.search(pg.request.get(URL + '/api/catalogue').text()), vus)


def serie_mixte(pg):
    """Terminal puis Web, etapes sautees, aucune double execution."""
    s = 'V3-mixte'; ancienne = etat(pg)['v3']['session']['id']
    noter(s, 'nouvelle session au terminal', term('nouvelle_session.sh')[0] == 0); e = attendre(pg, lambda e: e['v3']['session']['id'] == ancienne + 1)
    noter(s, 'la session precedente ne valide rien', statuts(e) == 'V' + '.' * 13 and not e['v3']['verification'] and not e['v3']['reference'], statuts(e))
    aller(pg, 'reprise')
    noter(s, 'niveau 0 au terminal', term('niveau0.rman')[0] == 0); expect(pg.locator('[data-point="Niveau 0"]')).to_have_attribute('data-etat', 'ok', timeout=15000); noter(s, 'niveau 0 du terminal visible sans clic', True)
    lancer(pg, s, 'lot_b'); code, out = term('lot_B.sql'); noter(s, 'lot B deja charge par le Web : refus au terminal, aucun doublon', code != 0 and 'ORA-20010' in out and sql('select count(*) from boutique.lignes;') == '516384', out[-300:])
    noter(s, 'niveau 1 au terminal', term('niveau1.rman')[0] == 0); attendre(pg, lambda e: statuts(e)[3] == 'V'); noter(s, 'lot C au terminal', term('lot_C.sql')[0] == 0)
    e = attendre(pg, lambda e: statuts(e)[4] == '?'); noter(s, 'journal pas archive : a confirmer', 'archivé' in e['etapes'][4]['raison'])
    r = post(pg, '/api/operations/v3_lot_c', {'confirme': True}); noter(s, 'lot C deja fait au terminal : pas de double execution par le Web', r.status == 409 and 'déjà' in r.text(), r.text())
    term('archiver.sql'); attendre(pg, lambda e: statuts(e)[4] == 'V')
    r = post(pg, '/api/operations/v3_hors_ligne', {'confirme': True}); noter(s, 'panne refusee sans reference ni relecture', r.status == 409 and 'référence' in r.text())
    t = lancer(pg, s, 'reference'); noter(s, 'reference : sortie courte et lisible', len(t['lignes']) < 12, len(t['lignes'])); code, out = term('figer_reference.sh'); noter(s, 'reference jamais remplacee', code != 0 and 'existe deja' in out)
    # on saute la relecture et la remise en ligne refusee : la suite reste possible, sans fausse preuve
    noter(s, 'hors ligne et perte au terminal', term('hors_ligne.sql')[0] == 0 and term('panne.sh')[0] == 0); e = attendre(pg, lambda e: e['phase'] == 'panne' and statuts(e)[9] == '?')
    noter(s, 'etapes sautees : 7 et 10 a confirmer, avec la raison', statuts(e)[5:10] == 'V?VV?' and 'niveau 0' in e['etapes'][6]['raison'], (statuts(e), e['etapes'][6]))
    r = post(pg, '/api/scenario', {'scenario': 'six'}); noter(s, 'changement de scenario refuse pendant la panne', r.status == 409)
    code, out = term('panne.sh'); noter(s, 'deuxieme perte refusee', code != 0 and 'ARRET' in out)
    lancer(pg, s, 'restore'); noter(s, 'RECOVER au terminal', term('recover.rman')[0] == 0); attendre(pg, lambda e: e['phase'] == 'recupere')
    r = post(pg, '/api/operations/v3_recover', {'confirme': True}); noter(s, 'RECOVER deja fait au terminal : bouton refuse', r.status == 409)
    lancer(pg, s, 'en_ligne'); noter(s, 'comparaison au terminal', term('comparer.sh')[0] == 0); e = attendre(pg, lambda e: e['v3']['verification'])
    noter(s, 'reprise prouvee, etapes sautees toujours a confirmer', statuts(e) == 'VVVVVV?VV?VVVV', statuts(e))
    # donnee modifiee, nombre de lignes et montants constants
    sql("update boutique.lignes set description='MODIFIE' where ligne_id=541910;", 'commit;'); e = attendre(pg, lambda e: e['v3']['bilan']['modifie'], 30)
    noter(s, 'description changee, 541 909 lignes : modification signalee', sql('select count(*) from boutique.lignes;') == '541909' and e['v3']['verification'])
    aller(pg, 'reprise'); expect(pg.locator('[data-conclusion-v3]')).to_contain_text('Données modifiées'); code, out = term('comparer.sh')
    noter(s, 'comparaison : la ligne fautive est trouvee', code != 0 and 'modifiees 1' in out and '541910' in out, out[-500:]); _, texte = pdf(pg); noter(s, 'rapport : ancien succes non repris', 'oui, prouvé' not in texte)
    sql("update boutique.lignes set description='BAKING SET 9 PIECE RETROSPOT ' where ligne_id=541910;", 'commit;'); attendre(pg, lambda e: not e['v3']['bilan']['modifie'], 30); noter(s, 'valeur d origine remise : alerte retiree', term('comparer.sh')[0] == 0)


def serie_robuste(pg):
    """Source officielle = contenu d'Oracle, interruption, separation des scenarios."""
    s = 'V3-robuste'; e = etat(pg); dossier = max((WEB / 'resultats' / 'v3').glob('session_*/apres/lignes.csv.gz'), key=lambda x: x.stat().st_mtime).parent
    lots = WEB / 'donnees' / 'lots'; src = b''.join((lots / f'{l}_lignes.csv').read_bytes() for l in 'ABC')
    src = b''.join(sorted(src.splitlines(True), key=lambda x: int(x.split(b'|', 1)[0]))); ora = gzip.decompress((dossier / 'lignes.csv.gz').read_bytes())
    noter(s, 'les 541 909 lignes d Oracle sont celles du classeur officiel, octet pour octet', hashlib.sha256(src).digest() == hashlib.sha256(ora).digest(), (len(src), len(ora)))
    fac = sorted(b''.join((lots / f'{l}_factures.csv').read_bytes() for l in 'ABC').splitlines()); noter(s, 'les 25 900 factures aussi', fac == sorted(gzip.decompress((dossier / 'factures.csv.gz').read_bytes()).splitlines()) and len(fac) == 25900)
    nouvelle(pg, s); noter(s, 'niveau 0', term('niveau0.rman')[0] == 0)
    # chargement coupe en plein milieu : tout ou rien
    coupeur = subprocess.Popen(['docker', 'exec', '-i', C, 'sqlplus', '-S', '/nolog'], stdin=(WEB / 'tests' / 'coupeur.sql').open(), stdout=subprocess.PIPE, text=True)
    time.sleep(1.5); _, vu = term('lot_B.sql'); coupeur.communicate(); time.sleep(2); n = sql('select count(*) from boutique.lignes;'); coupe = re.search(r'ORA-(00028|01012|03113|03114|03135)', vu)
    noter(s, 'chargement interrompu : aucune ligne gardee', coupe and n == '431673', (vu[-400:], n)); code, out = term('lot_B.sql'); noter(s, 'chargement relance apres interruption : complet, sans doublon', code == 0 and sql('select count(*) from boutique.lignes;') == '516384', out[-200:])
    # deux scenarios jamais melanges
    r = post(pg, '/api/operations/niveau0'); noter(s, 'operation du scenario pedagogique refusee en mode Entreprise', r.status == 409 and 'autre scénario' in r.text())
    r = post(pg, '/api/clients', {'id': 1, 'nom': 'x', 'etape': 'x'}); noter(s, 'ecriture de client pedagogique refusee en mode Entreprise', r.status == 409)
    aller(pg, 'boutique'); pg.locator('[data-scenario="six"]').click(); expect(pg.get_by_role('heading', name='Tableau de bord')).to_be_visible(timeout=15000)
    attendre(pg, lambda e: e['scenario'] == 'six' and e.get('phase')); r = post(pg, '/api/operations/v3_niveau1', {'confirme': True}); noter(s, 'operation Entreprise refusee en mode pedagogique', r.status == 409)
    codes = set()
    for i in range(20):                        # changements rapides : jamais d'etat melange
        post(pg, '/api/scenario', {'scenario': ('entreprise', 'six')[i % 2]}); x = pg.request.get(URL + '/api/etat'); codes.add(x.status); y = x.json()['etat'] if x.ok else {}
        if ('v3' in y) != (y.get('scenario') == 'entreprise'): codes.add('melange')
        time.sleep(0.15)
    noter(s, 'vingt changements rapides de scenario : aucun etat melange', codes == {200}, codes); attendre(pg, lambda e: e['scenario'] == 'six' and e.get('phase')); aller(pg, 'tableau'); pg.wait_for_timeout(1500)
    noter(s, 'mode pedagogique : ses 7 pages', pg.locator('aside nav a').count() == 7); pg.locator('[data-scenario="entreprise"]').click(); expect(pg.get_by_role('heading', name='Boutique en ligne')).to_be_visible(timeout=15000)
    e = attendre(pg, lambda e: e['scenario'] == 'entreprise' and e.get('v3')); noter(s, 'retour au mode Entreprise : session intacte', statuts(e).startswith('VVV'), statuts(e))
    # panne, puis arret du serveur au milieu
    for op in ('niveau1', 'lot_c', 'reference', 'valider', 'hors_ligne', 'panne', 'erreur'): lancer(pg, s, op)
    ps = ['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File']; subprocess.run(ps + [str(WEB / 'STOP_RMAN.ps1'), '-GarderBase'], capture_output=True)
    subprocess.run(ps + [str(WEB / 'START_RMAN.ps1'), '-SansNavigateur'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=300)
    pg.goto(URL); pg.locator('input[type=password]').fill(MDP); pg.get_by_role('button', name='Se connecter').click(); expect(pg.get_by_text('Synchronisé avec Oracle')).to_be_visible(timeout=60000)
    e = attendre(pg, lambda e: e['phase'] == 'panne'); noter(s, 'serveur coupe pendant la panne : preuves conservees', statuts(e) == 'VVVVVVVVVV....', statuts(e))
    for op in ('restore', 'recover', 'en_ligne', 'comparer'): lancer(pg, s, op)
    e = etat(pg); noter(s, 'reprise prouvee apres interruption', statuts(e) == 'V' * 14, statuts(e)); nouvelle(pg, s)


choix = sys.argv[1:] or ['web', 'mixte', 'robuste']
with sync_playwright() as p:
    nav = p.chromium.launch(channel='msedge', headless=True); ctx = nav.new_context(viewport={'width': 1600, 'height': 900})

    def filtrer(route):
        if route.request.url.startswith((URL, 'data:')): route.continue_()
        else: externes.append(route.request.url); route.abort()
    ctx.route('**/*', filtrer); pg = ctx.new_page(); pg.set_default_timeout(60000); pg.on('pageerror', lambda e: js.append(str(e)))
    pg.goto(URL); pg.locator('input[type=password]').fill(MDP); pg.get_by_role('button', name='Se connecter').click(); expect(pg.get_by_text('Synchronisé avec Oracle')).to_be_visible()
    if etat(pg)['scenario'] != 'entreprise': assert post(pg, '/api/scenario', {'scenario': 'entreprise'}).ok; attendre(pg, lambda e: e.get('v3'))
    try:
        for k in choix: dict(web=serie_web, mixte=serie_mixte, robuste=serie_robuste)[k](pg)
        noter('-'.join(choix), 'aucune ressource Internet, aucune erreur JavaScript', not externes and not js, (externes, js))
    except Exception as x:
        (WEB / 'captures').mkdir(exist_ok=True); pg.screenshot(path=str(WEB / 'captures' / '_echec.png')); print('ARRET :', type(x).__name__, str(x)[:900]); sys.exit(1)
    finally: nav.close()
print('SERIES TERMINEES :', choix)
