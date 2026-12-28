import { useEffect, useState } from 'react'
import { GitCompare, Receipt, Check, ChevronLeft, ChevronRight, Database, LogOut, MonitorPlay, Moon, Network, Sun, Target, Users, Goal } from 'lucide-react'
import { Badge, BadgeEtape, BoutonOp, useApp } from '../ui'
import { Code, Copier } from '../code'
import { etapeValide, groupeDe, statutEtape } from '../outils'
import ResultatDirect from '../Resultat'
import Architecture from '../Architecture'
import Fichier from '../Fichier'
import Bilan, { bilan } from '../Bilan'
import { Chronologie } from './Recuperation'
import { FicheFacture } from './Boutique'
import { BilanV3 } from '../AvantApres'
import Supervision from '../Supervision'

const vues = [['etape', 'Étape', MonitorPlay], ['schema', 'Schéma', Network], ['clients', 'Clients', Users]] as const
const vuesV3 = [['etape', 'Étape', MonitorPlay], ['comparaison', 'Avant / après', GitCompare], ['bilan', 'Facture et bilan', Receipt]] as const

export default function Presentation({ sortir, sombre, basculerTheme }: { sortir: () => void; sombre: boolean; basculerTheme: () => void }) {
  const { etat: e, catalogue, manuel } = useApp()
  const v3 = (e.scenario ?? 'entreprise') === 'entreprise', demo = v3 ? catalogue.entreprise : catalogue.demonstration, onglets = v3 ? vuesV3 : vues
  const faits = demo.map(x => etapeValide(x.numero, e))
  const premier = () => (e.prochaine ?? demo.length) - 1
  const [choisie, setI] = useState(premier)
  const i = Math.min(choisie, demo.length - 1)        // la liste passe de 16 à 14 étapes si le mode arrive après l'ouverture
  const [vue, setVue] = useState<string>('etape')
  const x = demo[i]
  const aller = (k: number) => setI(Math.min(demo.length - 1, Math.max(0, k)))

  useEffect(() => {
    const f = (k: KeyboardEvent) => {
      if (document.querySelector('[role=dialog]') || (k.target as HTMLElement).tagName === 'INPUT') return
      if (k.key === 'ArrowRight' || k.key === 'PageDown') { k.preventDefault(); setI(v => Math.min(demo.length - 1, v + 1)) }
      else if (k.key === 'ArrowLeft' || k.key === 'PageUp') { k.preventDefault(); setI(v => Math.max(0, v - 1)) }
      else if (k.key === 'Home') setI(0)
      else if (k.key === 'End') setI(demo.length - 1)
      else if (k.key === '1' || k.key === '2' || k.key === '3') setVue(onglets[Number(k.key) - 1][0])
      else if (k.key === 'Escape') sortir()
    }
    addEventListener('keydown', f); return () => removeEventListener('keydown', f)
  }, [demo.length, sortir, onglets])

  // Page ouverte avant la première lecture d'Oracle : se placer sur la vraie étape dès que l'état est connu.
  useEffect(() => { if (e.phase) setI(premier()) }, [e.scenario, !e.phase])

  // Supervision : l'étape affichée suit les opérations réelles, tapées au terminal ou lancées ici. Les flèches restent libres.
  useEffect(() => { if (vue === 'comparaison' && e.phase) setI((e.prochaine ?? demo.length) - 1) }, [vue, e.prochaine, e.session])

  const connus = e.clients ?? e.dernier_etat_connu ?? []
  return <div className="flex h-screen flex-col gap-3 overflow-hidden p-4" data-presentation>
    <header className="flex items-center gap-3">
      <span className="rounded-lg bg-oracle p-2 text-white"><Database size={22} /></span>
      <div className="min-w-0 flex-1"><div className="doux text-xs font-bold uppercase tracking-wider">Étape <span data-etape-courante>{x.numero}</span> sur {demo.length} · Atelier 1 · Groupe 4 — UPF</div>
        <h1 className="truncate text-2xl font-bold leading-tight">{x.titre}</h1></div>
      <BadgeEtape n={x.numero} />
      {manuel && <Badge ton="bleu">Mode manuel</Badge>}
      <div className="flex gap-1">{onglets.map(([k, nom, Icone], n) => <button key={k} data-vue={k} className={vue === k ? 'puce-on' : 'puce-off'} onClick={() => setVue(k)} title={`Touche ${n + 1}`}><Icone size={15} />{nom}</button>)}</div>
      <button className="btn !p-2" onClick={basculerTheme} aria-label="Changer de thème">{sombre ? <Sun size={16} /> : <Moon size={16} />}</button>
      <button className="btn !p-2" onClick={sortir} aria-label="Mode présentation" aria-pressed="true" title="Quitter la présentation (Échap)"><LogOut size={16} /></button>
    </header>

    <nav className="flex gap-1" aria-label="Étapes">{demo.map((d, k) => <button key={d.numero} data-pas={d.numero} title={`${d.numero}. ${d.titre}`} onClick={() => aller(k)}
      className={`flex h-7 flex-1 items-center justify-center rounded-md text-xs font-bold transition ${faits[k] ? 'bg-emerald-600 text-white' : statutEtape(d.numero, e) === 'a_confirmer' ? 'bg-amber-500 text-black' : 'bg-zinc-200 dark:bg-zinc-700'} ${k === i ? 'ring-[3px] ring-oracle' : 'opacity-80'}`}>{faits[k] && k !== i ? <Check size={14} /> : d.numero}</button>)}</nav>

    <main className="apparition min-h-0 flex-1" key={vue}>
      {vue === 'etape' && <div className="grid h-full grid-cols-[5fr_7fr] gap-3">
        <section className="carte flex min-h-0 flex-col gap-3 !p-4">
          <p className="flex gap-2 text-lg"><Target size={22} className="mt-0.5 shrink-0 text-oracle" />{x.pourquoi}</p>
          <div className="flex items-center justify-between"><span className="titre">{x.fen === 'PS' ? 'PowerShell' : x.fen === 'RMAN' ? 'RMAN' : 'SQL*Plus'} — commande</span><Copier texte={x.cmd.join('\n')} /></div>
          <Code lignes={x.cmd} className="min-h-0 flex-1 !text-[1.12rem]" />
          <p className="flex gap-2"><Goal size={19} className="mt-0.5 shrink-0 text-emerald-600" /><span><b>Attendu :</b> {x.attendu}</span></p>
          <div className="flex items-center gap-2"><BoutonOp cle={x.operation} rouge libelle="Exécuter cette étape" /></div>
        </section>
        <section className="carte min-h-0 overflow-hidden !p-4" key={x.numero}><ResultatDirect x={x} plein /></section>
      </div>}
      {vue === 'comparaison' && <Supervision />}
      {vue === 'bilan' && <div className="flex h-full flex-col gap-3 overflow-auto">
        <section className="carte !p-4">{e.v3?.tableau?.temoin ? <FicheFacture f={e.v3.tableau.temoin} compact /> : <p className={`text-xl font-bold ${e.v3?.panne ? 'text-red-700 dark:text-red-300' : 'doux'}`}>{e.v3?.panne && e.phase !== 'normal' ? 'Facture 581587 : indisponible, le fichier des ventes est hors ligne.' : 'Facture 581587 : pas encore enregistrée (lot C).'}</p>}</section>
        <section className="carte !p-3"><BilanV3 /></section>
      </div>}
      {vue === 'schema' && <div className="flex h-full flex-col gap-3 overflow-auto">
        <section className="carte !p-3"><div className="mx-auto" style={{ maxWidth: '125vh' }}><Architecture compact /></div></section>
        <section className="carte !p-3"><Fichier /></section>
      </div>}
      {vue === 'clients' && <div className="flex h-full flex-col gap-3 overflow-auto">
        <section className="carte !p-4"><Chronologie /></section>
        <div className="grid grid-cols-3 gap-3">{[[1, 2], [3, 4], [5, 6]].map(ids => { const g = groupeDe(ids[0])!; const membres = connus.filter(c => ids.includes(c.id))
          return <section key={g.cle} className={`carte border-t-4 !p-4 ${g.bord}`}><h2 className={'text-xl font-bold ' + g.texte}>{g.quand}</h2>
            <div className="mt-3 flex flex-wrap gap-2">{membres.length ? membres.map(c => <span key={c.id} className={`rounded-xl px-4 py-2 text-2xl font-bold text-white ${g.fond} ${!e.clients ? 'opacity-40' : ''}`}>{c.id} {c.nom}</span>) : <span className="doux">pas encore insérés</span>}</div></section> })}</div>
        {!e.clients && e.table_clients && <p className="rounded-xl border-[3px] border-oracle bg-red-500/10 p-4 text-xl font-bold text-red-700 dark:text-red-300">Données indisponibles : {e.erreur_clients}</p>}
        {bilan(e) ? <Bilan /> : <p className="doux text-center">Le bilan final apparaît après la vérification réelle de toutes les lignes (étape 16).</p>}
      </div>}
    </main>

    <footer className="flex items-center justify-between gap-3">
      <button className="btn" data-precedent disabled={i === 0} onClick={() => aller(i - 1)}><ChevronLeft size={16} />Précédente</button>
      <span className="doux text-sm">← → étapes · {onglets.map((o, n) => `${n + 1} ${o[1]}`).join(' · ')} · Échap quitter</span>
      <button className="btn-rouge" data-suivant disabled={i === demo.length - 1} onClick={() => aller(i + 1)}>Suivante<ChevronRight size={16} /></button>
    </footer>
  </div>
}
