import { CheckCircle2, CircleDashed, Clock3, FileText, GitCompare, ShieldCheck, Target, TriangleAlert, XCircle } from 'lucide-react'
import { useApp } from './ui'
import { duree, heureDe, nombre } from './outils'
import { mad } from './v3'

const NOMS: Record<string, string> = { factures: 'Factures', lignes: 'Lignes de facture', clients: 'Clients identifiés', produits: 'Produits' }

/** Avant / après : deux photographies complètes de la base et la comparaison ligne à ligne. Lisible à 1280 × 720. */
export default function AvantApres({ compact = false }: { compact?: boolean }) {
  const { etat: e } = useApp(), v = e.v3
  if (!v) return null
  const a = v.reference, c = v.comparaison && v.comparaison.session === v.session?.id ? v.comparaison : null, b = c ? v.apres : null
  const apres = (x?: string | number) => b ? String(x) : v.panne && e.phase !== 'normal' ? 'Indisponible' : 'en attente'
  const lignes: [string, string, string, number | null][] = Object.keys(NOMS).map(k => [NOMS[k], a ? nombre(a.tables[k].lignes) : '—', apres(b ? nombre(b.tables[k].lignes) : ''), c ? c.tables[k].modifiees + c.tables[k].manquantes + c.tables[k].ajoutees : null])
  const memes = (x?: string, y?: string) => a && b ? (x === y ? 0 : 1) : null
  const lignesMontant: [string, string, string, number | null][] = [
    ['Montant net signé', a ? mad(a.totaux.net) : '—', apres(b ? mad(b.totaux.net) : ''), memes(a?.totaux.net, b?.totaux.net)],
    ['Facture témoin 581587', a ? `${a.temoin.lignes} lignes, ${mad(a.temoin.montant)}` : '—', apres(b ? `${b.temoin.lignes} lignes, ${mad(b.temoin.montant)}` : ''), memes(JSON.stringify(a?.temoin), JSON.stringify(b?.temoin))],
    ['Empreinte SHA-256 des lignes', a ? a.tables.lignes.sha256.slice(0, 16) + '…' : '—', apres(b ? b.tables.lignes.sha256.slice(0, 16) + '…' : ''), memes(a?.tables.lignes.sha256, b?.tables.lignes.sha256)],
  ]
  return <div data-avant-apres-v3>
    <table className="w-full text-left"><thead><tr className="doux text-sm [&>th]:align-bottom [&>th]:pb-1.5"><th className="pb-1.5 font-semibold">Contenu lu dans Oracle</th>
      <th className="font-semibold">Avant la panne{a && <span className="font-normal"> · {heureDe(a.heure)}</span>}</th><th className="font-semibold">Après la reprise{b && <span className="font-normal"> · {heureDe(b.heure)}</span>}</th><th className="text-right font-semibold">Différences</th></tr></thead>
      <tbody>{[...lignes, ...lignesMontant].map(([nom, x, y, d], i) => <tr key={nom} className="border-t border-zinc-200 dark:border-zinc-700"><td className={compact ? 'py-1' : 'py-2'}>{nom}</td><td className="font-mono font-semibold">{x}</td>
        <td className={`font-mono font-semibold ${y === 'Indisponible' ? 'text-red-700 dark:text-red-300' : b ? '' : 'doux font-normal'}`}>{y}</td>
        <td className="text-right">{d == null ? <CircleDashed size={18} className="doux ml-auto" aria-label="pas comparé" /> : d === 0 ? <span className="inline-flex items-center gap-1.5 font-bold text-emerald-700 dark:text-emerald-300">{i < lignes.length ? 0 : 'identique'}<CheckCircle2 size={18} /></span> : <span className="inline-flex items-center gap-1.5 font-bold text-oracle">{i < lignes.length ? nombre(d) : 'différent'}<XCircle size={18} /></span>}</td></tr>)}</tbody></table>
    <p className="mt-2 font-semibold" data-conclusion-v3>{v.verification && !v.bilan.modifie ? <span className="flex items-center gap-2 text-emerald-700 dark:text-emerald-300"><ShieldCheck size={20} />Reprise prouvée : {nombre(v.verification.comparaison.tables.lignes.identiques)} lignes identiques, clé par clé et champ par champ.</span>
      : v.bilan.modifie ? <span className="flex items-center gap-2 text-amber-700 dark:text-amber-300"><TriangleAlert size={20} />Données modifiées depuis la vérification de {heureDe(v.verification?.heure)}. Relancez la comparaison.</span>
        : v.manques.length ? <span className="flex items-center gap-2 text-amber-700 dark:text-amber-300"><TriangleAlert size={20} />À confirmer : {v.manques.join(' ; ')}.</span>
          : <span className="doux flex items-center gap-2"><GitCompare size={18} />{a ? 'La colonne « après » se remplit après RESTORE, RECOVER et la comparaison.' : 'La référence n’est pas encore figée.'}</span>}</p>
    {!compact && <p className="doux mt-1 text-xs">Montants affichés en MAD ; la comparaison porte sur les montants d’origine en GBP, sans arrondi.</p>}
  </div>
}

/** Objectifs, durées observées et pertes mesurées : trois choses différentes, jamais mélangées. */
export function BilanV3() {
  const { etat: e } = useApp(), v = e.v3
  if (!v) return null
  const b = v.bilan, ouvert = !!v.verification
  const bloc = (Icone: typeof Target, titre: string, note: string, lignes: [string, string][]) => <div className="rounded-xl bg-zinc-50 p-4 dark:bg-zinc-800/60"><div className="titre mb-2"><Icone size={16} />{titre}</div>
    <ul className="space-y-1.5">{lignes.map(([k, x]) => <li key={k} className="flex justify-between gap-3"><span className="doux">{k}</span><b className="text-right">{x}</b></li>)}</ul><p className="doux mt-2 text-xs">{note}</p></div>
  return <div className="grid gap-3 lg:grid-cols-3" data-bilan-v3>
    {bloc(Target, 'Objectifs fixés', 'Choisis pour l’exercice. Ce ne sont pas des mesures.', [['Perte acceptée (RPO)', b.objectifs.rpo], ['Durée acceptée (RTO)', duree(b.objectifs.rto)]])}
    {bloc(Clock3, 'Durées observées', 'Mesurées par l’application depuis la détection, temps de l’opérateur compris.', [['Ventes indisponibles', duree(b.duree_indisponible)], ['RESTORE', duree(b.restore)], ['RECOVER', duree(b.recover)], ['Jusqu’à la preuve complète', duree(b.duree_totale)]])}
    {bloc(FileText, 'Pertes mesurées', ouvert ? `Comparaison terminée à ${heureDe(v.verification!.heure)}.` : 'Rien n’est annoncé avant la comparaison complète.', [['Factures perdues', b.perte ? nombre(b.perte.factures) : 'à confirmer'], ['Lignes perdues', b.perte ? nombre(b.perte.lignes) : 'à confirmer'], ['Différences au total', b.differences != null ? nombre(b.differences) : 'à confirmer']])}
  </div>
}
