import { createRoot } from 'react-dom/client'
import { Component, useCallback, useEffect, useMemo, useRef, useState, type ReactNode } from 'react'
import { ShoppingBag, BookOpenCheck, Database, HardDriveDownload, History, LayoutDashboard, LogOut, MonitorPlay, Moon, Sun, SquareTerminal, TriangleAlert, Users } from 'lucide-react'
import './index.css'
import { api, ErreurApi } from './api'
import type { Catalogue, Flux, Scenario, Travail } from './types'
import { Commande, Contexte, Modale } from './ui'
import { avecJeux, reglerDecalage } from './outils'
import { reglerTaux } from './v3'
import { DirectContexte, type Direct } from './direct'
import Tableau from './pages/Tableau'
import Clients from './pages/Clients'
import Sauvegardes from './pages/Sauvegardes'
import Panne from './pages/Panne'
import Recuperation from './pages/Recuperation'
import Demonstration from './pages/Demonstration'
import Commandes from './pages/Commandes'
import Presentation from './pages/Presentation'
import Boutique from './pages/Boutique'
import Reprise from './pages/Reprise'

const pagesV3 = [
  ['boutique', 'Boutique', ShoppingBag, Boutique], ['reprise', 'Reprise après incident', History, Reprise],
  ['demonstration', 'Mode apprentissage', BookOpenCheck, Demonstration], ['commandes', 'Commandes et journaux', SquareTerminal, Commandes],
] as const
const pagesSix = [
  ['tableau', 'Tableau de bord', LayoutDashboard, Tableau], ['clients', 'Clients', Users, Clients], ['sauvegardes', 'Sauvegardes', HardDriveDownload, Sauvegardes],
  ['panne', 'Simulation de panne', TriangleAlert, Panne], ['recuperation', 'Récupération', History, Recuperation],
  ['demonstration', 'Mode apprentissage', BookOpenCheck, Demonstration], ['commandes', 'Commandes et journaux', SquareTerminal, Commandes],
] as const

function Connexion({ entrer }: { entrer: () => void }) {
  const [mdp, setMdp] = useState(''), [erreur, setErreur] = useState('')
  return <div className="flex min-h-screen items-center justify-center p-4"><form className="carte w-full max-w-sm space-y-4" onSubmit={e => { e.preventDefault(); api('/api/connexion', 'POST', { mot_de_passe: mdp }).then(entrer).catch(x => setErreur(x.message)) }}>
    <Marque /><label className="block text-sm font-semibold">Mot de passe administrateur<input type="password" autoFocus className="champ mt-1" value={mdp} onChange={e => setMdp(e.target.value)} /></label>
    {erreur && <p className="text-sm text-oracle">{erreur}</p>}<button className="btn-rouge w-full">Se connecter</button>
    <p className="text-xs text-zinc-500">Le mot de passe est dans le fichier data/MOT_DE_PASSE_ADMIN.txt du projet, sur ce PC.</p></form></div>
}
const Marque = () => <div className="flex items-center gap-3"><span className="rounded-lg bg-oracle p-2 text-white"><Database size={22} /></span>
  <div><div className="font-bold leading-tight">RMAN Control Center</div><div className="text-xs text-zinc-500">Oracle Backup &amp; Recovery</div></div></div>

function App() {
  const [auth, setAuth] = useState<boolean | null>(null)
  const [brut, setCatalogue] = useState<Catalogue | null>(null)
  const [flux, setBrut] = useState<Flux | null>(null)
  const setFlux = useCallback((f: Flux | null) => { reglerDecalage(f?.etat.decalage); setBrut(f) }, [])
  const [coupe, setCoupe] = useState(false)
  const [direct, setDirect] = useState<Direct>({ ok: false })
  const cles = (flux?.etat.jeux?.map(j => j.cle).join(', ') ?? '') + '/' + (flux?.etat.v3?.sequences.map(s => s.sequence).join(',') ?? '')
  const catalogue = useMemo(() => brut && {             // les commandes affichées et copiées portent les numéros réels de cette démonstration
    ...brut, operations: brut.operations.map(o => ({ ...o, commandes: o.commandes.map(c => avecJeux(c, flux?.etat ?? {})) })),
    demonstration: brut.demonstration.map(d => ({ ...d, cmd: d.cmd.map(c => avecJeux(c, flux?.etat ?? {})) })), entreprise: brut.entreprise.map(d => ({ ...d, cmd: d.cmd.map(c => avecJeux(c, flux?.etat ?? {})) })),
  }, [brut, cles])
  const [page, setPage] = useState(location.hash.slice(1) || 'accueil')
  const [sombre, setSombre] = useState(localStorage.getItem('theme') === 'sombre')
  const [manuel, setManuel] = useState(localStorage.getItem('mode') === 'manuel')
  const [journal, setJournal] = useState<Travail[]>([])
  const retour = useRef('accueil')
  const presentation = page === 'presentation'
  const [aConfirmer, setAConfirmer] = useState<string | null>(null)
  const [message, setMessage] = useState('')

  const verifier = useCallback(() => api<Catalogue>('/api/catalogue').then(c => { reglerTaux(c.taux); setCatalogue(c); setAuth(true) })
    .catch((e: ErreurApi) => { if (e.code === 401) setAuth(false); else setTimeout(verifier, 2000) }), [])
  useEffect(() => { verifier() }, [verifier])
  useEffect(() => {
    if (!auth) return
    const s = new EventSource('/api/flux')
    s.onmessage = m => { setFlux(JSON.parse(m.data)); setCoupe(false) }
    s.addEventListener('direct', m => { const d = JSON.parse((m as MessageEvent).data) as Direct; reglerDecalage(d.decalage); setDirect(d); setCoupe(false) })
    s.onerror = () => { setCoupe(true); api('/api/etat').catch((e: ErreurApi) => e.code === 401 && setAuth(false)) }
    return () => s.close()
  }, [auth])
  useEffect(() => { const f = () => setPage(location.hash.slice(1) || 'accueil'); addEventListener('hashchange', f); return () => removeEventListener('hashchange', f) }, [])
  useEffect(() => { document.documentElement.classList.toggle('dark', sombre); localStorage.setItem('theme', sombre ? 'sombre' : 'clair') }, [sombre])
  useEffect(() => { document.documentElement.classList.toggle('presentation', presentation); if (!presentation) retour.current = page }, [presentation, page])
  useEffect(() => {                                   // relecture régulière : heure d'actualisation à jour même sans changement
    if (!auth) return
    const t = setInterval(() => api<Flux>('/api/etat').then(setFlux).catch(() => {}), 4000)
    return () => clearInterval(t)
  }, [auth])
  useEffect(() => { if (auth) api<Travail[]>('/api/journal').then(setJournal).catch(() => {}) }, [auth, flux?.travail?.id, flux?.travail?.statut])
  useEffect(() => { if (!message) return; const t = setTimeout(() => setMessage(''), 6000); return () => clearTimeout(t) }, [message])

  const executer = (cle: string, confirme: boolean) => api(`/api/operations/${cle}`, 'POST', { confirme }).catch(e => setMessage(e.message))
  const lancer = (cle: string) => catalogue!.operations.find(o => o.id === cle)!.confirmation ? setAConfirmer(cle) : executer(cle, false)
  const presenter = () => { location.hash = 'presentation'; document.documentElement.requestFullscreen().catch(() => {}) }
  const quitter = useCallback(() => { location.hash = retour.current; if (document.fullscreenElement) document.exitFullscreen().catch(() => {}) }, [])

  if (auth === false) return <Connexion entrer={verifier} />
  if (!catalogue || !flux) return <div className="flex min-h-screen items-center justify-center text-zinc-500">{coupe ? 'Serveur injoignable, nouvelle tentative…' : 'Lecture de l’état réel…'}</div>
  const scenario = flux.etat.scenario ?? 'entreprise', pages = scenario === 'entreprise' ? pagesV3 : pagesSix
  const actuelle = (pages.find(p => p[0] === page) ?? pages[0])[0]
  const changer = (s: Scenario) => s !== scenario && api('/api/scenario', 'POST', { scenario: s }).then(() => { location.hash = 'accueil' }).catch(x => setMessage(x.message))
  const Page = (pages.find(p => p[0] === page) ?? pages[0])[3]
  const op = aConfirmer ? catalogue.operations.find(o => o.id === aConfirmer)! : null
  return <Contexte.Provider value={{ ...flux, catalogue, manuel, journal, lancer, signaler: setMessage }}>
    {presentation ? <DirectContexte.Provider value={{ direct, coupe }}><Presentation sortir={quitter} sombre={sombre} basculerTheme={() => setSombre(!sombre)} /></DirectContexte.Provider> : <div className="flex min-h-screen">
      <aside className="sticky top-0 flex h-screen w-60 shrink-0 flex-col border-r border-zinc-200 bg-white p-3 dark:border-zinc-800 dark:bg-[#19181b]">
        <div className="mb-5 px-1"><Marque /></div>
        <div className="mb-4 grid grid-cols-2 gap-1 rounded-xl bg-zinc-100 p-1 text-xs font-semibold dark:bg-zinc-800" role="group" aria-label="Scénario">{([['entreprise', 'Entreprise'], ['six', 'Pédagogique']] as const).map(([k, nom]) => <button key={k} data-scenario={k} aria-pressed={scenario === k} title={k === 'six' ? 'Scénario à six clients' : 'Boutique en ligne, ventes réelles'} className={`rounded-lg px-2 py-1.5 transition ${scenario === k ? 'bg-white shadow dark:bg-zinc-600' : 'doux hover:text-oracle'}`} onClick={() => changer(k)}>{nom}</button>)}</div>
        <nav className="space-y-1">{pages.map(([k, nom, Icone]) => <a key={k} href={'#' + k} className={`flex items-center gap-3 rounded-lg px-3 py-2.5 text-[0.93rem] font-semibold transition ${actuelle === k ? 'bg-oracle text-white' : 'hover:bg-zinc-100 dark:hover:bg-zinc-800'}`}><Icone size={17} />{nom}</a>)}</nav>
        <div className="mt-auto px-2 text-xs text-zinc-500">Atelier 1 · Groupe 4 — UPF</div>
      </aside>
      <div className="min-w-0 flex-1">
        <div className="sticky top-0 z-30 flex flex-wrap items-center justify-end gap-2 border-b border-zinc-200 bg-[#f4f5f7]/90 px-6 py-2 backdrop-blur dark:border-zinc-800 dark:bg-[#131316]/90">
          <span className="mr-auto flex items-center gap-2 text-sm"><span className={`h-2.5 w-2.5 rounded-full ${coupe ? 'bg-oracle' : flux.etat.base && !flux.etat.erreur ? 'bg-emerald-500' : 'bg-amber-500'}`} />
            {coupe ? 'Connexion au serveur interrompue : affichage figé' : flux.etat.base && !flux.etat.erreur ? 'Synchronisé avec Oracle' : flux.etat.erreur}</span>
          <div className="flex rounded-lg border border-zinc-300 p-0.5 text-xs font-semibold dark:border-zinc-700">{[false, true].map(m => <button key={String(m)} data-mode={m ? 'manuel' : 'interface'} className={`rounded-md px-3 py-1 ${manuel === m ? 'bg-anthracite text-white dark:bg-zinc-600' : ''}`} onClick={() => { setManuel(m); localStorage.setItem('mode', m ? 'manuel' : 'interface') }}>{m ? 'Mode manuel' : 'Mode interface'}</button>)}</div>
          <button className="btn !p-2" onClick={() => setSombre(!sombre)} aria-label="Changer de thème">{sombre ? <Sun size={16} /> : <Moon size={16} />}</button>
          <button className="btn-rouge !py-1.5" onClick={presenter} aria-label="Mode présentation" aria-pressed="false"><MonitorPlay size={16} />Présentation</button>
          <button className="btn !p-2" onClick={() => api('/api/deconnexion', 'POST').then(() => { setAuth(false); setFlux(null) })} aria-label="Se déconnecter"><LogOut size={16} /></button>
        </div>
        <main className="apparition mx-auto max-w-[96rem] p-6" key={page}><Page /></main>
      </div>
    </div>}
    {message && <div className="apparition fixed bottom-5 right-5 z-50 max-w-md rounded-lg bg-anthracite px-4 py-3 text-sm text-white shadow-lg" role="alert">{message}</div>}
    {op && <Modale titre={'Confirmer : ' + op.titre} valider="Confirmer" danger onFermer={() => setAConfirmer(null)} onValider={() => { executer(op.id, true); setAConfirmer(null) }}>
      <p className="mb-3 text-sm">{op.role} Cible : conteneur {catalogue.conteneur} uniquement.</p><Commande outil={op.outil} lignes={op.commandes} /></Modale>}
  </Contexte.Provider>
}

/** Filet de sécurité : une erreur d'affichage ne laisse jamais un écran vide. L'état est relu dans Oracle, rien n'est inventé. */
class Secours extends Component<{ children: ReactNode }, { erreur: boolean }> {
  state = { erreur: false }
  static getDerivedStateFromError() { return { erreur: true } }
  componentDidCatch(x: unknown) { reportError(x); setTimeout(() => this.setState({ erreur: false }), 1500) }
  render() { return this.state.erreur ? <div className="flex min-h-screen items-center justify-center text-lg text-zinc-500" role="alert" data-secours>Affichage interrompu. Nouvelle lecture de l’état réel…</div> : this.props.children }
}
createRoot(document.getElementById('root')!).render(<Secours><App /></Secours>)
