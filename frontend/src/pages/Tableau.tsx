import { Bar, BarChart, CartesianGrid, Cell, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { Archive, BarChart3, Clock, Container, Database, FileStack, HardDrive, History, LayoutDashboard, Network, RefreshCw, Save, Users, LucideIcon } from 'lucide-react'
import { api, octets } from '../api'
import { Badge, Entete, Ton, useApp } from '../ui'
import { dateDe, heureDe, nombre } from '../outils'
import Architecture from '../Architecture'

const phases: Record<string, [Ton, string]> = {
  absent: ['gris', 'Non créé'], normal: ['vert', 'En ligne'], hors_ligne: ['orange', 'Hors ligne'],
  panne: ['rouge', 'Panne'], restaure: ['orange', 'À récupérer'], recupere: ['orange', 'À remettre en ligne'],
}

export default function Tableau() {
  const { etat: e, signaler, catalogue } = useApp()
  const up = !!e.base && !e.erreur
  const phase = phases[e.phase ?? ''] ?? ['gris', 'Inconnu']
  const depuis = e.datafile?.cree
  const demo = depuis ? (e.sauvegardes ?? []).filter(s => s.fin >= depuis) : []
  const tailles = [...(e.sauvegardes ?? [])].slice(0, 14).reverse().map(s => ({ nom: '#' + s.id, Mo: Math.round(s.octets / 104857.6) / 10, tag: s.tag, fin: s.fin, demo: !!depuis && s.fin >= depuis }))
  const restauration = e.historique?.find(h => h.operation.startsWith('RESTORE') && !h.operation.includes('VALIDATE'))

  const tuile = (Icone: LucideIcon, titre: string, valeur: string, detail: string, ton: Ton) => {
    const c = { vert: 'bg-emerald-500/10 text-emerald-600 dark:text-emerald-400', rouge: 'bg-red-500/15 text-red-600 dark:text-red-400', orange: 'bg-amber-500/15 text-amber-600 dark:text-amber-400', gris: 'bg-zinc-500/10 text-zinc-500', bleu: 'bg-sky-500/10 text-sky-600 dark:text-sky-400' }[ton]
    return <div className="carte flex items-start gap-4 !p-4" key={titre}><span className={'rounded-xl p-3 ' + c}><Icone size={26} /></span>
      <div className="min-w-0"><div className="titre !text-[0.72rem]">{titre}</div><div className="mt-0.5 text-[1.7rem] font-bold leading-tight tracking-tight">{valeur}</div><div className="doux break-words text-sm leading-snug">{detail}</div></div></div>
  }
  const parts = [['BACKUP PIECE', 'Sauvegardes', 'bg-oracle'], ['ARCHIVED LOG', 'Journaux archivés', 'bg-g1']] as const
  const pctTotal = e.fra ? 100 * e.fra.utilise / e.fra.limite : 0
  const pct = (t: string) => e.fra_detail?.find(x => x.type === t)?.pct ?? 0
  const autres = Math.max(0, pctTotal - pct('BACKUP PIECE') - pct('ARCHIVED LOG'))

  return <>
    <Entete icone={LayoutDashboard} titre="Tableau de bord" texte="Supervision en direct du laboratoire RMAN.">
      <span className="doux flex items-center gap-2 text-sm" data-actualisation><RefreshCw size={15} />Dernière actualisation : <b>{heureDe(e.heure_base)}</b> (heure locale)</span>
    </Entete>
    {!e.conteneur?.actif && <div className="carte mb-4 flex items-center justify-between !border-oracle"><span>Le conteneur {catalogue.conteneur} n'est pas démarré.</span>
      <button className="btn-rouge" onClick={() => api('/api/conteneur/demarrer', 'POST').catch(x => signaler(x.message))}>Démarrer le conteneur</button></div>}
    <div className="grid grid-cols-2 gap-4 xl:grid-cols-4">
      {tuile(Container, 'Conteneur Docker', e.conteneur?.actif ? 'Démarré' : 'Arrêté', catalogue.conteneur + ' · ' + (e.conteneur?.sante ?? '—'), e.conteneur?.actif ? 'vert' : 'rouge')}
      {tuile(Database, 'Instance Oracle', e.instance?.statut ?? 'Indisponible', e.instance ? `${e.instance.nom} ${e.instance.version} · XEPDB1 ${e.pdb?.open_mode}` : e.erreur ?? '', e.instance?.statut === 'OPEN' ? 'vert' : 'rouge')}
      {tuile(Archive, 'Journalisation', e.base?.log_mode ?? '—', e.archives ? `${e.archives.nombre} journaux archivés` : '—', e.base?.log_mode === 'ARCHIVELOG' ? 'vert' : 'orange')}
      {tuile(FileStack, 'Tablespace TBS_RMAN', up ? phase[1] : '—', e.datafile ? `tbs_rman01.dbf · fichier n° ${e.datafile.num}` : 'aucun fichier', up ? phase[0] : 'gris')}
      {tuile(Users, 'Clients', e.clients ? String(e.clients.length) : e.table_clients ? 'Illisibles' : '—', e.erreur_clients ?? (e.table_clients ? 'RMAN_DEMO.CLIENTS' : 'table non créée'), e.erreur_clients ? 'rouge' : 'bleu')}
      {tuile(Save, 'Démonstration actuelle', depuis ? String(demo.length) + (demo.length === 60 ? '+' : '') : '—', depuis ? 'sauvegardes depuis la création de TBS_RMAN' : 'aucune démonstration en cours', 'bleu')}
      {tuile(History, 'Historique total', e.total_sauvegardes ? nombre(e.total_sauvegardes.nombre) : '—', octets(e.total_sauvegardes?.octets) + ' de sauvegardes conservées', 'gris')}
      {tuile(Clock, 'Dernière sauvegarde', heureDe(e.total_sauvegardes?.derniere), dateDe(e.total_sauvegardes?.derniere).slice(0, 10), 'gris')}
    </div>

    <section className="carte mt-4"><div className="titre mb-3"><Network size={16} />Architecture en direct — cliquez sur un élément ; les flux s'animent pendant les opérations réelles</div><Architecture /></section>

    <div className="mt-4 grid gap-4 xl:grid-cols-5">
      <section className="carte xl:col-span-2"><div className="titre"><HardDrive size={16} />Fast Recovery Area</div>
        <div className="mt-4 flex items-end gap-3"><span className="text-5xl font-bold tracking-tight">{pctTotal.toFixed(1)} %</span><span className="doux pb-1">occupés</span>
          <span className="ml-auto"><Badge ton={pctTotal < 70 ? 'vert' : pctTotal < 85 ? 'orange' : 'rouge'}>{pctTotal < 70 ? 'Espace suffisant' : pctTotal < 85 ? 'À surveiller' : 'Presque pleine'}</Badge></span></div>
        <div className="relative mt-4 flex h-6 gap-0.5 overflow-hidden rounded-lg bg-zinc-200 dark:bg-zinc-700" data-fra>
          {parts.map(([t, , c]) => <div key={t} className={c + ' h-full transition-all duration-700'} style={{ width: pct(t) + '%' }} />)}
          <div className="h-full bg-zinc-500" style={{ width: autres + '%' }} />
          <div className="absolute inset-y-0 left-[85%] w-0.5 bg-amber-500" title="Seuil d'alerte : 85 %" />
        </div>
        <ul className="mt-4 space-y-1.5 text-sm">{[...parts.map(([t, n, c]) => [n, c, pct(t)] as const), ['Autres', 'bg-zinc-500', autres] as const].map(([n, c, p]) =>
          <li key={n} className="flex items-center gap-2"><span className={'h-3 w-3 rounded-sm ' + c} />{n}<span className="doux ml-auto">{p.toFixed(1)} %</span></li>)}
          <li className="flex justify-between border-t border-zinc-200 pt-2 font-semibold dark:border-zinc-700"><span>{octets(e.fra?.utilise)} utilisés</span><span>{e.fra ? octets(e.fra.limite - e.fra.utilise) : '—'} libres sur {octets(e.fra?.limite)}</span></li></ul></section>
      <section className="carte xl:col-span-3"><div className="flex flex-wrap items-center justify-between gap-2"><div className="titre"><BarChart3 size={16} />Dernières sauvegardes (Mo)</div>
        <div className="flex gap-4 text-sm"><span className="flex items-center gap-1.5"><span className="h-3 w-3 rounded-sm bg-oracle" />Démonstration actuelle</span><span className="flex items-center gap-1.5"><span className="h-3 w-3 rounded-sm bg-zinc-400" />Historique</span></div></div>
        <div className="mt-3 h-64"><ResponsiveContainer><BarChart data={tailles} barCategoryGap={4}><CartesianGrid vertical={false} stroke="#8884" /><XAxis dataKey="nom" stroke="#888" fontSize={12} tickLine={false} /><YAxis stroke="#888" fontSize={12} width={40} tickLine={false} axisLine={false} />
          <Tooltip cursor={{ fill: '#8882' }} contentStyle={{ background: '#17161a', border: 'none', borderRadius: 10, color: '#eee' }} itemStyle={{ color: '#eee' }} labelFormatter={(_, p) => p[0] ? `${p[0].payload.tag} · ${p[0].payload.fin}` : ''} />
          <Bar dataKey="Mo" radius={[4, 4, 0, 0]} isAnimationActive={false}>{tailles.map((t, i) => <Cell key={i} fill={t.demo ? '#C74634' : '#9ca3af'} />)}</Bar></BarChart></ResponsiveContainer></div></section>
    </div>

    <section className="carte mt-4"><div className="mb-2 flex flex-wrap items-center justify-between gap-2"><div className="titre"><History size={16} />Historique RMAN (application et terminal)</div>
      <span className="doux text-sm">Dernière restauration : {restauration ? dateDe(restauration.debut) : 'aucune'}</span></div>
      <div className="max-h-80 overflow-auto"><table className="tableau"><thead><tr><th>Début</th><th>Opération</th><th>Objet</th><th>Volume</th><th>Période</th><th>Statut</th></tr></thead>
        <tbody>{e.historique?.map((h, i) => <tr key={i}><td className="whitespace-nowrap font-mono text-sm">{dateDe(h.debut)}</td><td className="font-medium">{h.operation}</td><td>{h.objet ?? '—'}</td><td>{h.octets ? octets(h.octets) : '—'}</td>
          <td className="doux text-sm">{depuis && h.debut >= depuis ? 'démonstration actuelle' : 'historique'}</td>
          <td><Badge ton={h.statut === 'COMPLETED' ? 'vert' : h.statut.startsWith('RUNNING') ? 'orange' : 'rouge'}>{h.statut}</Badge></td></tr>)}</tbody></table></div></section>
  </>
}
