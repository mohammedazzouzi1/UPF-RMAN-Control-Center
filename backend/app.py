"""Serveur local de RMAN Control Center (ecoute uniquement sur 127.0.0.1)."""
import asyncio, json, secrets, time
from contextlib import asynccontextmanager
from pathlib import Path

import uvicorn
from fastapi import Depends, FastAPI, HTTPException, Request, Response
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

import devise
import direct
import entreprise
import labo
from demo import guide_v3
import operations as ops
import rapport_pdf
import surveillance as sur

PORT = int(labo.reglage('APP_PORT', '8323'))
S = sur.Surveillance()
X = ops.Executeur(S)
D = X.direct = direct.Direct(S, X)
SESSIONS: dict[str, float] = {}
ECHECS: list[float] = []


@asynccontextmanager
async def cycle(_):
    S.demarrer()
    D.demarrer()
    yield


app = FastAPI(lifespan=cycle, docs_url=None, redoc_url=None, openapi_url=None)


@app.middleware('http')
async def proteger(req: Request, suite):
    if req.headers.get('host') not in (f'127.0.0.1:{PORT}', f'localhost:{PORT}'):
        return JSONResponse({'detail': 'Accès local uniquement'}, 403)
    if req.method not in ('GET', 'HEAD') and req.headers.get('x-rman') != '1':
        return JSONResponse({'detail': 'Requête refusée'}, 403)
    r = await suite(req)
    r.headers['Content-Security-Policy'] = "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:"
    r.headers['X-Frame-Options'] = 'DENY'
    return r


def connecte(req: Request):
    if SESSIONS.get(req.cookies.get('rman_session', ''), 0) < time.time():
        raise HTTPException(401, 'Connexion requise')


class Connexion(BaseModel):
    mot_de_passe: str = Field(max_length=200)


@app.post('/api/connexion')
def connexion(c: Connexion, rep: Response):
    ECHECS[:] = [t for t in ECHECS if t > time.time() - 60]
    if len(ECHECS) >= 6:
        raise HTTPException(429, 'Trop d’essais, attendez une minute')
    cfg = json.loads(labo.CONFIG.read_text())
    if not secrets.compare_digest(labo.hacher(c.mot_de_passe, cfg['sel']), cfg['admin_hash']):
        ECHECS.append(time.time())
        raise HTTPException(401, 'Mot de passe incorrect')
    jeton = secrets.token_urlsafe(32)
    SESSIONS[jeton] = time.time() + 12 * 3600
    rep.set_cookie('rman_session', jeton, httponly=True, samesite='strict', max_age=12 * 3600)
    return {'ok': True}


@app.post('/api/deconnexion')
def deconnexion(req: Request, rep: Response):
    SESSIONS.pop(req.cookies.get('rman_session', ''), None)
    rep.delete_cookie('rman_session')
    return {'ok': True}


def charger_demo():
    """Reprend les 16 etapes du guide deja teste (docs/guide.py), sans le modifier."""
    source = (labo.WEB / 'backend' / 'demo' / 'guide.py').read_text(encoding='utf-8')
    source = source.replace("C = 'RMAN_GROUPE_4'", 'C = %r' % labo.CONTENEUR)
    espace = {'__file__': str(labo.WEB / 'backend' / 'demo' / 'guide.py')}
    exec(compile(source.split('def lancer(x):')[0], 'guide.py', 'exec'), espace)
    cles = ['verifier', 'creer_tablespace', 'creer_utilisateur', 'creer_table', 'clients_1_2', 'niveau0', 'clients_3_4', 'niveau1',
            'clients_5_6', 'valider', 'hors_ligne', 'renommer', 'erreur', 'restore', 'recover', 'en_ligne']
    ref = json.loads((labo.WEB / 'backend' / 'demo' / 'sorties_manuelles.json').read_text(encoding='utf-8'))
    reels, notes = ref['sorties'], ref.get('notes', {})
    # « qui » reste dans la documentation : aucun nom de membre n'est envoye a l'interface.
    return [dict({k: v for k, v in x.items() if k != 'qui'}, numero=i + 1, operation=cles[i], resultat_reference=reels[i], note_reference=notes.get(str(i + 1))) for i, x in enumerate(espace['S'])]


DEMO = charger_demo()
DEMO_V3 = guide_v3.etapes(labo.CONTENEUR)


def instantane():
    e = S.etat
    courant = X.travail
    return dict(etat=e, travail=courant and dict(courant, lignes=courant['lignes'][-400:]),
                empechements={k: ops.empechement(k, e) or D.bloque() for k in ops.OPS})


@app.get('/api/catalogue', dependencies=[Depends(connecte)])
def catalogue():
    return dict(operations=list(ops.OPS.values()), demonstration=DEMO, entreprise=DEMO_V3, taux=devise.TAUX, conteneur=labo.CONTENEUR)


@app.get('/api/etat', dependencies=[Depends(connecte)])
def etat():
    return instantane()


@app.get('/api/direct', dependencies=[Depends(connecte)])
def en_direct():
    return D.etat


@app.get('/api/journal', dependencies=[Depends(connecte)])
def journal():
    return X.journal


@app.get('/api/flux', dependencies=[Depends(connecte)])
async def flux(req: Request):
    async def generer():
        vu, battement, vu_direct = -1, 0.0, -1
        while not await req.is_disconnected():
            if S.version != vu:
                vu = S.version
                yield 'data: %s\n\n' % json.dumps(instantane(), ensure_ascii=False)
            elif time.time() - battement > 10:
                battement = time.time()
                yield ': ok\n\n'
            if D.version != vu_direct:                       # releve de la sonde, environ une fois par seconde
                vu_direct = D.version
                yield 'event: direct\ndata: %s\n\n' % json.dumps(D.etat, ensure_ascii=False)
            await asyncio.sleep(0.2)
    return StreamingResponse(generer(), media_type='text/event-stream', headers={'Cache-Control': 'no-store'})


class Lancement(BaseModel):
    confirme: bool = False


@app.post('/api/operations/{cle}', dependencies=[Depends(connecte)])
def lancer(cle: str, corps: Lancement):
    if cle not in ops.OPS:
        raise HTTPException(404, 'Opération inconnue')
    if ops.OPS[cle]['confirmation'] and not corps.confirme:
        raise HTTPException(400, 'Confirmation obligatoire')
    try:
        return X.lancer(cle)
    except PermissionError as e:
        raise HTTPException(409, str(e))


@app.post('/api/conteneur/demarrer', dependencies=[Depends(connecte)])
def demarrer_conteneur():
    code, out = labo.docker('start', labo.CONTENEUR, delai=120)
    if code:
        raise HTTPException(503, out.strip())
    S.reveil.set()
    return {'ok': True}


class Choix(BaseModel):
    scenario: str = Field(max_length=20)


@app.post('/api/scenario', dependencies=[Depends(connecte)])
def scenario(c: Choix):
    if X.travail and X.travail['statut'] == 'en cours':
        raise HTTPException(409, 'Une opération est en cours : attendez la fin.')
    try:
        S.changer(c.scenario)
    except PermissionError as e:
        raise HTTPException(409, str(e))
    return {'ok': True}


@app.get('/api/v3/factures/{numero}', dependencies=[Depends(connecte)])
def lire_facture(numero: str):
    if S.etat.get('scenario') != 'entreprise' or S.etat.get('phase') != 'normal':
        raise HTTPException(409, 'Ventes indisponibles : le tablespace n’est pas en ligne.')
    f = entreprise.facture(S.pdb, numero.strip().upper())
    if not f:
        raise HTTPException(404, 'Facture introuvable : numéro à 6 chiffres, précédé de C pour une annulation.')
    return f


@app.get('/api/v3/rapport.pdf', dependencies=[Depends(connecte)])
def telecharger_rapport():
    e = S.etat
    if e.get('scenario') != 'entreprise' or not e.get('v3'):
        raise HTTPException(409, 'Le rapport appartient au mode Entreprise.')
    return Response(rapport_pdf.rapport(e), media_type='application/pdf', headers={'Content-Disposition': 'attachment; filename="rapport_reprise_session_%s.pdf"' % ((e['v3']['session'] or {}).get('id', 0))})


class Client(BaseModel):
    id: int = Field(ge=1, le=999999)
    nom: str = Field(min_length=1, max_length=30)
    etape: str = Field(min_length=1, max_length=30)


def texte(v):
    """Valeur saisie transmise en hexadecimal : aucune injection SQL ou SQL*Plus possible."""
    return "utl_i18n.raw_to_char(hextoraw('%s'),'AL32UTF8')" % v.encode('utf-8').hex()


def ecrire(sql):
    if S.etat.get('scenario') != 'six':
        raise HTTPException(409, 'Action refusée : elle appartient au scénario pédagogique.')
    if S.etat.get('phase') != 'normal' or not S.etat.get('table_clients'):
        raise HTTPException(409, 'La table CLIENTS n’est pas accessible actuellement')
    sortie = []
    code = labo.sqlplus(['alter session set container=XEPDB1;', 'begin',
                         "  %s;" % sql, "  if sql%rowcount = 0 then raise_application_error(-20404,'absent'); end if;",
                         '  commit;', 'end;', '/'], sortie.append)
    S.reveil.set()
    erreur = next((l for l in sortie if l.startswith(('ORA-', 'SP2-'))), None)
    if erreur and 'ORA-00001' in erreur:
        raise HTTPException(409, 'Cet identifiant existe déjà')
    if erreur and 'ORA-20404' in erreur:
        raise HTTPException(404, 'Client introuvable')
    if code or erreur:
        raise HTTPException(409, erreur or 'Écriture impossible')
    return {'ok': True}


@app.post('/api/clients', dependencies=[Depends(connecte)])
def ajouter(c: Client):
    return ecrire('insert into rman_demo.clients values (%d, %s, %s)' % (c.id, texte(c.nom), texte(c.etape)))


@app.put('/api/clients/{ident}', dependencies=[Depends(connecte)])
def modifier(ident: int, c: Client):
    return ecrire('update rman_demo.clients set nom=%s, etape=%s where id=%d' % (texte(c.nom), texte(c.etape), ident))


@app.delete('/api/clients/{ident}', dependencies=[Depends(connecte)])
def supprimer(ident: int):
    return ecrire('delete from rman_demo.clients where id=%d' % ident)


DIST = labo.WEB / 'frontend' / 'dist'
if DIST.exists():
    app.mount('/assets', StaticFiles(directory=DIST / 'assets'), name='assets')

    @app.get('/{chemin:path}')
    def page(chemin: str):
        return FileResponse(DIST / 'index.html')


if __name__ == '__main__':
    labo.installer()
    uvicorn.run(app, host='127.0.0.1', port=PORT, log_level='warning')
