import { useEffect, useRef, useState } from 'react'
import { AppWindow, Archive, Database, FileStack, HardDrive, Repeat, ServerCog, LucideIcon } from 'lucide-react'
import { useApp } from './ui'
import { activite, dateDe } from './outils'
import { octets } from './api'

type Noeud = { cle: string; nom: string; x: number; y: number; icone: LucideIcon; role: string }
const L = 220, H = 92
const noeuds: Noeud[] = [
  { cle: 'app', nom: 'Application', x: 10, y: 30, icone: AppWindow, role: 'Envoie des commandes prédéfinies et lit l’état réel. Les terminaux de l’équipe parlent à la même base.' },
  { cle: 'oracle', nom: 'Oracle Database', x: 293, y: 30, icone: Database, role: 'L’instance exécute le SQL, modifie les blocs en mémoire et écrit chaque changement dans les redo logs.' },
  { cle: 'redo', nom: 'Redo Logs', x: 586, y: 30, icone: Repeat, role: 'Journal circulaire de tous les changements. Indispensable pour rejouer ce qui n’est dans aucune sauvegarde.' },
  { cle: 'archive', nom: 'Archived Logs', x: 880, y: 30, icone: Archive, role: 'Copie d’un redo log plein (mode ARCHIVELOG). RECOVER les rejoue un par un.' },
  { cle: 'datafiles', nom: 'Datafiles', x: 293, y: 250, icone: FileStack, role: 'Les fichiers qui contiennent les données. TBS_RMAN a un seul fichier : tbs_rman01.dbf.' },
  { cle: 'rman', nom: 'RMAN', x: 586, y: 250, icone: ServerCog, role: 'Recovery Manager : sauvegarde (BACKUP), recopie un fichier (RESTORE) puis rejoue les changements (RECOVER).' },
  { cle: 'fra', nom: 'FRA / Backup Storage', x: 880, y: 250, icone: HardDrive, role: 'Fast Recovery Area : sauvegardes et journaux archivés.' },
]

/** Une animation de 4 s quand une valeur réelle vient de changer. */
function useImpulsion(valeur: string) {
  const [actif, setActif] = useState(false), avant = useRef(valeur)
  useEffect(() => {
    if (avant.current === valeur) return
    const connu = avant.current !== ''; avant.current = valeur
    if (!connu) return
    setActif(true); const t = setTimeout(() => setActif(false), 4000); return () => clearTimeout(t)
  }, [valeur])
  return actif
}

export default function Architecture({ compact = false }: { compact?: boolean }) {
  const { etat: e, travail } = useApp()
  const [choix, setChoix] = useState('oracle')
  const a = activite(e, travail)
  const ecriture = useImpulsion(e.clients ? JSON.stringify(e.clients) : '')
  const bascule = useImpulsion(e.redo ? String(e.redo.sequence) : '')
  const sql = travail?.statut === 'en cours' && travail.outil === 'SQL'
  const up = !!e.base && !e.erreur
  const enPanne = e.phase === 'panne'

  // [id, chemin, actif, sens inverse, légende]
  const liens: [string, string, boolean, boolean, string, number, number][] = [
    ['app-oracle', 'M230 76 H293', sql || ecriture, false, 'SQL', 262, 66],
    ['oracle-redo', 'M513 76 H586', ecriture, false, 'redo', 550, 66],
    ['redo-archive', 'M806 76 H880', bascule, false, 'archivage', 843, 66],
    ['oracle-datafiles', 'M403 122 V250', ecriture, false, 'blocs', 430, 190],
    ['datafiles-rman', 'M513 296 H586', a.sauvegarde || a.restore || a.recover, a.restore || a.recover, a.restore ? 'RESTORE' : a.recover ? 'RECOVER' : 'BACKUP', 550, 286],
    ['rman-fra', 'M806 296 H880', a.sauvegarde || a.restore || a.validation || a.recover, a.restore || a.validation || a.recover, a.validation ? 'VALIDATE' : a.restore ? 'RESTORE' : 'BACKUP', 843, 286],
    ['archive-rman', 'M945 122 V190 H696 V250', a.recover || a.archive, !a.recover, a.recover ? 'RECOVER' : 'BACKUP', 820, 180],
  ]
  const etatNoeud: Record<string, [boolean | null, string]> = {
    app: [true, 'interface et serveur local'],
    oracle: [up, e.instance ? `${e.instance.statut} · ${e.base?.log_mode}` : 'indisponible'],
    redo: [up, e.redo ? `groupe ${e.redo.groupe}/${e.redo.groupes} · séquence ${e.redo.sequence}` : '—'],
    archive: [up && e.base?.log_mode === 'ARCHIVELOG', e.archives ? `${e.archives.nombre} disponibles` : '—'],
    datafiles: [!up ? false : !enPanne, !e.datafile ? 'TBS_RMAN non créé' : enPanne ? 'tbs_rman01.dbf introuvable' : `tbs_rman01.dbf · ${e.tablespace?.statut}`],
    rman: [up, a.restore ? 'RESTORE en cours' : a.recover ? 'RECOVER en cours' : a.validation ? 'validation en cours' : a.sauvegarde || e.rman_en_cours ? 'opération en cours' : 'prêt'],
    fra: [up && !!e.fra && e.fra.utilise / e.fra.limite < .85, e.fra ? `${octets(e.fra.utilise)} / ${octets(e.fra.limite)}` : '—'],
  }
  const details: Record<string, string> = {
    app: 'Serveur local 127.0.0.1:8321, lecture toutes les 2 secondes.',
    oracle: e.instance ? `Instance ${e.instance.nom}, version ${e.instance.version}, XEPDB1 ${e.pdb?.open_mode}.` : '—',
    redo: e.redo ? `${e.redo.groupes} groupes de ${octets(e.redo.octets)}. Groupe courant : ${e.redo.groupe}, séquence ${e.redo.sequence}.` : '—',
    archive: e.archives ? `${e.archives.nombre} journaux archivés disponibles, dernière séquence ${e.archives.sequence ?? '—'} (${e.archives.dernier ?? '—'}).` : '—',
    datafiles: e.datafile ? `${e.datafile.nom} · fichier n° ${e.datafile.num} · ${octets(e.datafile.octets)}${e.datafile.erreur ? ' · ' + e.datafile.erreur : ''}` : 'Le fichier sera créé avec le tablespace.',
    rman: e.historique?.[0] ? `Dernière opération : ${e.historique[0].operation} (${e.historique[0].statut}) à ${dateDe(e.historique[0].debut)}.` : '—',
    fra: e.fra ? `${e.fra.fichiers} fichiers dans ${e.fra.dossier}. ${octets(e.fra.limite - e.fra.utilise)} libres.` : '—',
  }
  const n = noeuds.find(x => x.cle === choix)!
  return <div>
    <svg viewBox="0 0 1100 356" className="w-full" role="img" aria-label="Schéma de l’architecture de sauvegarde Oracle">
      {liens.map(([id, d, actif, inverse, leg, x, y]) => <g key={id} data-lien={id} data-actif={actif}>
        <path d={d} fill="none" strokeWidth={2.5} className="stroke-zinc-300 dark:stroke-zinc-600" />
        {actif && <><path d={d} fill="none" strokeWidth={4} className="flux stroke-oracle dark:stroke-oracle-clair" style={inverse ? { animationDirection: 'reverse' } : undefined} />
          <text x={x} y={y} textAnchor="middle" className="fill-oracle text-[13px] font-bold dark:fill-oracle-clair">{leg}</text></>}
      </g>)}
      {noeuds.map(k => { const [ok, detail] = etatNoeud[k.cle]; const Icone = k.icone
        return <g key={k.cle} data-noeud={k.cle} tabIndex={0} role="button" className="cursor-pointer outline-none" onClick={() => setChoix(k.cle)} onKeyDown={x => x.key === 'Enter' && setChoix(k.cle)}>
          <rect x={k.x} y={k.y} width={L} height={H} rx={14} strokeWidth={choix === k.cle && !compact ? 3.5 : 2}
            className={`transition-all ${ok ? 'fill-white stroke-emerald-500 dark:fill-[#26252a]' : 'fill-red-50 stroke-oracle dark:fill-red-950/60'}`} />
          <Icone x={k.x + 12} y={k.y + 16} width={26} height={26} className={ok ? 'text-emerald-600 dark:text-emerald-400' : 'text-oracle'} />
          <text x={k.x + 45} y={k.y + 35} className="fill-anthracite text-[15px] font-bold dark:fill-zinc-100">{k.nom}</text>
          <text x={k.x + L / 2} y={k.y + 70} textAnchor="middle" className="fill-zinc-600 text-[13px] dark:fill-zinc-300">{detail}</text>
        </g> })}
    </svg>
    {!compact && <div className="apparition mt-2 rounded-xl border-l-4 border-oracle bg-zinc-50 p-4 dark:bg-zinc-800/60" key={choix} data-detail>
      <b>{n.nom}.</b> {n.role}<div className="doux mt-1 text-sm">Valeur réelle : {details[choix]}</div></div>}
  </div>
}
