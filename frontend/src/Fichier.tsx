import { AppWindow, ArrowRight, Check, FileWarning, FileCheck2, FileClock, FileX2, Table2, Layers } from 'lucide-react'
import { useApp } from './ui'
import { prochaine } from './outils'

export const situations = {
  absent: { ton: 'gris', titre: 'Aucun fichier de démonstration', cause: 'TBS_RMAN n’est pas encore créé.' },
  normal: { ton: 'vert', titre: 'Fichier présent et en ligne', cause: 'Oracle lit et écrit normalement dans tbs_rman01.dbf.' },
  hors_ligne: { ton: 'orange', titre: 'Tablespace hors ligne', cause: 'Le tablespace a été mis hors ligne volontairement.' },
  panne: { ton: 'rouge', titre: 'Fichier de données introuvable', cause: 'tbs_rman01.dbf a été renommé : Oracle ne le trouve plus. Les données sont indisponibles, pas perdues.' },
  restaure: { ton: 'orange', titre: 'Fichier restauré, pas encore à jour', cause: 'Le fichier vient de la sauvegarde de niveau 0 : il lui manque les changements récents.' },
  recupere: { ton: 'orange', titre: 'Fichier récupéré, encore hors ligne', cause: 'Tous les changements ont été rejoués.' },
} as const
const styles = { gris: 'border-zinc-300 text-zinc-500 dark:border-zinc-600', vert: 'border-emerald-500 bg-emerald-500/10 text-emerald-700 dark:text-emerald-300',
  orange: 'border-amber-500 bg-amber-500/10 text-amber-700 dark:text-amber-300', rouge: 'border-oracle bg-red-500/10 text-red-700 dark:text-red-300' }

/** Chaîne Application → table → tablespace → datafile, colorée d'après la phase réelle. */
export default function Fichier() {
  const { etat: e, catalogue } = useApp()
  const s = situations[e.phase ?? 'absent']
  const lisible = !!e.clients
  const Icone = e.phase === 'panne' ? FileX2 : e.phase === 'normal' ? FileCheck2 : e.phase === 'absent' ? FileWarning : FileClock
  const boite = (cls: keyof typeof styles, icone: React.ReactNode, nom: string, detail: string) =>
    <div className={`flex min-w-[9rem] flex-1 flex-col items-center gap-1 rounded-2xl border-[3px] p-3 text-center transition-all duration-700 ${styles[cls]}`}>{icone}<b className="text-anthracite dark:text-zinc-100">{nom}</b><span className="text-sm font-semibold">{detail}</span></div>
  return <div data-schema={e.phase}>
    <div className="flex items-stretch gap-2">
      {boite(lisible ? 'vert' : e.table_clients ? 'rouge' : 'gris', <AppWindow size={30} />, 'Requête SELECT', lisible ? 'répond' : e.table_clients ? 'échoue' : '—')}
      <ArrowRight className="self-center text-zinc-400" />
      {boite(lisible ? 'vert' : e.table_clients ? 'rouge' : 'gris', <Table2 size={30} />, 'Table CLIENTS', lisible ? `${e.clients!.length} lignes lisibles` : e.table_clients ? 'indisponible' : 'non créée')}
      <ArrowRight className="self-center text-zinc-400" />
      {boite(!e.tablespace ? 'gris' : e.tablespace.statut === 'ONLINE' ? 'vert' : e.phase === 'panne' ? 'rouge' : 'orange', <Layers size={30} />, 'Tablespace TBS_RMAN', e.tablespace?.statut ?? 'non créé')}
      <ArrowRight className="self-center text-zinc-400" />
      <div key={e.phase} className={`flex min-w-[11rem] flex-1 ${e.phase === 'panne' ? 'alerte rounded-2xl' : 'apparition'}`}>{boite(s.ton, <Icone size={34} />, 'tbs_rman01.dbf', !e.datafile ? 'non créé' : e.fichiers?.dbf ? 'présent' : 'INTROUVABLE')}</div>
    </div>
    <div className={`mt-3 grid gap-3 rounded-xl border-l-4 p-4 md:grid-cols-2 ${styles[s.ton]}`} data-explication>
      <div><div className="text-lg font-bold">{s.titre}</div><p className="text-anthracite dark:text-zinc-200"><b>Cause :</b> {s.cause}</p></div>
      <p className="flex items-center gap-2 text-anthracite dark:text-zinc-200"><Check size={18} /><span><b>Prochaine action :</b> <span data-prochaine>{prochaine(e, catalogue.demonstration)}</span></span></p>
    </div>
  </div>
}
