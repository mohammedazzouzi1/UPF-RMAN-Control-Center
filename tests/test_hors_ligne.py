"""Fonctionnement sans reseau : le conteneur est deconnecte, le navigateur bloque toute adresse externe. Reconnecte toujours a la fin."""
import json, subprocess, sys, time
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

WEB = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(WEB / 'backend')); import labo
C, U = labo.CONTENEUR, 'http://127.0.0.1:' + labo.reglage('APP_PORT', '8323')
docker = lambda *a: subprocess.run(['docker', *a], capture_output=True, text=True)
reseaux = list(json.loads(docker('inspect', '-f', '{{json .NetworkSettings.Networks}}', C).stdout))
externes = []
for r in reseaux: docker('network', 'disconnect', r, C)
try:
    assert json.loads(docker('inspect', '-f', '{{json .NetworkSettings.Networks}}', C).stdout) == {}, 'conteneur encore connecte'
    with sync_playwright() as p:
        nav = p.chromium.launch(channel='msedge', headless=True); ctx = nav.new_context()
        def filtrer(route):
            if route.request.url.startswith((U, 'data:')): route.continue_()
            else: externes.append(route.request.url); route.abort()
        ctx.route('**/*', filtrer); pg = ctx.new_page(); pg.goto(U)
        pg.locator('input[type=password]').fill((WEB / 'data' / 'MOT_DE_PASSE_ADMIN.txt').read_text().strip())
        pg.get_by_role('button', name='Se connecter').click(); expect(pg.get_by_text('Synchronisé avec Oracle')).to_be_visible(timeout=30000)
        assert pg.request.post(U + '/api/scenario', headers={'X-RMAN': '1'}, data={'scenario': 'six'}).ok; time.sleep(4)
        for page in ('tableau', 'clients', 'sauvegardes', 'panne', 'recuperation', 'demonstration', 'commandes'):
            pg.goto(U + '/#' + page); expect(pg.locator('main h1')).to_be_visible(); pg.wait_for_timeout(300)
        r = pg.request.post(U + '/api/operations/controlfile', headers={'X-RMAN': '1'}, data={}); assert r.ok, r.text()
        while (t := pg.request.get(U + '/api/etat').json()['travail'])['statut'] == 'en cours': time.sleep(1)
        assert t['statut'] == 'réussie', t['lignes'][-5:]
        # mode Entreprise : boutique, montants en MAD et rapport PDF, toujours sans reseau
        h = {'X-RMAN': '1'}; assert pg.request.post(U + '/api/scenario', headers=h, data={'scenario': 'entreprise'}).ok
        while 'v3' not in pg.request.get(U + '/api/etat').json()['etat']: time.sleep(0.5)
        for page in ('boutique', 'reprise', 'demonstration', 'commandes'):
            pg.goto(U + '/#' + page); expect(pg.locator('main h1')).to_be_visible(); pg.wait_for_timeout(300)
        pg.goto(U + '/#boutique'); expect(pg.locator('[data-tuile="Montant net signé"]')).to_contain_text('MAD', timeout=20000)
        assert pg.request.get(U + '/api/v3/rapport.pdf').body().startswith(b'%PDF')
        nav.close()
    assert not externes, externes
    print('OK hors ligne : 7 pages pedagogiques, 4 pages Entreprise, montants en MAD, PDF, une sauvegarde RMAN, aucune requete externe')
finally:
    for r in reseaux: docker('network', 'connect', '--alias', 'oracle', r, C)
    print('reseau retabli :', list(json.loads(docker('inspect', '-f', '{{json .NetworkSettings.Networks}}', C).stdout)))
