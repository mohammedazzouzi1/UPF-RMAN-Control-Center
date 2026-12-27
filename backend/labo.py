"""Acces au laboratoire : uniquement le conteneur du laboratoire, avec des commandes fixes."""
import json, os, secrets, hashlib, subprocess, threading
from pathlib import Path

WEB = Path(__file__).resolve().parents[1]


def reglage(cle, defaut):
    """Lit un reglage : variable d'environnement, sinon fichier .env du projet."""
    if os.environ.get(cle):
        return os.environ[cle]
    env = WEB / '.env'
    if env.exists():
        for ligne in env.read_text(encoding='utf-8-sig').splitlines():
            k, _, v = ligne.partition('=')
            if k.strip() == cle and v.strip():
                return v.strip()
    return defaut


CONTENEUR = reglage('RMAN_CONTAINER', 'RMAN_G4_V3')   # seul conteneur que l'application a le droit de toucher
DATA = WEB / 'data'
CONFIG = DATA / 'config.json'
DBF = '/opt/oracle/oradata/XE/XEPDB1/tbs_rman01.dbf'
PANNE = '/opt/oracle/oradata/XE/XEPDB1/tbs_rman01.PANNE'
ALERTE = '/opt/oracle/diag/rdbms/xe/XE/trace/alert_XE.log'
SANS_FENETRE = getattr(subprocess, 'CREATE_NO_WINDOW', 0)


def docker(*args, entree=None, delai=60):
    try:
        r = subprocess.run(['docker', *args], input=entree, capture_output=True, text=True,
                           encoding='utf-8', errors='replace', timeout=delai, creationflags=SANS_FENETRE)
        return r.returncode, r.stdout + r.stderr
    except (subprocess.TimeoutExpired, OSError) as e:
        return 1, str(e)


def etat_conteneur():
    code, out = docker('inspect', '-f', '{{.State.Running}} {{if .State.Health}}{{.State.Health.Status}}{{end}}', CONTENEUR, delai=10)
    if code:
        absent = 'No such' in out
        return dict(present=False, actif=False, sante=None, message='Conteneur absent' if absent else 'Docker Desktop ne repond pas')
    m = out.split()
    return dict(present=True, actif=m[0] == 'true', sante=m[1] if len(m) > 1 else None, message=None)


def diffuser(args, entree, sortie, delai=900):
    """Lance une commande dans le conteneur et transmet chaque ligne reelle a la fonction sortie."""
    p = subprocess.Popen(['docker', 'exec', '-i', CONTENEUR, *args], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                         stderr=subprocess.STDOUT, text=True, encoding='utf-8', errors='replace', creationflags=SANS_FENETRE)
    garde = threading.Timer(delai, p.kill)
    garde.start()
    try:
        p.stdin.write(entree or '')
        p.stdin.close()
        for ligne in p.stdout:
            sortie(ligne.rstrip())
        return p.wait()
    finally:
        garde.cancel()


def sqlplus(lignes, sortie, tolerer=False):
    tete = ['connect / as sysdba', 'set linesize 140 pagesize 100 tab off trimspool on']
    if not tolerer:
        tete.append('whenever sqlerror exit failure')
    return diffuser(['sqlplus', '-S', '-L', '/nolog'], '\n'.join(tete + lignes + ['exit']) + '\n', sortie)


def rman(lignes, sortie):
    return diffuser(['rman', 'target', '/'], '\n'.join(lignes + ['exit']) + '\n', sortie)


def hacher(mdp, sel):
    return hashlib.pbkdf2_hmac('sha256', mdp.encode(), bytes.fromhex(sel), 200_000).hex()


def installer():
    """Cree le mot de passe administrateur de l'interface au premier lancement. Aucun compte Oracle n'est ajoute."""
    DATA.mkdir(exist_ok=True)
    cfg = json.loads(CONFIG.read_text()) if CONFIG.exists() else {}
    if 'admin_hash' not in cfg:
        mdp = secrets.token_urlsafe(9)
        cfg['sel'] = secrets.token_hex(16)
        cfg['admin_hash'] = hacher(mdp, cfg['sel'])
        (DATA / 'MOT_DE_PASSE_ADMIN.txt').write_text(mdp + '\n', encoding='utf-8')
        CONFIG.write_text(json.dumps(cfg))


if __name__ == '__main__':
    installer()
    print('Configuration prete.')
