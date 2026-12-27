import { Check, DatabaseBackup, FilePlus2, GitCompare, History, Layers, Power, RotateCcw, ShieldCheck, SquareStack, TriangleAlert, FastForward, LucideIcon } from 'lucide-react'
import { BoutonOp, Commande, Entete, Journal, useApp } from '../ui'
import { accents, etapeValide, groupeDe, heureDe } from '../outils'
import Bilan from '../Bilan'

export function Chronologie() {
  const { etat: e } = useApp()
  const p = e.panne
  const etapes: [string, boolean, LucideIcon][] = [
    ['Niveau 0', !!e.niveaux?.includes(0), Layers], ['Niveau 1', !!e.niveaux?.includes(1), SquareStack],
    ['Modifications supplémentaires', etapeValide(9, e), FilePlus2], ['Panne', !!p?.fichier_perdu, TriangleAlert],
    ['RESTORE', etapeValide(14, e), RotateCcw], ['RECOVER', etapeValide(15, e), FastForward], ['Retour en ligne', !!p?.fichier_perdu && e.phase === 'normal', Power], ['Vérification', !!e.verification, ShieldCheck],
  ]
  const courante = etapes.findIndex(x => !x[1])
  return <ol className="flex">{etapes.map(([nom, ok, Icone], i) => <li key={nom} data-etape={nom} data-fait={ok} className="relative flex min-w-0 flex-1 flex-col items-center gap-2 text-center">
    {i > 0 && <span className={`absolute right-1/2 top-6 h-1.5 w-full -translate-y-1/2 transition-colors duration-700 ${ok ? (nom === 'Panne' ? 'bg-oracle' : 'bg-emerald-500') : 'bg-zinc-200 dark:bg-zinc-700'}`} />}
    <span className={`relative z-10 flex h-12 w-12 items-center justify-center rounded-full border-[3px] transition-all duration-500 ${ok ? (nom === 'Panne' ? 'border-oracle bg-oracle text-white' : 'border-emerald-600 bg-emerald-600 text-white') : i === courante ? 'scale-110 border-oracle bg-white text-oracle ring-4 ring-oracle/20 dark:bg-zinc-900' : 'border-zinc-300 bg-white text-zinc-400 dark:border-zinc-600 dark:bg-zinc-900'}`}>
      {ok && nom !== 'Panne' ? <Check size={22} /> : <Icone size={22} />}</span>
    <span className={`px-1 text-sm font-bold leading-tight ${i === courante ? 'text-oracle dark:text-oracle-clair' : ok ? '' : 'doux'}`}>{nom}</span></li>)}</ol>
}

export function Comparaison() {
  const { etat: e } = useApp()
  const avant = e.panne?.reference ?? []
  const apres = e.phase === 'normal' && e.panne ? e.clients ?? [] : []          // lignes actuelles, relues en continu
  const ids = [...new Set([...avant, ...apres].map(c => c.id))].sort((a, b) => a - b)
  const texte = (l: typeof avant, i: number) => { const c = l.find(x => x.id === i); return c ? `${c.nom} — ${accents(c.etape)}` : '—' }
  return <section className="carte" data-comparaison><div className="titre mb-2"><GitCompare size={16} />Comparaison des clients avant / après{e.comparaison && ` — état actuel : ${e.comparaison.identiques} identiques sur ${e.comparaison.avant}`}</div>
    <table className="tableau"><thead><tr><th>ID</th><th>Avant la panne</th><th>Après la récupération</th><th>Résultat</th></tr></thead>
      <tbody>{ids.map(i => <tr key={i}><td className="font-mono"><span className={`mr-2 inline-block h-3 w-3 rounded-full ${groupeDe(i)?.fond ?? 'bg-zinc-400'}`} />{i}</td><td>{texte(avant, i)}</td><td>{texte(apres, i)}</td>
        <td>{!apres.length ? <span className="doux">en attente</span> : texte(avant, i) === texte(apres, i) ? <b className="text-emerald-600 dark:text-emerald-400">identique</b> : <b className="text-oracle">différent</b>}</td></tr>)}</tbody></table>
    {!ids.length && <p className="doux py-4 text-center">La comparaison apparaît après une panne.</p>}</section>
}

export default function Recuperation() {
  const { catalogue, etat } = useApp()
  return <>
    <Entete icone={History} titre="Restauration et récupération" texte="Chaque étape avance uniquement d'après ce qu'Oracle et RMAN ont réellement enregistré." />
    <section className="carte"><div className="titre mb-4"><DatabaseBackup size={16} />Progression réelle</div><Chronologie /></section>
    <div className="mt-4"><Bilan />{etat.phase === 'normal' && !!etat.manques?.length && <p className="rounded-xl border border-amber-500/40 bg-amber-500/10 p-3 font-semibold" data-manques>Récupération pas encore prouvée : {etat.manques.join(' ; ')}.</p>}
      {!!etat.bilans?.length && <p className="doux mt-2 text-sm">Bilans précédents de cette démonstration : {etat.bilans.map(b => `${b.clients} clients vérifiés à ${heureDe(b.heure)}`).join(' ; ')}.</p>}</div>
    <div className="mt-4 grid gap-4 lg:grid-cols-2">{['restore', 'recover', 'en_ligne', 'verifier_donnees'].map((k, i) => {
      const o = catalogue.operations.find(x => x.id === k)!
      return <section className="carte flex flex-col gap-3" key={k}><h2 className="text-lg font-bold">{i + 1}. {o.titre}</h2><p className="doux text-sm">{o.role}</p><Commande outil={o.outil} lignes={o.commandes} /><div className="mt-auto"><BoutonOp cle={k} rouge={i < 2} libelle="Exécuter" /></div></section>
    })}</div>
    <div className="mt-4"><Journal cles={['restore', 'recover', 'en_ligne', 'verifier_donnees']} titre="Récupération" /></div>
    <div className="mt-4"><Comparaison /></div>
  </>
}
