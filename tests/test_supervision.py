"""Supervision V3.1 : vraie base, vraies fenetres SQL*Plus / RMAN / PowerShell, vrai navigateur.  python tests/test_supervision.py terminal|web|mixte|demarrage"""
import os, sys, threading
from pathlib import Path
F = Path(__file__).with_name('test_entreprise.py')
exec(F.read_text(encoding='utf-8').split("choix = sys.argv[1:]")[0], globals())
os.chdir(WEB); RES = WEB / 'tests' / 'resultats_supervision.jsonl'; CAP = WEB / 'screenshots' / 'supervision'; CAP.mkdir(parents=True, exist_ok=True)
esp = {'__file__': str(WEB / 'tests' / 'test_terminaux.py')}
exec((WEB / 'tests' / 'test_terminaux.py').read_text(encoding='utf-8').split('journal = []')[0], esp); Terminal = esp['Terminal']

# Temoin place dans la page : releve toutes les 100 ms ce que le public voit vraiment.
TEMOIN_JS = """() => { if (window.__t) return; const t = window.__t = { fautes: [], etats: [], cours: [], direct: [] }, ajoute = (l, x) => { if (x && l[l.length - 1] !== x) l.push(x) }
  setInterval(() => { const T = document.querySelector('[data-tableau-direct]'); if (!T) return; const k = T.dataset.technique, d = document.querySelectorAll('[data-c="direct"]'), ouvert = ['accessibles', 'verifiee', 'absent'].includes(k)
    ajoute(t.etats, k); ajoute(t.direct, document.querySelector('[data-rang="lignes"] [data-c="direct"]')?.textContent.replace(/\\s/g, '') ?? 'hors ligne')
    const o = document.querySelector('[data-operation="en_cours"]'); if (o) ajoute(t.cours, o.querySelector('b').textContent + (o.querySelector('[data-progression="mesuree"]') ? ' (mesure Oracle)' : ''))
    if (!ouvert && d.length) t.fautes.push('valeur en direct alors que ' + k); if (k !== 'verifiee' && T.dataset.lotC === 'récupéré et vérifié') t.fautes.push('lot C vert avant la preuve')
    if (document.querySelector('[data-difference]') && !document.querySelector('[data-evenement^="comparaison"]')) t.fautes.push('difference avant la comparaison'); if (/animation pédagogique|0 perte/i.test(document.body.innerText) && k !== 'verifiee') t.fautes.push('texte interdit') }, 100) }"""
CELLULE = "k => { const f = c => document.querySelector(`[data-rang=\"${k}\"] [data-c=\"${c}\"]`)?.textContent.replace(/[\\s\\u202f\\u00a0]/g, '') ?? null; return Object.fromEntries(['avant', 'n0', 'n1', 'lotc', 'direct', 'apres'].map(c => [c, f(c)])) }"
tableau = lambda pg: {k: pg.evaluate(CELLULE, k) for k in ('lignes', 'factures', 'clients', 'produits', 'net', 'temoin')}
tech = lambda pg: pg.locator('[data-tableau-direct]').get_attribute('data-technique')
cles = lambda pg: pg.evaluate("() => [...document.querySelectorAll('[data-evenement]')].map(x => x.dataset.evenement).filter(k => k !== 'en_cours')")
delais = []


def superviser(pg, taille=(1920, 1080)):
    pg.set_viewport_size(dict(width=taille[0], height=taille[1])); aller(pg, 'presentation'); pg.keyboard.press('2'); pg.wait_for_selector('[data-supervision]'); pg.evaluate(TEMOIN_JS)


def voir(pg, s, nom, js, arg=None, delai=12):
    """Attend que la PAGE montre le fait, sans aucun clic ni actualisation. Le retard est mesure depuis la fin de la commande."""
    t0 = time.time()
    try: pg.wait_for_function(js, arg=arg, timeout=delai * 1000, polling=50)
    except Exception: noter(s, nom, False, (tech(pg), cles(pg)[:4], tableau(pg)['lignes']))
    r = time.time() - t0; delais.append(r); noter(s, nom, True); return r


EVT = "k => !!document.querySelector(`[data-evenement^=\"${k}\"]`)"
TECH = "k => document.querySelector('[data-tableau-direct]').dataset.technique === k"
VAL = "([k, c, v]) => (document.querySelector(`[data-rang=\"${k}\"] [data-c=\"${c}\"]`)?.textContent ?? '').replace(/[\\s\\u202f\\u00a0]/g, '') === v"
photo = lambda pg, nom: (pg.wait_for_timeout(700), pg.screenshot(path=str(CAP / (nom + '.png'))))
ps = lambda cmd: subprocess.run(['powershell', '-NoProfile', '-Command', cmd], capture_output=True, text=True, encoding='utf-8', errors='replace')


def pendant(pg, action, nom=None, attente=25):
    """Lance une commande dans son terminal ; pendant ce temps, capture la page si l'operation est vue en cours."""
    err = []
    def f():
        try: action()
        except BaseException as e: err.append(e)
    th = threading.Thread(target=f); th.start(); vu = False
    while th.is_alive():
        if not vu and pg.locator('[data-operation="en_cours"]').count():
            vu = True
            if nom: pg.screenshot(path=str(CAP / (nom + '.png')))
        pg.wait_for_timeout(120)
    if err: raise err[0]
    return vu


def serie_terminal(pg):
    s = 'SUP-terminal'; noter(s, 'nouvelle session par PowerShell', ps(f'docker exec {C} bash /labo/scripts/v3/nouvelle_session.sh').returncode == 0); superviser(pg)
    voir(pg, s, 'session neuve vue toute seule', "() => document.querySelectorAll('[data-evenement]').length === 1 && document.querySelector('[data-rang=lignes] [data-c=n0]').textContent === '—'")
    noter(s, 'lot A en direct', tableau(pg)['lignes']['direct'] == '431673'); photo(pg, '01_lot_A')
    q = Terminal(f'cmd /c ""{WEB / "OUVRIR_SQLPLUS.bat"}""'); q.attendre('SQL>'); m = Terminal(f'cmd /c ""{WEB / "OUVRIR_RMAN.bat"}""'); m.attendre('RMAN>')
    q.taper('SELECT name, log_mode, open_mode FROM v$database;', 'ARCHIVELOG')
    pendant(pg, lambda: m.taper("BACKUP INCREMENTAL LEVEL 0 TABLESPACE XEPDB1:TBS_VENTES TAG 'V3_N0';", 'Finished Control File'), '02a_niveau0_en_cours')
    voir(pg, s, 'niveau 0 : evenement', EVT, 'n0:'); voir(pg, s, 'niveau 0 : vraies statistiques enregistrees', VAL, ['lignes', 'n0', '431673']); photo(pg, '02_niveau0')
    pendant(pg, lambda: q.taper('@/labo/scripts/v3/lot_B.sql', '84711 lignes'), '03a_lot_B_en_cours'); voir(pg, s, 'lot B : 516 384 en direct', VAL, ['lignes', 'direct', '516384']); photo(pg, '03_lot_B')
    pendant(pg, lambda: m.taper("BACKUP INCREMENTAL LEVEL 1 TABLESPACE XEPDB1:TBS_VENTES TAG 'V3_N1';", 'Finished Control File'), '04a_niveau1_en_cours')
    voir(pg, s, 'niveau 1 : vraies statistiques enregistrees', VAL, ['lignes', 'n1', '516384']); photo(pg, '04_niveau1')
    q.taper('@/labo/scripts/v3/lot_C.sql', '25525 lignes'); voir(pg, s, 'lot C : 25 525 lignes hors sauvegarde', VAL, ['lignes', 'lotc', '+25525']); t = tableau(pg)
    noter(s, 'facture temoin : absente des deux sauvegardes', t['temoin']['n0'] == t['temoin']['n1'] == 'absente' and t['temoin']['lotc'] == '15lignes3282,76MAD', t['temoin']); photo(pg, '05_lot_C')
    q.taper('@/labo/scripts/v3/facture_temoin.sql', '3282.76'); q.taper('ALTER SYSTEM ARCHIVE LOG CURRENT;', 'System altered'); voir(pg, s, 'journal archive, vrai numero', EVT, 'archive:'); e = attendre(pg, lambda e: statuts(e)[4] == 'V')
    seq = [x['sequence'] for x in e['v3']['sequences']]; noter(s, 'sequence = v$archived_log', str(max(seq)) == sql('select max(sequence#) from v$archived_log;'), seq); photo(pg, '06_archivage')
    pendant(pg, lambda: ps(f'docker exec {C} bash /labo/scripts/v3/figer_reference.sh'), '07a_reference_en_cours'); voir(pg, s, 'reference figee', VAL, ['lignes', 'avant', '541909'])
    jeux = ', '.join(str(j['cle']) for j in e['v3']['jeux']); m.taper(f'VALIDATE BACKUPSET {jeux};', 'Finished validate'); m.taper(f'RESTORE ARCHIVELOG FROM SEQUENCE {min(seq)} UNTIL SEQUENCE {max(seq)} VALIDATE;', 'Finished restore')
    voir(pg, s, 'sauvegardes et journaux relus', "() => ['Niveau 0, contrôle', 'Niveau 1, contrôle', 'Journal du lot C'].every(x => /relu/.test(document.querySelector(`[data-ligne=\"${x}\"] dd`).textContent) && !/pas/.test(document.querySelector(`[data-ligne=\"${x}\"] dd`).textContent))"); photo(pg, '07_reference_et_validation')
    q.taper('@/labo/scripts/v3/hors_ligne.sql', 'OFFLINE'); voir(pg, s, 'tablespace hors ligne', TECH, 'hors_ligne'); photo(pg, '08_hors_ligne')
    ps(f'docker exec {C} bash /labo/scripts/v3/panne.sh'); voir(pg, s, 'fichier absent', TECH, 'fichier_absent'); noter(s, 'lot C indisponible, historique conserve', pg.locator('[data-tableau-direct]').get_attribute('data-lot-c') == 'indisponible' and tableau(pg)['lignes']['n1'] == '516384'); photo(pg, '09_panne')
    q.taper('ALTER SESSION SET CONTAINER = XEPDB1;', 'Session altered'); q.taper('ALTER TABLESPACE tbs_ventes ONLINE;', 'ORA-01157'); q.taper('SELECT COUNT(*) FROM boutique.lignes;', 'ORA-00376'); q.taper('ALTER SESSION SET CONTAINER = CDB$ROOT;', 'Session altered')
    voir(pg, s, 'vraies erreurs ORA', "() => /ORA-01157/.test(document.querySelector('[data-codes-ora]')?.textContent ?? '') && !!document.querySelector('[data-evenement=ora_en_ligne]')"); photo(pg, '10_erreurs_ORA')
    c1 = pg.locator('[data-chrono]').inner_text(); pg.wait_for_timeout(2300); noter(s, 'chronometre en direct', pg.locator('[data-chrono]').inner_text() > c1)
    vu = pendant(pg, lambda: m.taper('RESTORE TABLESPACE XEPDB1:TBS_VENTES;', 'Finished restore'), '11a_restore_en_cours'); noter(s, 'RESTORE vu pendant son execution', vu)
    voir(pg, s, 'fichier restaure', TECH, 'restaure'); noter(s, 'apres RESTORE : ventes toujours indisponibles', tableau(pg)['lignes']['direct'] is None and pg.locator('[data-tableau-direct]').get_attribute('data-lot-c') == 'reste à récupérer'); photo(pg, '11_restore')
    pendant(pg, lambda: m.taper('RECOVER TABLESPACE XEPDB1:TBS_VENTES;', 'Finished recover'), '12a_recover_en_cours'); voir(pg, s, 'en attente de remise ONLINE', TECH, 'attente_online')
    voir(pg, s, 'niveau 1 puis journaux, d apres le journal d alerte', "() => !!document.querySelector('[data-evenement=recover_n1]') && !!document.querySelector('[data-evenement=recover_redo]')"); photo(pg, '12_recover')
    q.taper('ALTER SESSION SET CONTAINER = XEPDB1;', 'Session altered'); q.taper('ALTER TABLESPACE tbs_ventes ONLINE;', 'Tablespace altered'); voir(pg, s, 'ventes de nouveau lisibles', VAL, ['lignes', 'direct', '541909']); voir(pg, s, 'facture 581587 relue', EVT, 'temoin')
    noter(s, 'en ligne : aucune difference annoncee', pg.locator('[data-difference]').count() == 0 and pg.locator('[data-tableau-direct]').get_attribute('data-lot-c') == 'relu, à comparer'); photo(pg, '13_en_ligne')
    vu = pendant(pg, lambda: ps(f'docker exec {C} bash /labo/scripts/v3/comparer.sh'), '14a_comparaison_en_cours'); noter(s, 'comparaison vue pendant son execution', vu); voir(pg, s, 'integrite verifiee', TECH, 'verifiee')
    pg.wait_for_selector('[data-comparaison="finie"]'); photo(pg, '14_comparaison_cinq_tables'); pg.locator('[data-onglet="etats"]').click(); photo(pg, '15_bilan_final')
    q.taper('EXIT', 'Disconnected'); q.envoyer('\r'); m.taper('EXIT', 'Recovery Manager complete'); m.envoyer('\r'); final(pg, s, 'terminal')


def final(pg, s, origine=None):
    t = tableau(pg); L = t['lignes']
    noter(s, 'etats intermediaires toujours visibles', [L[k] for k in ('avant', 'n0', 'n1', 'lotc', 'direct', 'apres')] == ['541909', '431673', '516384', '+25525', '541909', '541909'], L)
    att = lambda *l: sql(f"select {l[0]} from boutique.{l[1]}{(' where ' + l[2]) if len(l) > 2 else ''};").strip()
    vrai = dict(factures=[att('count(*)', 'factures'), att('count(*)', 'factures', "lot='A'"), att('count(*)', 'factures', "lot<>'C'")], clients=[att('count(*)', 'clients'), att('count(*)', 'clients', "lot='A'"), att('count(*)', 'clients', "lot<>'C'")], produits=[att('count(*)', 'produits'), att('count(*)', 'produits', "lot='A'"), att('count(*)', 'produits', "lot<>'C'")])
    noter(s, 'factures, clients, produits : exactement les comptes d Oracle', all([t[k]['avant'], t[k]['n0'], t[k]['n1']] == v for k, v in vrai.items()), (t, vrai))
    n = [sql(f"select to_char(sum(l.montant),'FM999999990.000') from boutique.lignes l join boutique.factures f on f.numero=l.numero where f.lot in ({x});").strip() for x in ("'A','B','C'", "'A'", "'A','B'", "'C'")]
    noter(s, 'montants en MAD exacts pour chaque etat', [t['net'][k].lstrip('+') for k in ('avant', 'n0', 'n1', 'lotc')] == [re.sub(r'\s|MAD', '', devise.mad(x)) for x in n], (t['net'], [devise.mad(x) for x in n]))
    noter(s, 'difference finale : six zeros', pg.locator('[data-difference="0"]').count() == 6); d = api(pg, '/api/direct')
    noter(s, 'releves pris par lecture historique d Oracle', all(x['methode'].startswith('AS OF SCN') for x in d['etats'].values()) and len(d['etats']) == 2, d['etats'])
    if origine: noter(s, 'origine des operations : ' + origine, {x['origine'] for x in d['evenements'] if x['type'] in ('lot', 'backup', 'restore', 'recover', 'en_ligne', 'panne', 'comparer')} == {origine}, [(x['cle'], x['origine']) for x in d['evenements']])
    f = pg.evaluate('() => window.__t'); noter(s, 'aucune fausse information vue pendant toute la serie', not f['fautes'], f['fautes'][:5])
    ordre = ['hors_ligne', 'fichier_absent', 'restauration', 'a_confirmer', 'restaure', 'recuperation', 'attente_online']; vus = [ordre.index(x) for x in f['etats'] if x in ordre]
    noter(s, 'etats de la recuperation toujours dans le bon ordre, sans retour en arriere', vus == sorted(vus), f['etats'])
    if f['etats']: print('   etats vus :', ' > '.join(f['etats'])); print('   en direct :', ' > '.join(f['direct'])); print('   en cours  :', ' > '.join(f['cours']))
    print('   retard d affichage : moyen %.1f s, maximum %.1f s ; sonde %d ms' % (sum(delais) / len(delais), max(delais), d['ms']) if delais else '')


def serie_web(pg):
    s = 'SUP-web'; nouvelle(pg, s); superviser(pg, (1366, 768)); suite = {2: ['n0:'], 3: ['lot_B'], 4: ['n1:'], 5: ['lot_C', 'archive:'], 6: ['reference'], 7: ['lu:', 'lu_journal:'], 8: ['hors_ligne'], 9: ['panne'], 10: ['ora_en_ligne'], 11: ['restore'], 12: ['recover_n1', 'recover_redo', 'recover'], 13: ['en_ligne', 'temoin'], 14: ['comparaison']}
    for n, op in enumerate(OPS, 1):
        pg.keyboard.press('1'); pg.locator(f'[data-pas="{n}"]').click(); b = pg.get_by_role('button', name='Exécuter cette étape'); expect(b).to_be_enabled(timeout=30000); b.click()
        if pg.locator('[data-valider]').count(): pg.locator('[data-valider]').click()
        pg.keyboard.press('2'); pg.wait_for_selector('[data-supervision]'); time.sleep(0.4); t = finir(pg); noter(s, f'etape {n} : {op}', t['operation'] == 'v3_' + op and t['statut'] == 'réussie', t['lignes'][-4:])
        for k in suite.get(n, []): voir(pg, s, f'   supervision : {k}', EVT, k)
        if n < 14: pg.wait_for_function("n => document.querySelector('[data-etape-courante]').textContent === String(n)", arg=n + 1, timeout=15000)
    voir(pg, s, 'integrite verifiee', TECH, 'verifiee'); pg.wait_for_timeout(500); final(pg, s, 'interface')


def serie_mixte(pg):
    s = 'SUP-mixte'; nouvelle(pg, s); superviser(pg, (1280, 720)); noter(s, 'niveau 0 au terminal', term('niveau0.rman')[0] == 0); voir(pg, s, 'niveau 0 vu', VAL, ['lignes', 'n0', '431673']); lancer(pg, s, 'lot_b'); noter(s, 'niveau 1 au terminal', term('niveau1.rman')[0] == 0); voir(pg, s, 'niveau 1 vu', VAL, ['lignes', 'n1', '516384'])
    noter(s, 'lot C au terminal', term('lot_C.sql')[0] == 0 and term('archiver.sql')[0] == 0); lancer(pg, s, 'reference'); noter(s, 'validation au terminal', term('valider.sh')[0] == 0); attendre(pg, lambda e: statuts(e)[6] == 'V')
    d = api(pg, '/api/direct'); o = {x['type'] + x.get('lot', ''): x['origine'] for x in d['evenements']}; noter(s, 'origines melangees correctes', (o['lotB'], o['lotC'], o['reference'], o['backup']) == ('interface', 'terminal', 'interface', 'terminal'), o)
    lancer(pg, s, 'hors_ligne'); noter(s, 'perte au terminal', term('panne.sh')[0] == 0); voir(pg, s, 'fichier absent', TECH, 'fichier_absent'); lancer(pg, s, 'erreur')
    avant = set(cles(pg)); pg.reload(); pg.wait_for_selector('[data-synchro]', timeout=20000) if pg.locator('[data-supervision]').count() else superviser(pg, (1280, 720)); pg.keyboard.press('2'); pg.wait_for_selector('[data-supervision]'); pg.evaluate(TEMOIN_JS); pg.wait_for_function('n => document.querySelectorAll("[data-evenement]:not([data-evenement=en_cours])").length >= n', arg=len(avant), timeout=15000)
    noter(s, 'navigateur actualise pendant la panne : meme journal, memes valeurs historiques', set(cles(pg)) >= avant and tableau(pg)['lignes']['n1'] == '516384' and tech(pg) == 'fichier_absent', (avant, cles(pg)))
    th = threading.Thread(target=term, args=('restore.rman',)); th.start(); refus = None
    while th.is_alive() and not refus:
        r = post(pg, '/api/operations/v3_recover', {'confirme': True}); j = r.json().get('detail', '') if not r.ok else 'ACCEPTE'; refus = j if ('terminal' in j or 'ACCEPTE' == j) else None; time.sleep(0.2)
    th.join(); noter(s, 'RESTORE en cours au terminal : bouton refuse', refus and refus != 'ACCEPTE', refus); voir(pg, s, 'fichier restaure', TECH, 'restaure'); obs = etat(pg)['v3']['panne']['observe']; avant = set(cles(pg)); rel = api(pg, '/api/direct')['etats']
    pw = ['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File']; subprocess.run(pw + [str(WEB / 'STOP_RMAN.ps1'), '-GarderBase'], capture_output=True); voir(pg, s, 'serveur arrete : page signalee comme interrompue', "() => document.querySelector('[data-synchro]').dataset.synchro === 'coupee'"); photo(pg, '16_serveur_arrete')
    noter(s, 'RECOVER au terminal pendant l arret du serveur', term('recover.rman')[0] == 0); subprocess.run(pw + [str(WEB / 'START_RMAN.ps1'), '-SansNavigateur'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=200)
    pg.goto(URL); pg.locator('input[type=password]').fill(MDP); pg.get_by_role('button', name='Se connecter').click(); pg.wait_for_selector('aside'); superviser(pg, (1280, 720)); voir(pg, s, 'serveur relance : RECOVER fait pendant l arret est retrouve', EVT, 'recover_redo')
    d = api(pg, '/api/direct'); noter(s, 'serveur relance : journal, releves et debut de panne conserves', set(cles(pg)) >= avant and d['etats'] == rel and etat(pg)['v3']['panne']['observe'] == obs and tech(pg) == 'attente_online', (avant - set(cles(pg)), tech(pg)))
    lancer(pg, s, 'en_ligne'); voir(pg, s, 'ventes lisibles', VAL, ['lignes', 'direct', '541909']); noter(s, 'comparaison au terminal', term('comparer.sh')[0] == 0); voir(pg, s, 'integrite verifiee', TECH, 'verifiee'); pg.wait_for_timeout(500); final(pg, s)
    sql("update boutique.lignes set description='MODIFIE' where ligne_id=541910;", 'commit;'); voir(pg, s, 'donnee modifiee apres coup : le vert disparait', TECH, 'accessibles', 30); code, _ = term('comparer.sh'); voir(pg, s, 'vraie difference affichee en rouge', "() => !!document.querySelector('[data-difference=\"1\"]')"); photo(pg, '17_difference_detectee')
    sql("update boutique.lignes set description='BAKING SET 9 PIECE RETROSPOT ' where ligne_id=541910;", 'commit;'); noter(s, 'valeur d origine remise', term('comparer.sh')[0] == 0); voir(pg, s, 'integrite de nouveau verifiee', TECH, 'verifiee', 30)


def serie_demarrage(pg):
    """Serveur relance, page ouverte tout de suite, avant la premiere lecture d'Oracle. La page ne doit jamais etre vide (defaut trouve le 28/12/2026)."""
    s = 'SUP-demarrage'; pw = ['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File']; attendu = etat(pg).get('prochaine') or 14
    for touche, sel in (('2', '[data-supervision]'), ('1', '[data-etape-courante]'), ('3', '[data-presentation]')):
        subprocess.run(pw + [str(WEB / 'STOP_RMAN.ps1'), '-GarderBase'], capture_output=True); q = subprocess.Popen(pw + [str(WEB / 'START_RMAN.ps1'), '-SansNavigateur'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); fin = time.time() + 60
        while time.time() < fin:
            try: pg.goto(URL, timeout=2000); break
            except Exception: time.sleep(0.15)
        pg.locator('input[type=password]').fill(MDP); pg.get_by_role('button', name='Se connecter').click(); pg.wait_for_selector('aside'); pg.goto(URL + '/#presentation'); pg.wait_for_timeout(100); pg.keyboard.press(touche); vide = 0
        for _ in range(60): vide += pg.evaluate("() => +(!document.getElementById('root').children.length || !!document.querySelector('[data-secours]'))"); pg.wait_for_timeout(100)
        noter(s, f'vue {touche} ouverte pendant le demarrage : jamais vide', not vide and pg.locator(sel).count() and not js, (vide, js)); pg.wait_for_function('n => document.querySelector("[data-etape-courante]").textContent === String(n)', arg=attendu, timeout=20000); noter(s, f'vue {touche} : bonne etape apres la premiere lecture', True); q.wait()


choix = sys.argv[1:] or ['terminal', 'web', 'mixte', 'demarrage']
with sync_playwright() as p:
    nav = p.chromium.launch(channel='msedge', headless=True); ctx = nav.new_context(viewport={'width': 1920, 'height': 1080}); pg = ctx.new_page(); pg.set_default_timeout(60000); pg.on('pageerror', lambda e: js.append(str(e)))
    pg.goto(URL); pg.locator('input[type=password]').fill(MDP); pg.get_by_role('button', name='Se connecter').click(); expect(pg.get_by_text('Synchronisé avec Oracle')).to_be_visible()
    try:
        for k in choix: t0 = time.time(); dict(terminal=serie_terminal, web=serie_web, mixte=serie_mixte, demarrage=serie_demarrage)[k](pg); print('   duree : %d s' % (time.time() - t0))
        noter('-'.join(choix), 'aucune erreur JavaScript', not js, js)
    except BaseException as x:
        (WEB / 'captures').mkdir(exist_ok=True); pg.screenshot(path=str(WEB / 'captures' / '_echec.png')); print('ARRET :', type(x).__name__, str(x)[:900]); sys.exit(1)
    finally: nav.close()
print('SERIES TERMINEES :', choix)
