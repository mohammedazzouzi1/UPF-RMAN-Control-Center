import { ShieldCheck, Clock3, TriangleAlert } from 'lucide-react'
import { useApp } from './ui'
import { duree, heureDe, secondes } from './outils'

/** Résultat final : n'existe que si la vérification réelle de toutes les lignes a réussi. */
export function bilan(e: ReturnType<typeof useApp>['etat']) {
  const v = e.verification, ref = e.panne?.reference
  if (!v || !ref || e.phase !== 'normal') return null
  const par = new Map(v.apres.map(c => [c.id, JSON.stringify(c)]))
  const bons = ref.filter(c => par.get(c.id) === JSON.stringify(c)).length
  const differences = ref.length - bons + v.apres.filter(c => !ref.some(r => r.id === c.id)).length
  const p = e.panne!
  const rman = secondes(p.restore, p.restore_fin), recover = secondes(p.recover, p.recover_fin)
  return { bons, attendus: ref.length, differences, pct: Math.round(100 * bons / ref.length), heure: v.heure,
    rman: rman == null || recover == null ? null : rman + recover, total: secondes(p.observe, v.heure), actuel: e.comparaison }
}
export default function Bilan() {
  const { etat: e } = useApp()
  const b = bilan(e)
  if (!b) return null
  const chiffre = (valeur: string, titre: string, detail?: string) => <div className="rounded-xl bg-white/70 p-3 text-center dark:bg-black/25"><div className="text-3xl font-bold">{valeur}</div><div className="text-sm font-semibold">{titre}</div>{detail && <div className="doux text-xs">{detail}</div>}</div>
  const change = !!b.actuel?.modifie
  return <div className={`apparition rounded-2xl border-[3px] p-5 ${change ? 'border-amber-500 bg-amber-50 text-amber-950 dark:bg-amber-950/30 dark:text-amber-200' : 'border-emerald-600 bg-emerald-50 text-emerald-900 dark:bg-emerald-950/40 dark:text-emerald-200'}`} {...(change ? { 'data-modifie': true } : { 'data-succes': true })}>
    {change && <p className="mb-3 flex items-center gap-2 rounded-xl bg-amber-500/20 px-3 py-2 font-bold"><TriangleAlert size={20} />Données modifiées depuis la vérification. Maintenant : {b.actuel!.identiques} lignes identiques sur {b.actuel!.avant}, {b.actuel!.differences} différence{b.actuel!.differences > 1 ? 's' : ''}. Bilan enregistré à {heureDe(b.heure)} :</p>}
    <div className="flex flex-wrap items-center gap-3"><ShieldCheck size={44} /><div><div className="text-3xl font-bold">{b.bons}/{b.attendus} clients récupérés</div>
      <div className="font-semibold">Récupération réussie, toutes les lignes vérifiées à {heureDe(b.heure)}.</div></div></div>
    <div className="mt-4 grid grid-cols-2 gap-3 lg:grid-cols-5">
      {chiffre(String(b.bons), 'récupérés')}{chiffre(String(b.attendus), 'attendus')}{chiffre(String(b.differences), 'différences')}
      {chiffre(b.pct + ' %', 'lignes vérifiées')}{chiffre(duree(b.rman), 'RESTORE + RECOVER', 'temps RMAN réel')}</div>
    {b.total != null && <p className="mt-2 flex items-center gap-2 text-sm"><Clock3 size={14} />De la détection de la panne à la vérification : {duree(b.total)}. Durée mesurée par l'application depuis la détection, temps de l'opérateur compris.</p>}
  </div>
}
