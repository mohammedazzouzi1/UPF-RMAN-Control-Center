import { useState } from 'react'
import { History, Search, SquareTerminal, Terminal } from 'lucide-react'
import { Badge, BadgeStatut, Commande, Copier, Entete, SensErreurs, useApp, useSession } from '../ui'
import { Code, Sortie } from '../code'
import { dateDe } from '../outils'

const outils = [['', 'Tous'], ['SQL', 'SQL'], ['RMAN', 'RMAN'], ['SCRIPT', 'Docker']] as const
const statuts = [['', 'Tous les statuts'], ['réussie', 'Réussies'], ['échec', 'En échec'], ['en cours', 'En cours'], ['jamais', 'Pas encore exécutées']] as const

export default function Commandes() {
  const { catalogue, journal, travail, etat } = useApp()
  const [q, setQ] = useState(''), [outil, setOutil] = useState(''), [statut, setStatut] = useState('')
  const session = useSession()
  // « dernier » : démonstration en cours seulement. Les exécutions plus anciennes sont dans l'historique de chaque commande.
  const lignes = catalogue.operations.filter(o => o.scenario === etat.scenario).map(o => {
    const dernier = travail?.operation === o.id && travail.session === etat.session ? travail : session.find(j => j.operation === o.id)
    return { o, dernier, anciens: journal.filter(j => j.operation === o.id && j.id !== dernier?.id) }
  })
  const visibles = lignes.filter(({ o, dernier }) => (!outil || o.outil === outil) && (!statut || (dernier?.statut ?? 'jamais') === statut) &&
    `${o.titre} ${o.role} ${o.commandes.join(' ')} ${dernier?.lignes.join(' ') ?? ''}`.toLowerCase().includes(q.toLowerCase()))
  return <>
    <Entete icone={SquareTerminal} titre="Commandes et journaux" texte="Tout ce qu'il faut pour le mode manuel, et la trace de chaque opération lancée ici." />
    <section className="carte mb-4"><div className="titre mb-2"><Terminal size={16} />Ouvrir les fenêtres (PowerShell)</div>
      {['sqlplus / as sysdba', 'rman target /'].map(c => `docker exec -it ${catalogue.conteneur} ${c}`).map(c => <div key={c} className="mb-2 flex items-center gap-2"><Code lignes={[c]} className="flex-1 !p-2.5" /><Copier texte={c} /></div>)}
      <p className="doux text-sm">Utilisateur : SYS en SYSDBA. Validez vos insertions avec COMMIT pour qu'elles apparaissent dans l'application.</p></section>
    <section className="carte mb-4 space-y-3 !p-4">
      <div className="relative"><Search size={17} className="absolute left-3 top-2.5 text-zinc-400" /><input className="champ !pl-10" data-recherche placeholder="Rechercher dans les commandes et les journaux" value={q} onChange={x => setQ(x.target.value)} /></div>
      <div className="flex flex-wrap items-center gap-2">{outils.map(([v, n]) => <button key={n} data-filtre-outil={n} className={outil === v ? 'puce-on' : 'puce-off'} onClick={() => setOutil(v)}>{n}</button>)}
        <span className="mx-2 h-6 w-px bg-zinc-300 dark:bg-zinc-600" />{statuts.map(([v, n]) => <button key={n} data-filtre-statut={v || 'tous'} className={statut === v ? 'puce-on' : 'puce-off'} onClick={() => setStatut(v)}>{n}</button>)}
        <span className="doux ml-auto text-sm" data-compte>{visibles.length} / {lignes.length}</span></div></section>
    <div className="space-y-2">{visibles.map(({ o, dernier, anciens }) => {
      const attendue = ['erreur', 'panne', 'v3_erreur'].includes(o.id)
      const erreurs = dernier?.lignes.filter(l => /^(ORA-|SP2-|RMAN-\d)/.test(l)).length ?? 0
      return <details key={o.id} className="carte !p-4" data-commande={o.id}><summary className="flex cursor-pointer flex-wrap items-center gap-3 font-bold">{o.titre}
        <span className="rounded-md bg-zinc-100 px-2 py-0.5 text-xs font-bold dark:bg-zinc-700">{o.outil === 'SCRIPT' ? 'Docker' : o.outil}</span>
        <span className="ml-auto flex flex-wrap gap-2">{!!erreurs && <Badge ton={attendue ? 'orange' : 'rouge'}>{erreurs} {attendue ? 'erreurs attendues (voulues)' : 'erreurs imprévues'}</Badge>}
          {dernier ? <BadgeStatut t={dernier} suffixe={dernier.duree != null ? ` · ${dernier.duree} s` : ''} /> : <Badge ton="gris">pas encore dans cette démonstration</Badge>}</span></summary>
        <div className="mt-3 space-y-3"><p>{o.role}</p><Commande outil={o.outil} lignes={o.outil === 'SCRIPT' ? o.commandes.map(c => `docker exec ${catalogue.conteneur} ${c}`) : o.commandes} />
          <p className="text-sm"><b>Résultat attendu :</b> {o.attendu}</p>
          {dernier && attendue && <SensErreurs lignes={dernier.lignes} />}
          <Sortie titre={'Résultat obtenu dans cette démonstration' + (dernier ? ` — ${dateDe(dernier.debut)}` : '')} lignes={dernier?.lignes ?? []} attendues={attendue} className="max-h-72" vide="Pas encore exécutée depuis l’application pendant cette démonstration." suivre={false} />
          {!!anciens.length && <div data-historique={anciens.length}><div className="titre mb-1.5"><History size={15} />Historique : {anciens.length} exécution{anciens.length > 1 ? 's' : ''} plus ancienne{anciens.length > 1 ? 's' : ''}</div>
            <div className="space-y-1.5">{anciens.slice(0, 12).map(a => <details key={a.id} className="rounded-xl border border-dashed border-zinc-300 px-3 py-2 dark:border-zinc-600"><summary className="cursor-pointer text-sm font-semibold">{dateDe(a.debut)} — {a.session != null && a.session === etat.session ? 'cette démonstration' : 'ancienne démonstration'} — {a.statut}</summary>
              <div className="mt-2"><Sortie titre="Ancien résultat" lignes={a.lignes} attendues={attendue} className="max-h-56" suivre={false} /></div></details>)}</div></div>}
        </div></details>
    })}{!visibles.length && <p className="carte doux text-center">Aucune commande ne correspond.</p>}</div>
  </>
}
