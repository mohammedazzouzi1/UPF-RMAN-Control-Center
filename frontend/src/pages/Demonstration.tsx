import { useState } from 'react'
import { BookOpenCheck, BookText, Check, Goal, Languages, MonitorPlay, Quote, RotateCcw, Target } from 'lucide-react'
import { BadgeEtape, BoutonOp, Commande, Entete, useApp } from '../ui'
import { Code } from '../code'
import { etapeValide, statutEtape } from '../outils'
import ResultatDirect from '../Resultat'

export default function Demonstration() {
  const { etat: e, catalogue } = useApp()
  const v3 = (e.scenario ?? 'entreprise') === 'entreprise', demo = v3 ? catalogue.entreprise : catalogue.demonstration
  const faits = demo.map(x => etapeValide(x.numero, e))
  const [choisi, setChoisi] = useState<number | null>(null)
  const i = Math.min(choisi ?? (e.prochaine ?? demo.length) - 1, demo.length - 1)
  const x = demo[i]
  const nb = faits.filter(Boolean).length
  return <>
    <Entete icone={BookOpenCheck} titre="Mode apprentissage" texte={`Les ${demo.length} étapes, validées seulement sur une preuve lue dans Oracle.`}>
      <div className="flex flex-wrap gap-2">{choisi !== null && <button className="btn" onClick={() => setChoisi(null)}>Suivre la progression</button>}
        <a className="btn" href="#presentation"><MonitorPlay size={16} />Ouvrir en présentation</a><BoutonOp cle={v3 ? 'v3_session' : 'reinitialiser'} libelle={v3 ? 'Nouvelle démonstration' : 'Réinitialiser le laboratoire'} /></div></Entete>
    <div className="carte mb-4 !py-3"><div className="mb-1.5 flex justify-between font-bold"><span>Progression</span><span data-progression>{nb} / {demo.length}</span></div>
      <div className="h-3 overflow-hidden rounded-full bg-zinc-200 dark:bg-zinc-700"><div className="h-full rounded-full bg-oracle transition-all duration-700" style={{ width: `${100 * nb / demo.length}%` }} /></div></div>
    <div className="grid gap-4 lg:grid-cols-[22rem_1fr]">
      <section className="carte self-start !p-2">{demo.map((d, k) => <button key={d.numero} onClick={() => setChoisi(k)} data-demo={d.numero} data-fait={faits[k]}
        className={`flex w-full items-center gap-3 rounded-lg px-3 py-1.5 text-left text-sm transition ${k === i ? 'bg-oracle/10 font-bold ring-1 ring-oracle/40' : 'hover:bg-zinc-100 dark:hover:bg-zinc-800'}`}>
        <span className={`flex h-6 w-6 shrink-0 items-center justify-center rounded-full text-xs font-bold ${faits[k] ? 'bg-emerald-600 text-white' : statutEtape(d.numero, e) === 'a_confirmer' ? 'bg-amber-500 text-black' : 'border-2 border-zinc-400'}`}>{faits[k] ? <Check size={14} /> : d.numero}</span>{d.titre}</button>)}</section>
      <section className="carte space-y-4">
        <div className="flex flex-wrap items-center gap-2"><h2 className="text-2xl font-bold">Étape {x.numero} — {x.titre}</h2><BadgeEtape n={x.numero} /></div>
        <p className="flex gap-2 text-lg"><Target size={20} className="mt-1 shrink-0 text-oracle" /><span><b>Objectif.</b> {x.pourquoi}</span></p>
        <div className="grid gap-3 xl:grid-cols-2">
          <div className="rounded-xl bg-zinc-50 p-3 dark:bg-zinc-800/60"><div className="titre mb-1"><BookText size={15} />Explication en français</div>
            <ul className="text-sm">{x.params.map(([k, v]) => <li key={k}><code className="font-mono font-bold">{k}</code> : {v}</li>)}</ul></div>
          <div className="rounded-xl bg-zinc-50 p-3 dark:bg-zinc-800/60" data-darija><div className="titre mb-1"><Languages size={15} />Explication en darija</div><p>{x.darija}</p></div>
        </div>
        <Commande outil={x.fen} lignes={x.cmd} />
        <p className="flex gap-2"><Goal size={18} className="mt-0.5 shrink-0 text-emerald-600" /><span><b>Résultat attendu.</b> {x.attendu}</span></p>
        <ResultatDirect x={x} />
        {x.resultat_reference && <details className="rounded-xl border border-dashed border-zinc-300 p-3 dark:border-zinc-600"><summary className="cursor-pointer text-sm font-semibold">Sortie de référence (ancien test du guide — ce n'est pas votre exécution)</summary>
          <Code className="mt-2 max-h-48" lignes={x.resultat_reference.split('\n')} />{x.note_reference && <p className="mt-2 text-sm font-semibold" data-note>{x.note_reference}</p>}</details>}
        <p className="flex gap-3 rounded-xl border-l-4 border-oracle bg-oracle/5 p-3" data-dire><Quote size={20} className="shrink-0 text-oracle" /><span><b>À dire au professeur :</b> « {x.dire} »</span></p>
        <BoutonOp cle={x.operation} rouge libelle="Exécuter cette étape" />
      </section>
    </div>
    <p className="doux mt-3 flex items-center gap-2 text-sm"><RotateCcw size={14} />{v3 ? 'Une nouvelle démonstration retire seulement les lots B et C. Le lot A et toutes les sauvegardes restent.' : 'La réinitialisation supprime uniquement TBS_RMAN, RMAN_DEMO et le fichier de panne.'}</p>
  </>
}
