import { CheckCircle2, CircleAlert, DatabaseZap, ListChecks, TriangleAlert, Users, Workflow, XCircle } from 'lucide-react'
import { BoutonOp, Commande, Entete, Journal, SensErreurs, useApp } from '../ui'
import { accents, groupeDe, heureDe } from '../outils'
import Fichier from '../Fichier'

export default function Panne() {
  const { etat: e, catalogue, empechements } = useApp()
  const enPanne = e.phase === 'panne'
  const apresRecuperation = !!e.fichiers?.panne && e.phase === 'normal'
  const conditions: [string, boolean][] = [
    [`Conteneur ${catalogue.conteneur} démarré`, !!e.conteneur?.actif], ['Base en mode ARCHIVELOG', e.base?.log_mode === 'ARCHIVELOG'],
    ['Datafile attendu : tbs_rman01.dbf du laboratoire', !!e.datafile?.nom.endsWith('/XEPDB1/tbs_rman01.dbf')],
    ['Sauvegarde de niveau 0 de ce fichier', !!e.niveaux?.includes(0)], ['Sauvegarde de niveau 1 de ce fichier', !!e.niveaux?.includes(1)],
    ['Tablespace en ligne', e.phase === 'normal'], ['Aucune ancienne copie .PANNE', !e.fichiers?.panne],
  ]
  const op = catalogue.operations.find(x => x.id === 'panne')!
  const reference = e.panne?.reference
  return <>
    <Entete icone={TriangleAlert} titre="Simulation de panne" texte="Renommage réversible d'un seul fichier du laboratoire, après vérifications." />
    {enPanne && <div className="apparition alerte mb-4 rounded-2xl border-[3px] border-oracle bg-red-50 p-5 dark:bg-red-950/40" data-panne>
      <div className="flex items-center gap-3 text-2xl font-bold text-oracle dark:text-red-300"><CircleAlert size={32} />PANNE : les données de TBS_RMAN sont indisponibles</div>
      <div className="titre mt-3 !text-oracle"><DatabaseZap size={15} />Erreur Oracle réelle</div>
      <p className="mt-1 rounded-lg bg-[#17161a] p-3 font-mono text-lg text-red-300">{e.erreur_clients ?? e.datafile?.erreur}</p>
      <div className="mt-2"><SensErreurs lignes={[e.erreur_clients ?? e.datafile?.erreur ?? '']} /></div></div>}
    <section className="carte"><div className="titre mb-3"><Workflow size={16} />État réel du datafile</div><Fichier />
      {e.datafile && <p className="doux mt-2 break-all font-mono text-sm">{e.datafile.nom} · fichier n° {e.datafile.num}</p>}</section>
    <div className="mt-4 grid gap-4 lg:grid-cols-2">
      <section className="carte"><div className="titre mb-3"><ListChecks size={16} />Conditions avant simulation</div>
        <ul className="space-y-2">{conditions.map(([t, ok]) => <li key={t} className="flex items-center gap-2">{ok ? <CheckCircle2 size={19} className="text-emerald-600" /> : <XCircle size={19} className="text-zinc-400" />}{t}</li>)}</ul>
        {apresRecuperation && <p className="mt-3 rounded-lg bg-amber-500/10 p-3 text-sm font-semibold text-amber-800 dark:text-amber-300" data-apres>La récupération est terminée. La copie .PANNE de cette répétition est encore là : « Réinitialiser le laboratoire » la supprime avant une nouvelle démonstration.</p>}
        <p className="doux mt-3 text-sm">Dernière sauvegarde : {e.total_sauvegardes?.derniere ?? '—'}. Les journaux sont validés au début de la simulation.</p></section>
      <section className="carte space-y-3"><Commande outil="SCRIPT" lignes={op.commandes} />
        <div className="flex flex-wrap items-center gap-2"><BoutonOp cle="panne" rouge libelle="Simuler une panne" /><BoutonOp cle="hors_ligne" libelle="Hors ligne seulement" /><BoutonOp cle="renommer" /><BoutonOp cle="erreur" />
          {apresRecuperation && <BoutonOp cle="reinitialiser" />}</div>
        {empechements.panne && <p className="text-sm font-semibold text-amber-700 dark:text-amber-400">{empechements.panne}</p>}</section>
    </div>
    {reference && <section className="carte mt-4" data-reference><div className="titre mb-3"><Users size={16} />Référence conservée : clients lus avant la panne ({reference.length}), à {heureDe(e.panne?.reference_heure ?? e.panne?.observe)}</div>
      <div className="flex flex-wrap gap-2">{reference.map(c => <span key={c.id} title={accents(c.etape)} className={`rounded-xl px-3 py-2 font-bold text-white ${groupeDe(c.id)?.fond ?? 'bg-zinc-500'}`}>{c.id} {c.nom}</span>)}</div></section>}
    <div className="mt-4"><Journal cles={['panne', 'erreur', 'renommer', 'hors_ligne']} titre="Simulation" /></div>
  </>
}
