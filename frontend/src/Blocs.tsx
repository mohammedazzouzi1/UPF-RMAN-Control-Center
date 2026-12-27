import { useState } from 'react'
import { Lightbulb } from 'lucide-react'

type Type = 'complete' | 'niveau0' | 'niveau1' | 'niveau1c'
const total = 16, avant = [3, 7], apres = [11, 14]          // blocs modifiés avant et après un premier niveau 1
export const typesBlocs: Record<Type, { nom: string; copies: number[]; texte: string; restaurer: string }> = {
  complete: { nom: 'Sauvegarde complète', copies: Array.from({ length: total }, (_, i) => i + 1), texte: 'Copie tous les blocs utilisés. Elle ne peut pas servir de base à une sauvegarde incrémentale.', restaurer: 'La complète, puis tous les journaux depuis sa date.' },
  niveau0: { nom: 'Incrémentale niveau 0', copies: Array.from({ length: total }, (_, i) => i + 1), texte: 'Copie les mêmes blocs qu’une complète, mais elle est la base des niveaux 1.', restaurer: 'Le niveau 0, puis les niveaux 1 suivants, puis les journaux.' },
  niveau1: { nom: 'Niveau 1 différentiel', copies: apres, texte: 'Copie seulement les blocs modifiés depuis le dernier niveau 1 (ou 0). Petit, mais il en faut plusieurs pour récupérer.', restaurer: 'Niveau 0 + chaque niveau 1 différentiel + journaux.' },
  niveau1c: { nom: 'Niveau 1 cumulatif', copies: [...avant, ...apres], texte: 'Copie tous les blocs modifiés depuis le dernier niveau 0. Plus gros, mais récupération plus courte.', restaurer: 'Niveau 0 + le dernier cumulatif + journaux.' },
}

export default function Blocs({ type }: { type: string }) {
  const [vue, setVue] = useState<Type>('niveau0')
  const t = (type in typesBlocs ? type : vue) as Type, x = typesBlocs[t]
  return <section className="carte border-dashed" data-illustration>
    <div className="flex flex-wrap items-center gap-3"><div className="titre"><Lightbulb size={16} />Schéma pédagogique</div>
      <span className="rounded-md bg-amber-500/15 px-2 py-0.5 text-xs font-bold text-amber-700 dark:text-amber-300">ILLUSTRATION — ce ne sont pas vos données Oracle</span>
      <div className="ml-auto flex flex-wrap gap-1.5">{(Object.keys(typesBlocs) as Type[]).map(k => <button key={k} data-bloc={k} className={k === t ? 'puce-on' : 'puce-off'} disabled={type in typesBlocs && k !== t} onClick={() => setVue(k)}>{typesBlocs[k].nom}</button>)}</div></div>
    <div className="mt-4 grid grid-cols-8 gap-2">{Array.from({ length: total }, (_, i) => i + 1).map(n => {
      const copie = x.copies.includes(n), j1 = avant.includes(n), j2 = apres.includes(n)
      return <div key={`${t}-${n}`} data-copie={copie} className={`apparition flex h-16 flex-col items-center justify-center rounded-lg border-2 text-sm font-bold transition-all ${copie ? 'border-oracle bg-oracle text-white' : 'border-zinc-300 text-zinc-500 dark:border-zinc-600'}`}>
        {n}<span className="text-[0.65rem] font-semibold">{j1 ? 'modifié avant N1' : j2 ? 'modifié après N1' : copie ? 'copié' : 'inchangé'}</span></div> })}</div>
    <ol className="mt-4 flex flex-wrap items-center gap-2 text-sm font-semibold">{['Niveau 0', 'Blocs 3 et 7 modifiés', 'Niveau 1', 'Blocs 11 et 14 modifiés', `Maintenant : ${x.nom}`].map((s, i) =>
      <li key={s} className="flex items-center gap-2"><span className={`rounded-lg px-2.5 py-1 ${i === 4 ? 'bg-oracle text-white' : 'bg-zinc-100 dark:bg-zinc-800'}`}>{s}</span>{i < 4 && <span className="doux">→</span>}</li>)}</ol>
    <p className="mt-3"><b>{x.copies.length} blocs copiés sur {total}.</b> {x.texte}</p><p className="doux text-sm">Pour récupérer : {x.restaurer}</p>
  </section>
}
