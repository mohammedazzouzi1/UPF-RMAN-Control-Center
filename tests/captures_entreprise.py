"""Captures des vrais etats du mode Entreprise, avec de vraies commandes.  python tests/captures_entreprise.py"""
import re, sys, time
from pathlib import Path
F = Path(__file__).with_name('test_entreprise.py')
exec(F.read_text(encoding='utf-8').split("choix = sys.argv[1:]")[0], globals())
OUT = WEB / 'screenshots' / 'entreprise'; OUT.mkdir(parents=True, exist_ok=True)
noter = lambda s, nom, ok, detail='': None if ok else sys.exit('ECHEC %s %s' % (nom, detail))


def ouvrir(nav, theme):
    x = nav.new_context(viewport={'width': 1600, 'height': 900}); x.add_init_script(f"localStorage.setItem('theme','{theme}')"); pg = x.new_page(); pg.set_default_timeout(60000)
    pg.goto(URL); pg.locator('input[type=password]').fill(MDP); pg.get_by_role('button', name='Se connecter').click(); expect(pg.get_by_text('Synchronisé avec Oracle')).to_be_visible(); return pg


def photo(pg, nom, taille=(1600, 900), entiere=True):
    pg.set_viewport_size(dict(width=taille[0], height=taille[1])); pg.wait_for_timeout(400)
    if entiere: pg.set_viewport_size(dict(width=taille[0], height=max(taille[1], pg.evaluate('document.documentElement.scrollHeight'))))
    pg.wait_for_timeout(700); assert not MEMBRES.search(pg.locator('body').inner_text()), 'nom de membre'; pg.screenshot(path=str(OUT / (nom + '.png'))); pg.set_viewport_size(dict(width=1600, height=900))


def pres(pg, n, nom, vue='1', tailles=((1280, 720),)):
    aller(pg, 'presentation'); pg.locator(f'[data-pas="{n}"]').click(); pg.keyboard.press(vue)
    for t in tailles: photo(pg, f'pres_{nom}_{t[0]}x{t[1]}', t, False)


TROIS = ((1280, 720), (1366, 768), (1920, 1080))
with sync_playwright() as p:
    nav = p.chromium.launch(channel='msedge', headless=True); c, s = ouvrir(nav, 'clair'), ouvrir(nav, 'sombre'); k = ''
    if etat(c)['scenario'] != 'entreprise': post(c, '/api/scenario', {'scenario': 'entreprise'}); attendre(c, lambda e: e.get('v3'))
    nouvelle(c, k)
    for op in OPS[:5]: lancer(c, k, op)
    pres(c, 4, 'etape04_niveau1'); pres(c, 5, 'etape05_dernieres_ventes'); aller(c, 'boutique'); c.locator('[data-temoin]').click(); expect(c.locator('[data-facture]')).to_be_visible(); photo(c, '01_boutique_clair')
    aller(s, 'boutique'); photo(s, '01_boutique_sombre')
    for op in OPS[5:7]: lancer(c, k, op)
    pres(c, 7, 'etape07_relecture', tailles=TROIS); aller(c, 'reprise'); photo(c, '04_avant_panne_reprise_clair')
    lancer(c, k, 'hors_ligne'); lancer(c, k, 'panne'); attendre(c, lambda e: statuts(e)[9] == '?'); pres(c, 10, 'etape10_a_confirmer'); lancer(c, k, 'erreur'); pres(c, 10, 'etape10_erreur_attendue', tailles=TROIS)
    aller(c, 'boutique'); photo(c, '05_panne_boutique_clair'); aller(s, 'boutique'); photo(s, '05_panne_boutique_sombre'); aller(s, 'reprise'); photo(s, '05_panne_reprise_sombre'); pres(s, 10, 'panne_avant_apres_sombre', '2', TROIS[1:2])
    for op in OPS[10:12]: lancer(c, k, op)
    pres(c, 12, 'etape12_recover', tailles=TROIS[:1])
    for op in OPS[12:]: lancer(c, k, op)
    pres(c, 14, 'etape14_comparaison', tailles=TROIS); pres(c, 14, 'avant_apres', '2', TROIS); pres(c, 14, 'facture_et_bilan', '3', TROIS[:1]); pres(s, 14, 'avant_apres_sombre', '2', TROIS[2:])
    for pg, t in ((c, 'clair'), (s, 'sombre')):
        aller(pg, 'reprise'); photo(pg, '02_reprise_' + t); aller(pg, 'demonstration'); photo(pg, '03_mode_apprentissage_' + t); aller(pg, 'commandes'); pg.locator('[data-commande="v3_recover"] > summary').click(); photo(pg, '06_commandes_' + t)
    (WEB / 'docs' / 'exemples').mkdir(exist_ok=True); (WEB / 'docs' / 'exemples' / 'rapport_reprise.pdf').write_bytes(pdf(c)[0]); print(len(list(OUT.glob('*.png'))), 'captures'); nav.close()
