import { Archive, Camera, Check, Download, FastForward, GitCompare, History, Layers, ListChecks, Power, RotateCcw, ShieldCheck, ShoppingCart, SquareStack, Timer, TriangleAlert, Workflow, LucideIcon } from 'lucide-react'
import { BoutonOp, Entete, Journal, useApp } from '../ui'
import { heureDe, prochaine, statutEtape } from '../outils'
import AvantApres, { BilanV3 } from '../AvantApres'

const POINTS: [string, number[], LucideIcon][] = [['Niveau 0', [2], Layers], ['Novembre', [3], ShoppingCart], ['Niveau 1', [4], SquareStack], ['Dernières ventes', [5], Archive], ['Référence', [6, 7], Camera], ['Panne', [9, 10], TriangleAlert], ['RESTORE', [11], RotateCcw], ['RECOVER', [12], FastForward], ['En ligne', [13], Power], ['Contrôle final', [14], ShieldCheck]]

export function ChronologieV3({ compact = false }: { compact?: boolean }) {
  const { etat: e } = useApp(), v = e.v3, p = v?.panne
  const heure: Record<string, string | null | undefined> = { 'Niveau 0': v?.jeux.find(j => j.niveau === 0)?.fin, 'Novembre': v?.imports?.B?.heure, 'Niveau 1': v?.jeux.filter(j => j.niveau === 1).pop()?.fin, 'Dernières ventes': v?.imports?.C?.heure, 'Référence': v?.reference?.heure, 'Panne': p?.perdu ? p.renomme ?? p.observe : null, 'RESTORE': p?.restore_fin, 'RECOVER': p?.recover_fin, 'En ligne': p?.perdu ? p.retour : null, 'Contrôle final': v?.verification?.heure }
  const etats = POINTS.map(([, n]) => { const s = n.map(x => statutEtape(x, e)); return s.every(x => x === 'validee') ? 'ok' : s.some(x => x === 'a_confirmer') ? 'doute' : 'attente' })
  const courante = etats.indexOf('attente')
  return <ol className="flex">{POINTS.map(([nom, , Icone], i) => { const s = etats[i], rouge = nom === 'Panne', fait = s !== 'attente'
    return <li key={nom} data-point={nom} data-etat={s} className={`relative flex min-w-0 flex-1 flex-col items-center text-center ${compact ? 'gap-0.5' : 'gap-1.5'}`}>
      {i > 0 && <span className={`absolute right-1/2 ${compact ? 'top-3.5 h-1' : 'top-6 h-1.5'} w-full -translate-y-1/2 transition-colors duration-700 ${fait ? (rouge ? 'bg-oracle' : 'bg-emerald-500') : 'bg-zinc-200 dark:bg-zinc-700'}`} />}
      <span className={`relative z-10 flex ${compact ? 'h-7 w-7' : 'h-12 w-12'} items-center justify-center rounded-full border-[3px] transition-all duration-500 ${s === 'doute' ? 'border-amber-500 bg-amber-500 text-black' : s === 'ok' ? (rouge ? 'border-oracle bg-oracle text-white' : 'border-emerald-600 bg-emerald-600 text-white') : i === courante ? 'border-oracle bg-white text-oracle ring-4 ring-oracle/20 dark:bg-zinc-900' : 'border-zinc-300 bg-white text-zinc-400 dark:border-zinc-600 dark:bg-zinc-900'}`}>{s === 'ok' && !rouge ? <Check size={compact ? 15 : 22} /> : <Icone size={compact ? 15 : 22} />}</span>
      <span className={`px-0.5 font-bold leading-tight ${compact ? 'text-[0.8rem]' : 'text-sm'} ${fait || i === courante ? '' : 'doux'}`}>{nom}</span><span className={`doux ${compact ? 'text-[0.74rem] leading-none' : 'text-xs'}`}>{fait && heure[nom] ? heureDe(heure[nom]) : ' '}</span></li> })}</ol>
}

export default function Reprise() {
  const { etat: e, catalogue } = useApp()
  const groupes: [string, string[]][] = [['1. Préparer', ['v3_niveau0', 'v3_lot_b', 'v3_niveau1', 'v3_lot_c', 'v3_reference', 'v3_valider']], ['2. Provoquer la panne', ['v3_hors_ligne', 'v3_panne', 'v3_erreur']], ['3. Récupérer et prouver', ['v3_restore', 'v3_recover', 'v3_en_ligne', 'v3_comparer']]]
  return <>
    <Entete icone={History} titre="Reprise après incident" texte="Une facture validée après la dernière sauvegarde peut-elle être retrouvée si le fichier des ventes est perdu ?">
      <div className="flex gap-2"><a className="btn" href="/api/v3/rapport.pdf" data-rapport download><Download size={16} />Rapport PDF</a><BoutonOp cle="v3_session" libelle="Nouvelle démonstration" /></div></Entete>
    <section className="carte"><div className="titre mb-4"><Workflow size={16} />Chronologie, d’après les preuves lues dans Oracle</div><ChronologieV3 />
      <p className="mt-4 rounded-xl bg-zinc-50 px-4 py-2.5 dark:bg-zinc-800/60"><b>Prochaine action :</b> <span data-prochaine>{prochaine(e, catalogue.entreprise)}</span></p></section>
    <div className="mt-4 grid gap-4 lg:grid-cols-3">{groupes.map(([titre, ops]) => <section key={titre} className="carte"><div className="titre mb-3"><ListChecks size={16} />{titre}</div><div className="flex flex-col items-start gap-2">{ops.map(k => <BoutonOp key={k} cle={k} rouge={['v3_panne', 'v3_restore', 'v3_recover'].includes(k)} />)}</div></section>)}</div>
    <section className="carte mt-4"><div className="titre mb-3"><GitCompare size={16} />Avant et après la panne</div><AvantApres /></section>
    <section className="carte mt-4"><div className="titre mb-3"><Timer size={16} />Objectifs, durées et pertes</div><BilanV3 /></section>
    <div className="mt-4"><Journal cles={catalogue.operations.filter(o => o.scenario === 'entreprise').map(o => o.id)} titre="Reprise" /></div>
  </>
}
