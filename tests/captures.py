"""Deroule le vrai scenario et capture les etats reels. Usage : python tests/captures.py [dossier]"""
import sys, time
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

WEB = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(WEB / 'backend')); import labo
U = 'http://127.0.0.1:' + labo.reglage('APP_PORT', '8323')
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else WEB / 'captures' / 'v2.2'
PAGES = [('tableau', 'Tableau_de_bord'), ('clients', 'Clients'), ('sauvegardes', 'Sauvegardes'), ('panne', 'Simulation_de_panne'),
         ('recuperation', 'Recuperation'), ('demonstration', 'Mode_apprentissage'), ('commandes', 'Commandes_et_journaux')]
TROIS = ((1920, 1080), (1366, 768), (1280, 720))
erreurs = []


def session(nav, theme, w=1600, h=900):
    ctx = nav.new_context(viewport={'width': w, 'height': h})
    ctx.add_init_script(f"localStorage.setItem('theme','{theme}')")
    pg = ctx.new_page(); pg.set_default_timeout(60000)
    pg.on('pageerror', lambda e: erreurs.append(str(e)))
    pg.goto(U)
    pg.locator('input[type=password]').fill((WEB / 'data' / 'MOT_DE_PASSE_ADMIN.txt').read_text().strip())
    pg.get_by_role('button', name='Se connecter').click()
    expect(pg.get_by_text('Synchronisé avec Oracle')).to_be_visible()
    return pg


def op(pg, cle):
    r = pg.request.post(f'{U}/api/operations/{cle}', headers={'X-RMAN': '1'}, data={'confirme': True})
    assert r.ok, (cle, r.text())
    while pg.request.get(U + '/api/etat').json()['travail']['statut'] == 'en cours':
        time.sleep(1)
    t = pg.request.get(U + '/api/etat').json()['travail']
    assert t['statut'] == 'réussie', (cle, t['lignes'][-8:])
    time.sleep(2.5)
    print('  op', cle, t['duree'], flush=True)


def photo(pg, chemin, largeur=1600, hauteur=900, entiere=True):
    f = OUT / (chemin + '.png'); f.parent.mkdir(parents=True, exist_ok=True)
    pg.set_viewport_size({'width': largeur, 'height': hauteur}); pg.wait_for_timeout(500)
    if entiere:
        h = pg.evaluate('document.documentElement.scrollHeight')
        pg.set_viewport_size({'width': largeur, 'height': max(hauteur, h)})
    pg.evaluate('window.scrollTo(0, 0)'); pg.wait_for_timeout(700)
    pg.screenshot(path=str(f))
    pg.set_viewport_size({'width': largeur, 'height': hauteur})


def aller(pg, nom):
    pg.goto(U + '/#' + nom); pg.wait_for_timeout(700)


def presentation(pg, prefixe, etape, vue='etape', tailles=((1920, 1080),)):
    aller(pg, 'presentation')
    pg.locator(f'[data-pas="{etape}"]').click(); pg.locator(f'[data-vue="{vue}"]').click()
    for w, h in tailles:
        photo(pg, f'{prefixe}_{w}x{h}', w, h, entiere=False)
    pg.set_viewport_size({'width': 1600, 'height': 900})


with sync_playwright() as p:
    nav = p.chromium.launch(channel='msedge', headless=True)
    c, s = session(nav, 'clair'), session(nav, 'sombre')
    # Etapes sautees : « A confirmer » (etat reel, sans relecture des sauvegardes ni remise en ligne)
    op(c, 'reinitialiser')
    for cle in ['creer_tablespace', 'creer_utilisateur', 'creer_table', 'clients_1_2', 'niveau0', 'clients_3_4', 'niveau1', 'clients_5_6', 'hors_ligne', 'renommer']:
        op(c, cle)
    presentation(c, 'PRESENTATION/etape10_a_confirmer', 10, tailles=TROIS[1:2])
    presentation(c, 'PRESENTATION/etape13_a_confirmer', 13, tailles=TROIS[1:2])
    aller(s, 'demonstration'); s.locator('[data-demo="13"]').click(); photo(s, 'ETATS/0_etapes_a_confirmer_sombre')
    op(c, 'reinitialiser')
    for cle in ['verifier', 'creer_tablespace', 'creer_utilisateur', 'creer_table', 'clients_1_2', 'niveau0', 'clients_3_4', 'niveau1', 'clients_5_6', 'valider']:
        op(c, cle)
    for pg, t in ((c, 'clair'), (s, 'sombre')):
        aller(pg, 'panne'); photo(pg, f'ETATS/1_avant_panne_simulation_{t}')
        aller(pg, 'tableau'); photo(pg, f'ETATS/1_avant_panne_tableau_{t}')
    presentation(c, 'PRESENTATION/etape04_creer_table', 4, tailles=TROIS[1:2])
    presentation(c, 'PRESENTATION/etape06_niveau0', 6, tailles=TROIS)
    presentation(s, 'PRESENTATION/etape06_niveau0_sombre', 6, tailles=TROIS[2:])
    presentation(c, 'PRESENTATION/etape09_clients_5_6', 9, tailles=TROIS[2:])
    op(c, 'panne')
    for pg, t in ((c, 'clair'), (s, 'sombre')):
        aller(pg, 'panne'); photo(pg, f'ETATS/2_pendant_panne_simulation_{t}')
        aller(pg, 'clients'); photo(pg, f'ETATS/2_pendant_panne_clients_{t}')
    presentation(c, 'PRESENTATION/etape10_validation', 10, tailles=TROIS)
    presentation(c, 'PRESENTATION/etape12_panne_docker', 12, tailles=TROIS[2:])
    presentation(c, 'PRESENTATION/etape13_erreur_attendue', 13, tailles=TROIS)
    presentation(s, 'PRESENTATION/etape13_erreur_attendue_sombre', 13, tailles=TROIS[1:2])
    presentation(s, 'PRESENTATION/schema_pendant_panne', 13, 'schema')
    op(c, 'restore')
    aller(c, 'recuperation'); photo(c, 'ETATS/3_apres_restore_recuperation_clair')
    op(c, 'recover'); op(c, 'en_ligne'); op(c, 'verifier_donnees')
    for pg, t in ((c, 'clair'), (s, 'sombre')):
        aller(pg, 'recuperation'); photo(pg, f'ETATS/4_apres_restauration_{t}')
        aller(pg, 'recuperation')
        pg.locator('[data-comparaison]').screenshot(path=str(OUT / 'ETATS' / f'5_comparaison_finale_{t}.png'))
    presentation(c, 'PRESENTATION/etape16_verification', 16, tailles=TROIS)
    presentation(s, 'PRESENTATION/etape16_verification_sombre', 16, tailles=TROIS[:1])
    presentation(c, 'PRESENTATION/bilan_clients', 16, 'clients', tailles=((1920, 1080), (1366, 768)))
    r = c.request.put(U + '/api/clients/3', headers={'X-RMAN': '1'}, data={'id': 3, 'nom': 'Modifie', 'etape': 'avant niveau 1'}); assert r.ok, r.text(); time.sleep(3)
    for pg, t in ((c, 'clair'), (s, 'sombre')):
        aller(pg, 'recuperation'); photo(pg, f'ETATS/6_donnees_modifiees_apres_verification_{t}')
    r = c.request.put(U + '/api/clients/3', headers={'X-RMAN': '1'}, data={'id': 3, 'nom': 'Yassine', 'etape': 'avant niveau 1'}); assert r.ok, r.text(); time.sleep(3)
    for pg, dossier in ((c, 'MODE_CLAIR'), (s, 'MODE_SOMBRE')):
        for i, (cle, nom) in enumerate(PAGES, 1):
            aller(pg, cle)
            if cle == 'commandes':
                pg.locator('[data-commande="restore"] > summary').click()
            photo(pg, f'{dossier}/{i:02d}_{nom}')
    nav.close()
print('erreurs JS', erreurs)
