"""Tests reels du scenario pedagogique (six clients) de RMAN Control Center (vrai navigateur Edge, vraie base). Usage : python tests/test_complet.py [a b c d e f g]"""
import datetime, json, os, re, subprocess, sys, time, urllib.request, urllib.error
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

WEB = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(WEB / 'backend')); import labo
CAP = WEB / 'captures'; URL = 'http://127.0.0.1:' + labo.reglage('APP_PORT', '8323')
MDP = (WEB / 'data' / 'MOT_DE_PASSE_ADMIN.txt').read_text().strip()
RESULTATS = WEB / 'tests' / 'resultats.jsonl'
C = labo.CONTENEUR
externes, erreurs_js = [], []


def noter(serie, nom, ok, detail=''):
    with RESULTATS.open('a', encoding='utf-8') as f:
        f.write(json.dumps(dict(heure=time.strftime('%H:%M:%S'), serie=serie, test=nom, ok=bool(ok), detail=str(detail)[:300]), ensure_ascii=False) + '\n')
    print(('OK  ' if ok else 'ECHEC ') + serie + ' | ' + nom + (' | ' + str(detail)[:200] if not ok else ''), flush=True)
    if not ok:
        raise AssertionError(nom)


def sql(*lignes, pdb=True):
    entree = ['connect / as sysdba', 'set heading off feedback off pagesize 0 linesize 200']
    if pdb: entree.append('alter session set container=XEPDB1;')
    r = subprocess.run(['docker', 'exec', '-i', C, 'sqlplus', '-S', '/nolog'], input='\n'.join(entree + list(lignes) + ['exit']) + '\n', capture_output=True, text=True)
    return r.stdout.strip()


def rman(*lignes):
    r = subprocess.run(['docker', 'exec', '-i', C, 'rman', 'target', '/'], input='\n'.join(lignes) + '\nexit\n', capture_output=True, text=True)
    assert 'RMAN-00569' not in r.stdout, r.stdout[-1500:]
    return r.stdout


def etat(page):
    return page.request.get(URL + '/api/etat').json()['etat']


def attendre(page, predicat, delai=60):
    fin = time.time() + delai
    while time.time() < fin:
        e = etat(page)
        try:
            if predicat(e): return e
        except (KeyError, TypeError): pass
        time.sleep(0.5)
    raise AssertionError('delai depasse : ' + json.dumps(etat(page))[:600])


def aller(page, nom):
    page.goto(URL + '/#' + nom)
    page.wait_for_timeout(700)


def operation(page, serie, cle, delai=600, bouton=None):
    """Clique le bouton de l'operation (et confirme), puis attend le resultat reel."""
    avant = page.request.get(URL + '/api/etat').json()['travail']
    b = bouton or page.locator(f'[data-op="{cle}"]').first
    expect(b).to_be_enabled(timeout=60000)
    b.click()
    if page.locator('[data-valider]').count():
        page.locator('[data-valider]').click()
    fin = time.time() + delai
    while time.time() < fin:
        t = page.request.get(URL + '/api/etat').json()['travail']
        if t and t['operation'] == cle and t['statut'] != 'en cours' and (not avant or t['id'] != avant['id']):
            noter(serie, 'bouton ' + cle, t['statut'] == 'réussie', f"{t['duree']} s " + ' '.join(t['lignes'][-4:]))
            return t
        time.sleep(0.5)
    noter(serie, 'bouton ' + cle, False, 'delai depasse')


def photo(page, nom, entiere=True):
    page.wait_for_timeout(600)
    page.screenshot(path=str(CAP / (nom + '.png')), full_page=entiere)


ETAPES = ['verifier', 'creer_tablespace', 'creer_utilisateur', 'creer_table', 'clients_1_2', 'niveau0', 'clients_3_4', 'niveau1',
          'clients_5_6', 'valider', 'hors_ligne', 'renommer', 'erreur', 'restore', 'recover', 'en_ligne']
SIX = ['Amine', 'Sara', 'Yassine', 'Imane', 'Omar', 'Nora']


def reinitialiser(page, serie):
    aller(page, 'demonstration')
    operation(page, serie, 'reinitialiser')
    attendre(page, lambda e: e['phase'] == 'absent')
    noter(serie, 'reinitialisation : plus de TBS_RMAN', True)


def serie_web(page):
    """A. Demonstration entierement depuis l'interface."""
    s = 'A-web'
    reinitialiser(page, s)
    t0 = time.time()
    for n, cle in enumerate(ETAPES, 1):
        aller(page, 'demonstration')
        page.locator(f'[data-demo="{n}"]').click()
        operation(page, s, cle, bouton=page.get_by_role('button', name='Exécuter cette étape'))
        expect(page.locator(f'[data-demo="{n}"]')).to_have_attribute('data-fait', 'true', timeout=30000)
        noter(s, f'etape {n} validee par l etat reel', True)
        if n == 9:
            aller(page, 'clients'); expect(page.locator('tr[data-client]')).to_have_count(6); photo(page, '03_clients_six')
            aller(page, 'tableau'); photo(page, '01_tableau_de_bord')
        if n == 13:
            aller(page, 'panne'); expect(page.locator('[data-panne]')).to_be_visible(); photo(page, '06_panne_en_cours')
            aller(page, 'clients'); expect(page.locator('[data-erreur]')).to_be_visible(); expect(page.locator('tr[data-client]')).to_have_count(0); photo(page, '07_clients_inaccessibles')
            aller(page, 'tableau'); photo(page, '02_tableau_pendant_panne')
            noter(s, 'panne : clients inaccessibles, pas de faux zero', etat(page)['clients'] is None)
        if n == 14:
            aller(page, 'recuperation'); noter(s, 'pas de succes annonce avant verification', page.locator('[data-succes]').count() == 0)
    aller(page, 'recuperation')
    operation(page, s, 'verifier_donnees')
    expect(page.locator('[data-succes]')).to_be_visible()
    photo(page, '08_recuperation_reussie')
    e = etat(page)
    noter(s, 'six clients identiques apres recuperation', [c['nom'] for c in e['clients']] == SIX and e['clients'] == e['panne']['reference'], e['clients'])
    noter(s, 'duree machine de la demonstration web', True, f'{time.time() - t0:.0f} s')
    aller(page, 'demonstration'); expect(page.locator('[data-progression]')).to_have_text('16 / 16'); photo(page, '09_demonstration_terminee')
    aller(page, 'commandes'); page.locator('summary', has_text='RESTORE').first.click(); photo(page, '10_commandes_journaux', False)


def serie_terminal(page):
    """B. Demonstration entierement dans les terminaux, l'interface observe."""
    s = 'B-terminal'
    reinitialiser(page, s)
    source = (WEB / 'backend' / 'demo' / 'guide.py').read_text(encoding='utf-8')
    g = {'__file__': str(WEB / 'backend' / 'demo' / 'guide.py')}
    exec(source.split('sorties = os.path.join')[0].replace("C = 'RMAN_GROUPE_4'", 'C = %r' % C), g)
    for n, x in enumerate(g['S'], 1):
        sortie = g['lancer'](x)
        err = [l for l in sortie.splitlines() if l.startswith(('ORA-', 'SP2-')) or 'RMAN-00569' in l]
        noter(s, f'commande manuelle {n}', (n == 13 and any('ORA-01157' in l for l in err)) or (n != 13 and not err), err[:3])
        if n in (2, 4, 5, 6, 7, 8, 9, 11, 12, 14, 15, 16):       # laisser l'interface observer, comme un humain
            time.sleep(5)
        if n == 13:
            attendre(page, lambda e: e['phase'] == 'panne' and 'ORA-' in (e['erreur_clients'] or ''))
            aller(page, 'presentation'); page.locator('[data-pas="13"]').click()
            expect(page.locator('[data-resultat-direct]')).to_contain_text('Erreur attendue confirmée', timeout=10000)
            noter(s, 'panne tapee au terminal : erreur attendue reconnue', page.locator('[data-resultat-direct] pre').count() == 0)
            aller(page, 'demonstration')
    e = attendre(page, lambda e: e['verification'] and e['phase'] == 'normal', 60)
    noter(s, 'interface : recuperation verifiee apres travail manuel', e['clients'] == e['panne']['reference'] and len(e['clients']) == 6, e['clients'])
    noter(s, 'interface : RESTORE et RECOVER manuels detectes', e['panne']['restore'] and e['panne']['recover'], e['panne'])
    aller(page, 'demonstration'); expect(page.locator('[data-progression]')).to_have_text('16 / 16', timeout=30000)
    noter(s, 'les 16 etapes validees sans aucun clic', True)
    page.locator('[data-demo="16"]').click(); v = page.locator('[data-verification-finale]').inner_text()
    noter(s, 'verification finale apres travail manuel', all(m in v for m in ('ONLINE', '6 lignes lues', '0 fichier à récupérer', '6 lignes identiques sur 6')), v)
    photo(page, '11_mode_manuel_16_sur_16')


def serie_mixte(page):
    """C. Demonstration mixte avec synchronisation dans les deux sens."""
    s = 'C-mixte'
    reinitialiser(page, s)
    aller(page, 'clients')
    for cle in ('creer_tablespace', 'creer_utilisateur', 'creer_table', 'clients_1_2'):
        operation(page, s, cle)
    # Web -> SQL*Plus
    page.locator('[data-ajouter]').click(); page.locator('input[name="id"]').fill('90'); page.locator('input[name="nom"]').fill("Test d'été"); page.locator('[data-valider]').click()
    expect(page.locator('tr[data-client="90"]')).to_be_visible(timeout=15000)
    noter(s, 'client ajoute depuis le Web present dans SQL*Plus', "Test d" in sql("select nom from rman_demo.clients where id=90;"), sql("select nom from rman_demo.clients where id=90;"))
    # SQL*Plus -> Web, sans recharger la page
    t0 = time.time()
    sql("insert into rman_demo.clients values (91,'DepuisSQLPlus','terminal');", 'commit;')
    expect(page.locator('tr[data-client="91"]')).to_be_visible(timeout=15000)
    noter(s, 'client ajoute dans SQL*Plus apparu automatiquement', True, f'{time.time() - t0:.1f} s')
    photo(page, '04_synchronisation_sqlplus')
    page.get_by_role('button', name='Modifier DepuisSQLPlus').click(); page.locator('input[name="nom"]').fill('Modifie'); page.locator('[data-valider]').click()
    expect(page.locator('tr[data-client="91"]')).to_contain_text('Modifie', timeout=15000)
    noter(s, 'modification depuis le Web visible dans SQL*Plus', 'Modifie' in sql('select nom from rman_demo.clients where id=91;'))
    page.get_by_placeholder('Rechercher un client').fill('sara'); expect(page.locator('tr[data-client]')).to_have_count(1); noter(s, 'recherche', True)
    page.get_by_placeholder('Rechercher un client').fill('')
    page.get_by_role('button', name='Supprimer Modifie').click(); photo(page, '05_confirmation_suppression', False); page.locator('[data-valider]').click()
    expect(page.locator('tr[data-client="91"]')).to_have_count(0, timeout=15000)
    sql("delete from rman_demo.clients where id=90;", 'commit;'); expect(page.locator('tr[data-client="90"]')).to_have_count(0, timeout=15000)
    noter(s, 'suppressions Web et SQL*Plus synchronisees', sql('select count(*) from rman_demo.clients;') == '2')
    # sauvegardes : tous les boutons du centre
    aller(page, 'sauvegardes')
    for cle in ('niveau0', 'niveau1', 'niveau1c', 'archives', 'controlfile', 'valider', 'lister', 'complete'):
        page.locator(f'[data-choix="{cle}"]').click()
        if cle == 'complete' and os.environ.get('SANS_COMPLETE'):      # evite 600 Mo dans une FRA deja remplie ; a signaler dans le rapport
            expect(page.locator('[data-op="complete"]')).to_be_enabled(timeout=30000); print('SAUTE C-mixte | sauvegarde complete non lancee (FRA preservee)', flush=True); continue
        t = operation(page, s, cle, delai=900)
        if cle in ('niveau0', 'complete'):
            noter(s, f'taille reelle affichee ({cle})', (t['octets'] or 0) > 0, t['octets'])
    photo(page, '12_centre_de_sauvegarde')
    # sauvegarde lancee dans le terminal : visible dans le Web
    n = etat(page)['total_sauvegardes']['nombre']
    rman('BACKUP ARCHIVELOG ALL TAG \'MANUEL\';')
    e = attendre(page, lambda e: e['total_sauvegardes']['nombre'] > n)
    noter(s, 'sauvegarde RMAN manuelle detectee', any(x['tag'] == 'MANUEL' for x in e['sauvegardes']))
    sql("insert into rman_demo.clients values (3,'Yassine','avant niveau 1');", "insert into rman_demo.clients values (4,'Imane','avant niveau 1');", 'commit;')
    attendre(page, lambda e: len(e['clients']) == 4)
    aller(page, 'clients'); operation(page, s, 'clients_5_6')
    # panne par le bouton unique
    aller(page, 'panne'); expect(page.locator('[data-op="panne"]')).to_be_enabled(timeout=30000); photo(page, '13_avant_panne')
    page.locator('[data-op="panne"]').click(); photo(page, '14_confirmation_panne', False); page.locator('[data-valider]').click()
    attendre(page, lambda e: e['phase'] == 'panne', 120)
    fin = time.time() + 90
    while page.request.get(URL + '/api/etat').json()['travail']['statut'] == 'en cours' and time.time() < fin: time.sleep(1)
    t = page.request.get(URL + '/api/etat').json()['travail']
    noter(s, 'bouton Simuler une panne', t['statut'] == 'réussie', t['lignes'][-5:])
    noter(s, 'erreur Oracle reelle affichee', any('ORA-01157' in l for l in t['lignes']))
    # protections
    r = page.request.post(URL + '/api/operations/niveau0', headers={'X-RMAN': '1'}, data={})
    noter(s, 'sauvegarde refusee pendant la panne', r.status == 409, r.text())
    # RESTORE par le Web, RECOVER dans RMAN, remise en ligne par le Web
    aller(page, 'recuperation'); operation(page, s, 'restore')
    attendre(page, lambda e: e['phase'] == 'restaure')
    rman('RECOVER TABLESPACE XEPDB1:TBS_RMAN;')
    attendre(page, lambda e: e['phase'] == 'recupere')
    noter(s, 'RECOVER manuel detecte par l interface', True)
    aller(page, 'recuperation'); operation(page, s, 'en_ligne'); operation(page, s, 'verifier_donnees')
    expect(page.locator('[data-succes]')).to_be_visible(); photo(page, '15_recuperation_mixte')
    e = etat(page)
    noter(s, 'six clients identiques (mixte)', [c['nom'] for c in e['clients']] == SIX)


def serie_robustesse(page, nav):
    """D. Securite, erreurs, coupures, hors ligne, fermeture et reouverture."""
    s = 'D-robustesse'
    # securite
    anon = nav.new_context()
    noter(s, 'sans connexion : 401', anon.request.get(URL + '/api/etat').status == 401)
    noter(s, 'mot de passe faux refuse', anon.request.post(URL + '/api/connexion', headers={'X-RMAN': '1'}, data={'mot_de_passe': 'faux'}).status == 401)
    anon.close()
    noter(s, 'requete sans en-tete anti-CSRF refusee', page.request.post(URL + '/api/operations/lister', data={}).status == 403)
    noter(s, 'hote etranger refuse', page.request.get(URL + '/api/etat', headers={'Host': 'attaque.example'}).status == 403)
    noter(s, 'operation inconnue refusee', page.request.post(URL + '/api/operations/rm_rf', headers={'X-RMAN': '1'}, data={}).status == 404)
    noter(s, 'operation destructive sans confirmation refusee', page.request.post(URL + '/api/operations/reinitialiser', headers={'X-RMAN': '1'}, data={}).status == 400)
    mal = "x'); drop table rman_demo.clients; --"[:30]
    r = page.request.post(URL + '/api/clients', headers={'X-RMAN': '1'}, data={'id': 99, 'nom': mal, 'etape': 'injection'})
    noter(s, 'tentative d injection stockee comme simple texte', r.status == 200 and mal in sql('select nom from rman_demo.clients where id=99;'), r.text())
    r = page.request.post(URL + '/api/clients', headers={'X-RMAN': '1'}, data={'id': 99, 'nom': 'doublon', 'etape': 'x'})
    noter(s, 'identifiant en double : message clair', r.status == 409 and 'existe' in r.text(), r.text())
    page.request.delete(URL + '/api/clients/99', headers={'X-RMAN': '1'})
    # double operation simultanee
    a = page.request.post(URL + '/api/operations/valider', headers={'X-RMAN': '1'}, data={})
    b = page.request.post(URL + '/api/operations/lister', headers={'X-RMAN': '1'}, data={})
    noter(s, 'deux operations simultanees refusees', a.status == 200 and b.status == 409, (a.status, b.status))
    fin = time.time() + 90
    while page.request.get(URL + '/api/etat').json()['travail']['statut'] == 'en cours' and time.time() < fin: time.sleep(1)
    # interface : theme, presentation, mode manuel
    aller(page, 'tableau'); page.get_by_role('button', name='Changer de thème').click(); photo(page, '16_mode_sombre'); noter(s, 'mode sombre', page.locator('html.dark').count() == 1)
    page.get_by_role('button', name='Mode présentation').click(); page.wait_for_timeout(800); noter(s, 'mode presentation', page.locator('html.presentation').count() == 1); photo(page, '17_mode_presentation', False)
    page.get_by_role('button', name='Mode présentation').click(); page.get_by_role('button', name='Changer de thème').click()
    aller(page, 'sauvegardes'); page.locator('[data-mode="manuel"]').click(); expect(page.locator('[data-op]').first).to_be_disabled(); photo(page, '18_mode_manuel'); noter(s, 'mode manuel : boutons desactives', True)
    page.locator('[data-mode="interface"]').click()
    aller(page, 'commandes'); page.locator('button', has_text='Copier').first.click(); noter(s, 'bouton Copier', 'sqlplus' in page.evaluate('navigator.clipboard.readText()'))
    # conteneur arrete puis redemarre par le bouton
    aller(page, 'tableau')
    subprocess.run(['docker', 'stop', '-t', '120', C], capture_output=True)
    bouton = page.get_by_role('button', name='Démarrer le conteneur'); expect(bouton).to_be_visible(timeout=60000); photo(page, '19_conteneur_arrete')
    noter(s, 'conteneur arrete signale', True)
    bouton.click()
    attendre(page, lambda e: e['instance']['statut'] == 'OPEN' and e['pdb']['open_mode'] == 'READ WRITE' and len(e['clients']) == 6, 300)
    noter(s, 'redemarrage et reconnexion automatiques, six clients conserves', True)
    # fermeture et reouverture de l'application
    ps = ['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File']
    subprocess.run(ps + [str(WEB / 'STOP_RMAN.ps1')], capture_output=True)
    expect(page.get_by_text('Connexion au serveur interrompue')).to_be_visible(timeout=30000); photo(page, '20_serveur_arrete', False); noter(s, 'arret du serveur signale', True)
    subprocess.run(ps + [str(WEB / 'START_RMAN.ps1'), '-SansNavigateur'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=600)
    page.goto(URL); page.locator('input[type=password]').fill(MDP); page.get_by_role('button', name='Se connecter').click()
    expect(page.get_by_text('Synchronisé avec Oracle')).to_be_visible(timeout=60000)
    e = attendre(page, lambda e: e['verification'] and len(e['clients']) == 6)
    noter(s, 'reouverture : etat, reference et verification conserves', True)
    noter(s, 'reouverture : preuves des 16 etapes conservees', all(x['statut'] == 'validee' for x in e['etapes']), [x for x in e['etapes'] if x['raison']])


def serie_v2(page):
    """E. Nouveaux comportements de la V2. Part de l'etat laisse par la serie D (recuperation verifiee)."""
    s = 'E-v2'
    aller(page, 'sauvegardes')
    for cle in ('niveau0', 'niveau1', 'niveau1c', 'complete', 'archives', 'controlfile', 'valider', 'lister'):
        page.locator(f'[data-choix="{cle}"]').click()
        vu = page.locator('[data-journal]').get_attribute('data-journal')
        noter(s, f'resultat affiche = operation choisie ({cle})', vu in (cle, 'vide'), vu)
    for bloc, attendu in (('niveau0', 16), ('niveau1', 2), ('niveau1c', 4), ('complete', 16)):
        page.locator(f'[data-choix="{bloc}"]').click()
        n = page.locator('[data-illustration] [data-copie="true"]').count()
        noter(s, f'illustration {bloc} : {attendu} blocs copies', n == attendu, n)
    noter(s, 'illustration annoncee comme non reelle', 'ce ne sont pas vos donn' in page.locator('[data-illustration]').inner_text())

    aller(page, 'clients'); expect(page.locator('tr[data-client]')).to_have_count(6)
    texte = page.locator('main').inner_text()
    noter(s, 'accents : apres les sauvegardes affiche avec accent', 'après les sauvegardes' in texte and 'apres les sauvegardes' not in texte)
    noter(s, 'valeur Oracle inchangee (affichage seul)', 'apres les sauvegardes' in sql('select etape from rman_demo.clients where id=5;'))
    noter(s, 'trois groupes de clients', page.locator('[data-groupe]').count() == 3)

    aller(page, 'recuperation'); expect(page.locator('[data-succes]')).to_contain_text('6/6 clients récupérés')
    noter(s, 'bilan 6/6 apres verification reelle', True)
    noter(s, 'chronologie : 8 etapes faites', page.locator('[data-etape][data-fait="true"]').count() == 8)

    aller(page, 'tableau')
    noter(s, 'police Inter locale chargee', page.evaluate("document.fonts.check('16px \\'Inter Variable\\'')"))
    h1 = page.locator('[data-actualisation] b').inner_text(); page.wait_for_timeout(9000)
    noter(s, 'derniere actualisation avance', page.locator('[data-actualisation] b').inner_text() != h1)
    page.locator('[data-noeud="fra"]').click(); expect(page.locator('[data-detail]')).to_contain_text('fichiers dans')
    noter(s, 'architecture interactive : detail reel', True)
    noter(s, 'aucun flux anime au repos', page.locator('[data-lien][data-actif="true"]').count() == 0)
    page.request.post(URL + '/api/operations/valider', headers={'X-RMAN': '1'}, data={})
    expect(page.locator('[data-lien="rman-fra"]')).to_have_attribute('data-actif', 'true', timeout=10000)
    noter(s, 'flux anime pendant une operation de l application', True)
    expect(page.locator('[data-lien="rman-fra"]')).to_have_attribute('data-actif', 'false', timeout=120000)
    p = subprocess.Popen(['docker', 'exec', '-i', C, 'rman', 'target', '/'], stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, text=True)
    p.stdin.write('BACKUP VALIDATE DATABASE;\nexit\n'); p.stdin.close()
    expect(page.locator('[data-lien="rman-fra"]')).to_have_attribute('data-actif', 'true', timeout=60000)
    noter(s, 'flux anime pendant une operation tapee dans le terminal', True)
    p.wait(timeout=600)

    aller(page, 'commandes')
    total = page.locator('[data-commande]').count()
    sommes = 0
    for outil in ('SQL', 'RMAN', 'Docker'):
        page.locator(f'[data-filtre-outil="{outil}"]').click(); sommes += page.locator('[data-commande]').count()
    noter(s, 'filtres SQL, RMAN, Docker', sommes == total, (sommes, total))
    page.locator('[data-filtre-outil="Tous"]').click(); page.locator('[data-filtre-statut="réussie"]').click()
    noter(s, 'filtre par statut', 0 < page.locator('[data-commande]').count() <= total)
    page.locator('[data-filtre-statut="tous"]').click(); page.locator('[data-recherche]').fill('RECOVER TABLESPACE')
    noter(s, 'recherche dans les commandes', 0 < page.locator('[data-commande]').count() < total)
    page.locator('[data-recherche]').fill('')
    noter(s, 'erreurs voulues distinguees', 'erreurs attendues' in page.locator('[data-commande="panne"]').inner_text())
    page.locator('[data-commande="restore"] > summary').click(); page.locator('[data-commande="restore"] [data-agrandir]').first.click()
    expect(page.locator('[role=dialog]')).to_be_visible(); page.keyboard.press('Escape'); expect(page.locator('[role=dialog]')).to_have_count(0)
    noter(s, 'resultat en plein ecran puis Echap', True)

    # mode presentation
    aller(page, 'tableau'); page.get_by_role('button', name='Mode présentation').click(); expect(page.locator('[data-presentation]')).to_be_visible()
    num = page.locator('[data-etape-courante]')
    page.keyboard.press('Home'); expect(num).to_have_text('1'); page.keyboard.press('ArrowRight'); expect(num).to_have_text('2')
    page.keyboard.press('ArrowLeft'); expect(num).to_have_text('1'); page.keyboard.press('End'); expect(num).to_have_text('16')
    noter(s, 'presentation : navigation au clavier', True)
    noter(s, 'presentation : sans barre laterale', page.locator('aside').count() == 0)
    for w, h in ((1280, 720), (1366, 768), (1920, 1080)):
        page.set_viewport_size({'width': w, 'height': h}); trop = []
        page.keyboard.press('1')
        for n in range(1, 17):
            page.locator(f'[data-pas="{n}"]').click(); page.wait_for_timeout(120)
            d = page.evaluate("""() => { const d = document.documentElement; const s = [...document.querySelectorAll('[data-presentation] main section')];
                return Math.max(d.scrollHeight - innerHeight, d.scrollWidth - innerWidth, ...s.map(x => x.scrollHeight - x.clientHeight)) }""")
            if d > 2: trop.append((n, d))
        noter(s, f'presentation {w}x{h} : 16 etapes sans defilement', not trop, trop)
        for touche, nom in (('2', 'schema'), ('3', 'clients')):
            page.keyboard.press(touche); page.wait_for_timeout(300)
            d = page.evaluate("() => { const x = document.querySelector('[data-presentation] main > div'); return Math.max(document.documentElement.scrollHeight - innerHeight, x.scrollHeight - x.clientHeight) }")
            noter(s, f'presentation {w}x{h} : vue {nom} sans defilement', d <= 2, d)
    page.set_viewport_size({'width': 1600, 'height': 900}); page.keyboard.press('1')
    noms = []
    for n in range(1, 17):
        page.locator(f'[data-pas="{n}"]').click()
        t = page.locator('[data-presentation]').inner_text()
        if any(m in t for m in ('darija', 'À dire', 'Sortie de référence')) or page.locator('[data-darija], [data-dire]').count(): noms.append(n)
    noter(s, 'presentation : ni darija, ni phrases, ni notes personnelles, ni references', not noms, noms)
    page.keyboard.press('Escape'); expect(page.locator('[data-presentation]')).to_have_count(0); noter(s, 'presentation : Echap quitte', True)

    # nouvelle demonstration : l ancien .PANNE ne bloque pas, les anciens resultats disparaissent
    noter(s, 'copie .PANNE presente apres la recuperation', etat(page)['fichiers']['panne'])
    reinitialiser(page, s)
    noter(s, 'apres reinitialisation : plus de copie .PANNE', etat(page)['fichiers']['panne'] is False)
    empechement = page.request.get(URL + '/api/etat').json()['empechements']['panne'] or ''
    noter(s, 'aucun blocage .PANNE pour la nouvelle demonstration', '.PANNE' not in empechement, empechement)
    aller(page, 'presentation'); page.locator('[data-pas="6"]').click()
    noter(s, 'presentation : aucun resultat des anciennes repetitions', page.locator('[data-resultat-direct] pre').count() == 0)
    page.keyboard.press('Escape')
    aller(page, 'recuperation'); noter(s, 'pas de succes affiche apres reinitialisation', page.locator('[data-succes]').count() == 0)
    # aucun nom de membre dans l'interface : seules les mentions Groupe 4, UPF et Atelier 1 sont permises
    membre = re.compile((WEB / 'tests' / 'noms_interdits.txt').read_text(encoding='utf-8').strip() if (WEB / 'tests' / 'noms_interdits.txt').exists() else '(?!)', re.I); vus = []     # liste locale, jamais publiee
    catalogue = page.request.get(URL + '/api/catalogue').text()
    noter(s, 'aucun nom de membre envoye par le serveur', not membre.search(catalogue) and '"qui"' not in catalogue)
    for nom in ('tableau', 'clients', 'sauvegardes', 'panne', 'recuperation', 'commandes'):
        aller(page, nom)
        if membre.search(page.locator('body').inner_text()): vus.append(nom)
    for mode, selecteur in (('demonstration', 'data-demo'), ('presentation', 'data-pas')):
        aller(page, mode)
        for n in range(1, 17):
            page.locator(f'[{selecteur}="{n}"]').click()
            if membre.search(page.locator('body').evaluate('b => b.textContent')): vus.append((mode, n))
    page.keyboard.press('Escape')
    noter(s, 'aucun nom de membre : toutes les pages et les 16 etapes', not vus, vus)
    for theme in (0, 1):
        for nom in ('tableau', 'clients', 'sauvegardes', 'panne', 'recuperation', 'demonstration', 'commandes'):
            aller(page, nom)
            noter(s, f"page {nom} affichee ({'sombre' if page.locator('html.dark').count() else 'clair'})", page.locator('main h1').is_visible() and page.evaluate('document.documentElement.scrollWidth <= innerWidth'))
        page.get_by_role('button', name='Changer de thème').click()


# Mesures d'affichage dans la page : tout doit etre visible, sans coupure ni defilement.
MESURE = """() => {
  const depasse = x => Math.max(x.scrollWidth - x.clientWidth, x.scrollHeight - x.clientHeight), p = [];
  const code = document.querySelector('[data-presentation] [data-code]');
  if (depasse(code) > 1) p.push('commande coupee de ' + depasse(code) + ' px');
  const recu = [...code.children].map(l => l.innerText.replace(/\\n/g, '')).join('|'), voulu = [...code.children].map(l => l.dataset.ligne || ' ').join('|');
  if (recu.trim() !== voulu.trim()) p.push('texte different : ' + recu);
  if (parseFloat(getComputedStyle(code).fontSize) < 15.5) p.push('police trop petite ' + getComputedStyle(code).fontSize);
  const sortie = document.querySelector('[data-resultat-direct] [data-sortie]');
  if (sortie) {
    const pre = sortie.querySelector('pre'), b = sortie.querySelector('[data-agrandir]');
    if (pre.scrollWidth - pre.clientWidth > 1) p.push('sortie coupee');
    if (b && b.getBoundingClientRect().bottom > pre.getBoundingClientRect().top + 1) p.push('bouton Agrandir sur le resultat');
    if (pre.clientHeight < 60) p.push('sortie trop petite ' + pre.clientHeight);
  }
  if (document.documentElement.scrollHeight > innerHeight + 1) p.push('page qui defile');
  document.querySelectorAll('[data-presentation] main section').forEach(x => { if (depasse(x) > 2) p.push('cadre trop plein ' + depasse(x)) });
  return p }"""
TAILLES = ((1280, 720), (1366, 768), (1920, 1080))


def lancer_api(page, serie, cle):
    r = page.request.post(URL + '/api/operations/' + cle, headers={'X-RMAN': '1'}, data={'confirme': True})
    fin = time.time() + 200
    while r.ok and page.request.get(URL + '/api/etat').json()['travail']['statut'] == 'en cours' and time.time() < fin: time.sleep(0.5)
    t = page.request.get(URL + '/api/etat').json()['travail']
    noter(serie, 'operation ' + cle, r.ok and t['operation'] == cle and t['statut'] == 'réussie', r.text()[:200])
    return t


def serie_v21(page):
    """F. Finitions V2.1 : commandes entieres, resultats isoles par demonstration, erreur attendue, verification finale."""
    s = 'F-v2.1'
    if etat(page)['phase'] != 'absent': reinitialiser(page, s)
    demo = page.request.get(URL + '/api/catalogue').json()['demonstration']
    conseil = lambda: page.locator('[data-prochaine]').inner_text()
    aller(page, 'panne')
    for cle, attendu in (('creer_tablespace', 3), ('creer_utilisateur', 4), ('creer_table', 5), ('clients_1_2', 6), ('niveau0', 7), ('clients_3_4', 8), ('niveau1', 9), ('clients_5_6', 10)):
        lancer_api(page, s, cle)
        expect(page.locator('[data-prochaine]')).to_contain_text(f'Étape {attendu} :', timeout=15000)
    noter(s, 'recommandation mise a jour a chaque etape reelle', True)
    # avant la panne : rien de l'ancienne demonstration
    num = etat(page)['datafile']['num']; texte = page.locator('main').inner_text()
    noter(s, 'avant panne : aucun ancien resultat ni ancienne erreur', page.locator('[data-journal]').get_attribute('data-journal') == 'vide' and 'ORA-' not in texte, texte[-300:])
    noter(s, 'avant panne : numero du fichier actuel affiche', f'fichier n° {num}' in texte)
    aller(page, 'demonstration'); page.locator('[data-demo="10"]').click()
    noter(s, 'validation d une ancienne demonstration non reprise', page.locator('[data-demo="10"]').get_attribute('data-fait') == 'false' and page.locator('[data-resultat-direct] pre').count() == 0)
    # panne
    lancer_api(page, s, 'panne'); attendre(page, lambda e: e['phase'] == 'panne')
    aller(page, 'panne'); j = page.locator('[data-journal="panne"]').inner_text()
    noter(s, 'panne : erreurs du fichier actuel seulement', f'data file {num}' in j and all(f'data file {n} ' not in j and f'data file {n}:' not in j for n in range(num - 5, num)), num)
    aller(page, 'presentation')
    for n, debut in ((10, 'Recovery Manager'), (11, 'SQL*Plus'), (12, '# PANNE'), (13, 'SQL*Plus')):
        page.locator(f'[data-pas="{n}"]').click()
        noter(s, f'etape {n} : seulement sa partie de la simulation', page.locator('[data-resultat-direct] pre').inner_text().startswith(debut))
    d = page.locator('[data-resultat-direct]'); t = d.inner_text()
    noter(s, 'etape 13 : badge Erreur attendue confirmee, sans le mot reussie', 'Erreur attendue confirmée' in t and 'réussie' not in t)
    noter(s, 'etape 13 : erreurs reelles et leur sens', all(c in t for c in ('ORA-01157', 'ORA-01110', 'ORA-00376')) and page.locator('[data-sens] li').count() == 3)
    lancer_api(page, s, 'erreur'); page.wait_for_timeout(800)
    noter(s, 'etape 13 executee seule : meme badge', 'Erreur attendue confirmée' in d.inner_text() and 'réussie' not in d.inner_text())
    for cle in ('restore', 'recover', 'en_ligne'): lancer_api(page, s, cle)
    attendre(page, lambda e: e['verification'] and e['phase'] == 'normal'); page.wait_for_timeout(1500)
    # verification finale et affichage complet : 3 tailles, 2 themes, 16 etapes
    for theme in (0, 1):
        nom = 'sombre' if page.locator('html.dark').count() else 'clair'
        for w, h in TAILLES:
            page.set_viewport_size({'width': w, 'height': h}); page.wait_for_timeout(250); mauvais = []
            for n in range(1, 17):
                page.locator(f'[data-pas="{n}"]').click(); page.wait_for_timeout(120)
                mauvais += [(n, m) for m in page.evaluate(MESURE)]
            noter(s, f'presentation {nom} {w}x{h} : commandes et sorties entieres, bouton hors du resultat', not mauvais, mauvais)
            v = page.locator('[data-verification-finale]'); t = v.inner_text(); b = v.bounding_box()
            noter(s, f'etape 16 {nom} {w}x{h} : preuves visibles ensemble', all(m in t for m in ['ONLINE', '6 rows selected', 'no rows selected', '6 lignes identiques sur 6'] + SIX) and b['y'] + b['height'] <= h, t)
        page.get_by_role('button', name='Changer de thème').click()
    sortie = page.locator('[data-resultat-direct] pre').inner_text()
    noter(s, 'etape 16 : ces preuves viennent de la sortie reelle', all(m in sortie for m in ('ONLINE', '6 rows selected', 'no rows selected')), sortie)
    page.set_viewport_size({'width': 1600, 'height': 900})
    copies = []
    for n in range(1, 17):
        page.locator(f'[data-pas="{n}"]').click(); page.locator('[data-presentation] section').first.get_by_role('button', name='Copier').click(); page.wait_for_timeout(60)
        if page.evaluate('navigator.clipboard.readText()').replace('\r\n', '\n') != '\n'.join(demo[n - 1]['cmd']).replace('{JEUX}', ', '.join(str(j['cle']) for j in etat(page)['jeux'])): copies.append(n)
    noter(s, 'bouton Copier : commande exacte pour les 16 etapes', not copies, copies)
    noter(s, 'fin : la recommandation propose la reinitialisation', (aller(page, 'panne'), 'Réinitialiser le laboratoire' in conseil())[1])
    # reinitialisation tapee dans le terminal : la session change aussi
    avant = etat(page)['session']
    subprocess.run(['docker', 'exec', C, 'bash', '/labo/scripts/run.sh', 'reinitialiser'], capture_output=True)
    e = attendre(page, lambda e: e['phase'] == 'absent' and e['session'] > avant, 30)
    noter(s, 'reinitialisation au terminal : nouvelle session', e['session'] == avant + 1, (avant, e['session']))
    page.wait_for_timeout(1500); restes = []
    for nom in ('sauvegardes', 'panne', 'recuperation'):
        aller(page, nom)
        if page.locator('[data-journal]').get_attribute('data-journal') != 'vide' or page.locator('[data-succes]').count(): restes.append(nom)
    noter(s, 'apres reinitialisation : aucun ancien resultat presente comme actuel', not restes, restes)
    aller(page, 'commandes'); anciens = page.locator('[data-commande="panne"] [data-historique]').get_attribute('data-historique')
    noter(s, 'anciens resultats conserves dans l historique', int(anciens) >= 1, anciens)
    noter(s, 'commande panne : pas encore dans cette demonstration', 'pas encore dans cette démonstration' in page.locator('[data-commande="panne"] > summary').inner_text())
    noter(s, 'recommandation apres reinitialisation : etape 2', (aller(page, 'panne'), 'Étape 2 :' in conseil())[1])


def serie_v22(page):
    """G. V2.2 : validation sur preuve, comparaison actuelle separee du bilan, chronometre, etape 10 exacte."""
    s = 'G-v2.2'
    labo_ = lambda *f: subprocess.run(['docker', 'exec', C, 'bash', '/labo/scripts/run.sh', *f], capture_output=True, text=True, encoding='utf-8', errors='replace').stdout
    statuts = lambda e: ''.join({'validee': 'V', 'a_confirmer': '?', 'attente': '.'}[x['statut']] for x in e['etapes'])
    if etat(page)['phase'] != 'absent': reinitialiser(page, s)
    for cle in ('creer_tablespace', 'creer_utilisateur', 'creer_table', 'clients_1_2', 'niveau0', 'clients_3_4', 'niveau1', 'clients_5_6'): lancer_api(page, s, cle)
    e = attendre(page, lambda e: len(e['jeux']) == 2); anciennes = [j['cle'] for j in e['jeux']]
    rman('RESTORE TABLESPACE XEPDB1:TBS_RMAN VALIDATE;'); e = attendre(page, lambda e: statuts(e)[9] == '?')
    noter(s, 'etape 10 : RESTORE VALIDATE seul ne prouve que le niveau 0', f'niveau 0 (n° {anciennes[0]})' in e['etapes'][9]['raison'] and f'pas relu : niveau 1 (n° {anciennes[1]})' in e['etapes'][9]['raison'], e['etapes'][9])
    aller(page, 'demonstration'); page.locator('[data-demo="10"]').click(); expect(page.locator('[data-statut-etape]')).to_have_attribute('data-statut-etape', 'a_confirmer')
    noter(s, 'etape 10 : « A confirmer » et raison affichees', page.locator('[data-raison]').is_visible() and 'À confirmer' in page.locator('[data-statut-etape]').inner_text())
    noter(s, 'commande de l etape 10 : numeros reels de cette demonstration', f'VALIDATE BACKUPSET {anciennes[0]}, {anciennes[1]};' in page.locator('main').inner_text())
    t = lancer_api(page, s, 'valider'); e = etat(page); sortie = '\n'.join(t['lignes'])
    noter(s, 'etape 10 par le Web : DEMO_N0 et DEMO_N1 relus', statuts(e)[9] == 'V' and all('tag=' + x in sortie for x in ('DEMO_N0', 'DEMO_N1')))
    lancer_api(page, s, 'panne'); e = attendre(page, lambda e: statuts(e)[12] == 'V')
    noter(s, 'panne par le Web : etapes 10 a 13 prouvees', statuts(e)[9:13] == 'VVVV' and e['panne']['erreurs']['en_ligne']['lignes'][0].startswith('ORA-01157'), statuts(e))
    for cle in ('restore', 'recover', 'en_ligne'): lancer_api(page, s, cle)
    e = attendre(page, lambda e: e['verification']); h = lambda x: sum(int(v) * k for v, k in zip(x[11:].split(':'), (3600, 60, 1)))
    d = h(e['verification']['heure']) - h(e['panne']['observe']); aller(page, 'recuperation'); txt = page.locator('[data-succes]').inner_text()
    affiche = f'{d} s' if d < 60 else f'{d // 60} min {d % 60} s'
    noter(s, 'chronometre affiche : detection -> verification, sans marge', affiche in txt and 'depuis la détection' in txt, (affiche, txt[-200:]))
    # donnees modifiees apres la verification
    brute = e['verification']['heure']; heure = str(datetime.datetime.fromisoformat(brute) - datetime.timedelta(minutes=e.get('decalage') or 0))      # V3.1 : l'ecran montre l'heure du PC
    for nom, requete, attendu in (('nom change', "update rman_demo.clients set nom='Autre' where id=3;", '5 lignes identiques sur 6'), ('client supprime', 'delete from rman_demo.clients where id=6;', '4 lignes identiques sur 6')):
        sql(requete, 'commit;'); expect(page.locator('[data-modifie]')).to_contain_text(attendu, timeout=15000)
        noter(s, f'{nom} : avertissement et comparaison actuelle', page.locator('[data-succes]').count() == 0 and heure[11:] in page.locator('[data-modifie]').inner_text())
    r = page.request.post(URL + '/api/operations/verifier_donnees', headers={'X-RMAN': '1'}, data={}); fin = time.time() + 60
    while page.request.get(URL + '/api/etat').json()['travail']['statut'] == 'en cours' and time.time() < fin: time.sleep(0.5)
    t = page.request.get(URL + '/api/etat').json()['travail']; noter(s, 'Verifier l integrite : ancien succes non reutilise', t['statut'] == 'échec' and 'modifiées depuis la vérification' in t['lignes'][-1], t['lignes'][-1])
    aller(page, 'presentation'); page.locator('[data-pas="16"]').click(); c = page.locator('[data-conclusion]').inner_text()
    noter(s, 'etape 16 : donnees modifiees signalees', 'Données modifiées' in c and '4 lignes identiques sur 6' in c and '6 rows selected' not in page.locator('[data-verification-finale]').inner_text(), c)
    sql("update rman_demo.clients set nom='Yassine' where id=3;", "insert into rman_demo.clients values (6,'Nora','apres les sauvegardes');", 'commit;')
    aller(page, 'recuperation'); expect(page.locator('[data-succes]')).to_be_visible(timeout=15000); noter(s, 'donnees remises : le bilan redevient valable', etat(page)['verification']['heure'] == brute)
    # terminal : 4 clients, hors ligne puis en ligne sans rien perdre
    labo_('reinitialiser'); attendre(page, lambda e: e['phase'] == 'absent')
    labo_('10a_tablespace.sql', '10b_utilisateur.sql', '10c_table_clients.sql', '10d_clients_1_2.sql', '11_niveau0.rman', '12_clients_3_4.sql', '13_niveau1.rman')
    attendre(page, lambda e: len(e['clients'] or []) == 4 and len(e['jeux']) == 2)
    sql('alter tablespace tbs_rman offline normal;'); attendre(page, lambda e: e['phase'] == 'hors_ligne'); sql('alter tablespace tbs_rman online;'); e = attendre(page, lambda e: e['phase'] == 'normal'); time.sleep(3); e = etat(page)
    noter(s, 'OFFLINE puis ONLINE sans perte, 4 clients : aucune reussite', e['verification'] is None and e['panne'] is None and statuts(e)[10:] == '......', statuts(e))
    aller(page, 'recuperation'); noter(s, 'sans perte : aucun bilan affiche', page.locator('[data-succes], [data-modifie]').count() == 0)
    # preuve d'une ancienne demonstration refusee, puis etapes sautees : on peut continuer
    labo_('14_clients_5_6.sql'); rman('VALIDATE BACKUPSET %s;' % ', '.join(map(str, anciennes))); time.sleep(5); e = etat(page)
    noter(s, 'etape 10 : relire les jeux d une ancienne demonstration ne valide rien', statuts(e)[9] == '.' and e['prochaine'] == 10, (statuts(e), anciennes))
    labo_('20_hors_ligne.sql'); g12 = page.request.get(URL + '/api/catalogue').json()['demonstration'][11]['cmd'][0].split()
    r = subprocess.run(g12, capture_output=True, text=True); e = attendre(page, lambda e: e['phase'] == 'panne' and statuts(e)[12] == '?')
    noter(s, 'etape 12 manuelle : renommage affiche et prouve', '->' in r.stdout and statuts(e)[11] == 'V', r.stdout)
    noter(s, 'etapes 10 et 13 sans preuve : a confirmer', statuts(e)[9:13] == '?VV?' and e['prochaine'] == 13, statuts(e))
    aller(page, 'presentation'); page.locator('[data-pas="13"]').click(); d13 = page.locator('[data-resultat-direct]').inner_text()
    noter(s, 'etape 13 : seule la lecture refusee est annoncee', 'ORA-00376' in d13 and 'ORA-01157' not in d13.replace('(ORA-01157)', '') and 'Erreur attendue confirmée' not in d13, d13)
    labo_('30a_restore.rman', '30b_recover.rman'); attendre(page, lambda e: e['phase'] == 'recupere'); sql('alter tablespace tbs_rman online;')
    e = attendre(page, lambda e: e['verification']); noter(s, 'on peut continuer : recuperation prouvee, 10 et 13 restent a confirmer', statuts(e) == 'VVVVVVVVV?VV?VVV' and e['prochaine'] is None, statuts(e))
    aller(page, 'demonstration'); expect(page.locator('[data-progression]')).to_have_text('14 / 16')
    aller(page, 'panne'); noter(s, 'recommandation : etapes a confirmer citees', 'étape 10, 13 à confirmer' in page.locator('[data-prochaine]').inner_text())
    # l'ancienne copie .PANNE n'est jamais ecrasee par la commande du guide
    sql('alter tablespace tbs_rman offline normal;'); avant = etat(page)['fichiers']['inode_panne']; r = subprocess.run(g12, capture_output=True, text=True); time.sleep(3); f = etat(page)['fichiers']
    noter(s, 'commande manuelle : un ancien .PANNE n est pas ecrase', r.stdout.strip() == '' and f['dbf'] and f['inode_panne'] == avant, (r.stdout, f))
    e = etat(page); noter(s, 'nouvelle mise hors ligne : ancien succes range dans les bilans', e['verification'] is None and len(e['bilans']) == 1 and statuts(e)[13:] == '...', (statuts(e), e['bilans']))
    sql('alter tablespace tbs_rman online;'); attendre(page, lambda e: e['phase'] == 'normal')
    reinitialiser(page, s)


series = sys.argv[1:] or ['a', 'b', 'c', 'd', 'e', 'f', 'g']
CAP.mkdir(exist_ok=True)
with sync_playwright() as p:
    nav = p.chromium.launch(channel='msedge', headless=True)
    ctx = nav.new_context(viewport={'width': 1600, 'height': 900}, permissions=['clipboard-read', 'clipboard-write'])

    def filtrer(route):                 # simule l'absence d'Internet : tout ce qui n'est pas local est bloque
        if route.request.url.startswith((URL, 'data:')): route.continue_()
        else: externes.append(route.request.url); route.abort()
    ctx.route('**/*', filtrer)
    page = ctx.new_page(); page.set_default_timeout(60000)
    page.on('pageerror', lambda e: erreurs_js.append(str(e)))
    page.goto(URL); photo(page, '00_connexion', False)
    page.locator('input[type=password]').fill(MDP); page.get_by_role('button', name='Se connecter').click()
    expect(page.get_by_text('Synchronisé avec Oracle')).to_be_visible()
    # V3 : ces series testent le scenario pedagogique a six clients
    if page.request.get(URL + '/api/etat').json()['etat'].get('scenario') != 'six':
        assert page.request.post(URL + '/api/scenario', headers={'X-RMAN': '1'}, data={'scenario': 'six'}).ok
        attendre(page, lambda e: e.get('scenario') == 'six' and e.get('phase')); page.goto(URL + '/#tableau'); page.wait_for_timeout(1500)
    try:
        for k in series:
            {'a': serie_web, 'b': serie_terminal, 'c': serie_mixte, 'e': serie_v2, 'f': serie_v21, 'g': serie_v22}.get(k, lambda pg: serie_robustesse(pg, nav))(page)
        noter('-'.join(series), 'aucune ressource Internet demandee par l interface', not externes, externes)
        noter('-'.join(series), 'aucune erreur JavaScript', not erreurs_js, erreurs_js)
    except Exception as e:
        page.screenshot(path=str(CAP / '_echec.png'))
        print('ARRET :', type(e).__name__, str(e)[:900]); sys.exit(1)
    finally:
        nav.close()
print('SERIES TERMINEES :', series)
