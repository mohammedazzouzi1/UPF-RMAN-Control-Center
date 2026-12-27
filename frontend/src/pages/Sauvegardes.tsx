import { useState } from 'react'
import { Archive, CheckCheck, Database, FileCog, Layers, List, Save, SquareStack, LucideIcon, TableProperties } from 'lucide-react'
import { octets } from '../api'
import { Badge, BoutonOp, Commande, Entete, Journal, useApp } from '../ui'
import Blocs from '../Blocs'

const liste: [string, LucideIcon][] = [['niveau0', Layers], ['niveau1', SquareStack], ['niveau1c', SquareStack], ['complete', Database], ['archives', Archive], ['controlfile', FileCog], ['valider', CheckCheck], ['lister', List]]

export default function Sauvegardes() {
  const { etat: e, catalogue, empechements } = useApp()
  const [choix, setChoix] = useState('niveau0')
  const o = catalogue.operations.find(x => x.id === choix)!
  const depuis = e.datafile?.cree
  return <>
    <Entete icone={Save} titre="Centre de sauvegarde" texte="Choisissez une opération : sa commande s'affiche avant toute exécution, puis son propre résultat." />
    <div className="grid gap-4 lg:grid-cols-[21rem_1fr]">
      <section className="carte space-y-1 !p-3">{liste.map(([k, Icone]) => <button key={k} data-choix={k} onClick={() => setChoix(k)}
        className={`flex w-full items-center gap-3 rounded-xl px-3 py-2.5 text-left font-semibold transition ${k === choix ? 'bg-oracle text-white shadow' : 'hover:bg-zinc-100 dark:hover:bg-zinc-800'}`}><Icone size={18} />{catalogue.operations.find(x => x.id === k)!.titre}</button>)}</section>
      <section className="carte space-y-3"><h2 className="text-2xl font-bold">{o.titre}</h2><p className="text-lg">{o.role}</p><p className="doux">Résultat attendu : {o.attendu}</p>
        <Commande outil="RMAN" lignes={o.commandes} />
        <div className="flex flex-wrap items-center gap-3"><BoutonOp cle={choix} rouge libelle="Exécuter" />{empechements[choix] && <span className="text-sm font-semibold text-amber-700 dark:text-amber-400">{empechements[choix]}</span>}</div></section>
    </div>
    <div className="mt-4"><Journal cles={[choix]} titre={o.titre} /></div>
    <div className="mt-4"><Blocs type={choix} /></div>
    <section className="carte mt-4"><div className="titre mb-2"><TableProperties size={16} />Données réelles Oracle — catalogue des sauvegardes lu dans le control file</div>
      <div className="max-h-96 overflow-auto"><table className="tableau"><thead><tr><th>N°</th><th>Type</th><th>Niveau</th><th>Étiquette</th><th>Taille</th><th>Terminée</th><th>Période</th><th>Statut</th></tr></thead>
        <tbody>{e.sauvegardes?.map(s => <tr key={s.id}><td className="font-mono">{s.id}</td><td>{s.type === 'L' ? 'Journaux archivés' : s.type === 'I' ? 'Incrémentale' : 'Complète / control file'}</td><td>{s.niveau ?? '—'}</td><td className="font-mono text-sm">{s.tag}</td><td>{octets(s.octets)}</td><td className="font-mono text-sm">{s.fin}</td>
          <td className="text-sm">{depuis && s.fin >= depuis ? <b className="text-oracle dark:text-oracle-clair">démonstration actuelle</b> : <span className="doux">historique</span>}</td>
          <td><Badge ton={s.statut === 'A' ? 'vert' : 'orange'}>{s.statut === 'A' ? 'Disponible' : s.statut}</Badge></td></tr>)}</tbody></table></div></section>
  </>
}
