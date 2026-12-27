import { CircleCheck, CircleDashed, FileSearch, HardDrive, ListChecks } from 'lucide-react'
import { useApp, useResultat } from './ui'
import { accents, groupeDe, heureDe } from './outils'

/** Étape 16 : tout ce qui prouve la récupération, lu dans la sortie réelle de cette démonstration ou, à défaut, dans Oracle. */
export default function VerificationFinale() {
  const { etat: e } = useApp()
  const t = useResultat(['en_ligne', 'verifier_donnees'])
  const fini = t && t.statut !== 'en cours' ? t.lignes : []
  // Une ancienne sortie ne prouve plus rien si le nombre de lignes a changé depuis.
  const sortie = fini.find(l => /^\d+ rows? selected/.test(l)), lignesLues = sortie && parseInt(sortie) === e.clients?.length ? sortie : undefined
  const interroge = !!t?.commandes.some(c => /v\$recover_file/i.test(c))
  const vide = interroge && fini.some(l => /^no rows selected/i.test(l))
  const avant = e.panne?.reference ?? [], apres = e.clients ?? []          // toujours les lignes actuelles
  const ids = [...new Set([...avant, ...apres].map(c => c.id))].sort((a, b) => a - b)
  const enLigne = e.tablespace?.statut === 'ONLINE'
  const memes = ids.filter(i => { const a = avant.find(c => c.id === i), b = apres.find(c => c.id === i); return a && b && a.nom === b.nom && a.etape === b.etape }).length
  const tuile = (Icone: typeof HardDrive, titre: string, valeur: string, source: string, ok: boolean) =>
    <div className={`rounded-xl border px-3 py-1.5 ${ok ? 'border-emerald-600/40 bg-emerald-500/10' : 'border-zinc-300 dark:border-zinc-600'}`}>
      <div className="doux flex items-center gap-1.5 text-xs font-semibold"><Icone size={14} />{titre}</div>
      <div className={`font-mono font-bold ${ok ? 'text-emerald-700 dark:text-emerald-300' : ''}`}>{valeur}</div><div className="doux text-[0.7rem]">{source}</div></div>
  return <div className="space-y-2" data-verification-finale>
    <div className="grid grid-cols-3 gap-2">
      {tuile(HardDrive, 'Tablespace TBS_RMAN', e.tablespace?.statut ?? 'non créé', 'lu maintenant dans Oracle', enLigne)}
      {tuile(ListChecks, 'Table CLIENTS', lignesLues ?? (e.clients ? `${e.clients.length} lignes lues` : 'illisible'), lignesLues ? 'sortie SQL*Plus' : 'lu par l’application', !!e.clients && e.clients.length === 6)}
      {tuile(FileSearch, 'V$RECOVER_FILE', vide ? 'no rows selected' : `${e.a_recuperer ?? '—'} fichier à récupérer`, vide ? 'sortie SQL*Plus' : 'lu par l’application', e.a_recuperer === 0)}
    </div>
    <table className="w-full text-left text-[0.9rem]" data-avant-apres><thead><tr className="doux text-xs"><th className="pb-0.5">N°</th><th>Avant la panne</th><th>Après la récupération</th><th></th></tr></thead>
      <tbody>{ids.map(i => { const a = avant.find(c => c.id === i), b = apres.find(c => c.id === i), ok = !!a && !!b && a.nom === b.nom && a.etape === b.etape
        return <tr key={i} className="border-t border-zinc-200 dark:border-zinc-700"><td className="py-0.5"><span className={`mr-1.5 inline-block h-2.5 w-2.5 rounded-full ${groupeDe(i)?.fond ?? 'bg-zinc-400'}`} />{i}</td>
          <td>{a ? <><b>{a.nom}</b> <span className="doux">{accents(a.etape)}</span></> : '—'}</td><td>{b ? <><b>{b.nom}</b> <span className="doux">{accents(b.etape)}</span></> : '—'}</td>
          <td className={ok ? 'text-emerald-600 dark:text-emerald-400' : 'doux'}>{ok ? <CircleCheck size={16} aria-label="identique" /> : <CircleDashed size={16} aria-label="pas comparé" />}</td></tr> })}</tbody></table>
    <p className="text-sm font-semibold" data-conclusion>{e.comparaison?.modifie ? <span className="text-amber-700 dark:text-amber-300">Données modifiées depuis la vérification de {heureDe(e.verification?.heure)} : {memes} lignes identiques sur {avant.length} maintenant.</span>
      : e.verification && e.phase === 'normal' ? <span className="text-emerald-700 dark:text-emerald-300">Comparaison avant / après : {memes} lignes identiques sur {avant.length}. Récupération RMAN prouvée.</span>
        : e.manques?.length ? <span className="text-amber-700 dark:text-amber-300">{memes} lignes identiques sur {avant.length}, mais récupération pas prouvée : {e.manques.join(' ; ')}.</span>
          : avant.length ? 'Comparaison en attente : tablespace pas encore vérifié.' : 'La comparaison apparaît après une panne.'}</p>
  </div>
}
