import { createContext, useContext, useEffect, ReactNode } from 'react'
import { Loader2, Play, SquareTerminal, X, LucideIcon } from 'lucide-react'
import type { Catalogue, Flux, Travail } from './types'
import { Code, Copier, Sortie } from './code'
import { dateDe, raisonEtape, statutEtape } from './outils'
export { Copier } from './code'

export type Ctx = Flux & { catalogue: Catalogue; manuel: boolean; journal: Travail[]; lancer: (cle: string) => void; signaler: (m: string) => void }
export const Contexte = createContext<Ctx>(null as unknown as Ctx)
export const useApp = () => useContext(Contexte)

/** Opérations de la démonstration en cours seulement (numéro de session donné par le serveur). Les autres restent dans l'historique. */
export function useSession(): Travail[] {
  const { journal, etat } = useApp()
  return etat.session == null ? [] : journal.filter(j => j.session === etat.session)
}
/** Dernière exécution, dans la démonstration en cours, de l'une des opérations demandées. Jamais un ancien résultat. */
export function useResultat(cles: string[]): Travail | null {
  const { travail, etat } = useApp()
  const session = useSession()
  if (travail && cles.includes(travail.operation) && travail.session != null && travail.session === etat.session) return travail
  return session.find(j => cles.includes(j.operation)) ?? null
}

export type Ton = 'vert' | 'rouge' | 'orange' | 'gris' | 'bleu'
const tons: Record<Ton, string> = {
  vert: 'bg-emerald-100 text-emerald-900 ring-emerald-600/20 dark:bg-emerald-500/15 dark:text-emerald-300',
  rouge: 'bg-red-100 text-red-900 ring-red-600/20 dark:bg-red-500/20 dark:text-red-300',
  orange: 'bg-amber-100 text-amber-900 ring-amber-600/20 dark:bg-amber-500/15 dark:text-amber-300',
  gris: 'bg-zinc-100 text-zinc-700 ring-zinc-500/20 dark:bg-zinc-700/50 dark:text-zinc-300',
  bleu: 'bg-sky-100 text-sky-900 ring-sky-600/20 dark:bg-sky-500/15 dark:text-sky-300',
}
export const Badge = ({ ton, children }: { ton: Ton; children: ReactNode }) =>
  <span className={`inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 text-xs font-semibold ring-1 ring-inset ${tons[ton]}`}><span className="h-1.5 w-1.5 rounded-full bg-current" />{children}</span>

export const BadgeEtape = ({ n }: { n: number }) => {
  const { etat } = useApp(), s = statutEtape(n, etat)
  return <span title={raisonEtape(n, etat) ?? undefined} data-statut-etape={s}><Badge ton={s === 'validee' ? 'vert' : s === 'a_confirmer' ? 'orange' : 'gris'}>{s === 'validee' ? 'Validée' : s === 'a_confirmer' ? 'À confirmer' : 'En attente'}</Badge></span>
}
export const Entete = ({ titre, texte, icone: Icone, children }: { titre: string; texte: string; icone: LucideIcon; children?: ReactNode }) =>
  <header className="mb-6 flex flex-wrap items-center justify-between gap-4">
    <div className="flex items-center gap-4"><span className="rounded-2xl bg-oracle/10 p-3 text-oracle dark:bg-oracle/20 dark:text-oracle-clair"><Icone size={28} /></span>
      <div><h1 className="text-3xl font-bold tracking-tight">{titre}</h1><p className="doux mt-0.5">{texte}</p></div></div>{children}
  </header>

export const libelleOutil = (o: string) => o === 'RMAN' ? 'Commande RMAN' : o === 'SQL' ? 'Commande SQL*Plus' : o === 'PS' ? 'Commande PowerShell' : 'Script du laboratoire (Docker)'
export const Commande = ({ lignes, outil, className = 'max-h-48' }: { lignes: string[]; outil: string; className?: string }) =>
  <div>
    <div className="mb-1.5 flex items-center justify-between gap-2"><span className="titre"><SquareTerminal size={15} />{libelleOutil(outil)}</span><Copier texte={lignes.join('\n')} /></div>
    <Code lignes={lignes} className={className} />
  </div>

export function BoutonOp({ cle, rouge, libelle }: { cle: string; rouge?: boolean; libelle?: string }) {
  const { catalogue, empechements, travail, manuel, lancer } = useApp()
  const o = catalogue.operations.find(x => x.id === cle)!
  const enCours = travail?.statut === 'en cours'
  const refus = manuel ? 'Mode manuel : exécutez la commande dans le terminal.' : enCours ? 'Une opération est en cours.' : empechements[cle]
  return <button data-op={cle} className={rouge ? 'btn-rouge' : 'btn'} disabled={!!refus} title={refus ?? o.role} onClick={() => lancer(cle)}>
    {enCours && travail?.operation === cle ? <Loader2 size={16} className="animate-spin" /> : <Play size={15} />}{libelle ?? o.titre}</button>
}

/** Une erreur volontaire réellement obtenue n'est pas une « réussite » : elle est annoncée comme erreur attendue. */
export const erreurConfirmee = (operation: string, lignes: string[]) => ['erreur', 'panne', 'v3_erreur'].includes(operation) && lignes.some(l => /^ORA-01157/.test(l))
export const BadgeStatut = ({ t, lignes = t.lignes, suffixe = '' }: { t: Travail; lignes?: string[]; suffixe?: string }) =>
  t.statut === 'réussie' && erreurConfirmee(t.operation, lignes) ? <Badge ton="orange">Erreur attendue confirmée{suffixe}</Badge> : <Badge ton={tonStatut(t.statut)}>{t.statut}{suffixe}</Badge>
const SENS: [string, string][] = [
  ['ORA-01157', 'Oracle ne peut pas ouvrir le fichier de données : il ne le trouve plus.'],
  ['ORA-01110', 'Oracle précise quel fichier est concerné.'],
  ['ORA-00376', 'Le fichier est illisible, donc la requête ne peut pas répondre.'],
]
export function SensErreurs({ lignes }: { lignes: string[] }) {
  const vus = SENS.filter(([c]) => lignes.some(l => l.includes(c)))
  if (!vus.length) return null
  return <ul className="space-y-0.5 rounded-xl border border-amber-500/40 bg-amber-500/10 px-3 py-2 text-sm" data-sens>{vus.map(([c, t]) => <li key={c}><b className="font-mono text-amber-800 dark:text-amber-300">{c}</b> : {t}</li>)}</ul>
}

export const tonStatut = (s: string): Ton => s === 'réussie' ? 'vert' : s === 'échec' ? 'rouge' : 'orange'
/** Journal d'une opération précise de la démonstration en cours ; jamais celui d'une autre opération ni d'une ancienne démonstration. */
export function Journal({ cles, titre }: { cles: string[]; titre?: string }) {
  const { journal, etat } = useApp()
  const t = useResultat(cles)
  if (!t) {
    const ancien = journal.some(j => cles.includes(j.operation))
    return <section className="carte doux flex items-center gap-3 text-sm" data-journal="vide"><SquareTerminal size={18} /><span>{titre ? titre + ' : ' : ''}pas encore exécutée dans l’application pendant cette démonstration. Le résultat réel s’affichera ici.
      {ancien && <> Les résultats des anciennes démonstrations sont dans <a className="font-semibold underline" href="#commandes">Commandes et journaux</a>.</>}</span></section>
  }
  const voulue = erreurConfirmee(t.operation, t.lignes)
  return <section className="carte apparition space-y-3" data-statut={t.statut} data-journal={t.operation}>
    <div className="flex flex-wrap items-center gap-3">
      <h2 className="text-lg font-bold">{t.titre}</h2><BadgeStatut t={t} />
      {(etat.comparaison?.modifie || etat.v3?.bilan.modifie) && t.statut === 'réussie' && ['en_ligne', 'verifier_donnees', 'v3_en_ligne', 'v3_comparer'].includes(t.operation) && <Badge ton="orange">avant la modification des données</Badge>}
      {t.statut === 'en cours' && <Loader2 size={16} className="animate-spin text-oracle" />}
      <span className="doux ml-auto text-sm">{dateDe(t.debut)}{t.duree != null && ` · ${t.duree} s`}{t.octets != null && ` · ${(t.octets / 1048576).toFixed(1)} Mo ajoutés`}</span>
    </div>
    {voulue && <SensErreurs lignes={t.lignes} />}
    <Sortie lignes={t.lignes} attendues={['erreur', 'panne', 'v3_erreur'].includes(t.operation)} className="max-h-96" />
  </section>
}

export function Modale({ titre, children, onFermer, onValider, valider, danger }: { titre: string; children: ReactNode; onFermer: () => void; onValider: () => void; valider: string; danger?: boolean }) {
  useEffect(() => { const f = (e: KeyboardEvent) => e.key === 'Escape' && onFermer(); addEventListener('keydown', f); return () => removeEventListener('keydown', f) }, [onFermer])
  return <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 p-4 backdrop-blur-sm" role="dialog" aria-modal="true">
    <form className="carte apparition max-h-full w-full max-w-xl overflow-auto" onSubmit={e => { e.preventDefault(); onValider() }}>
      <div className="mb-3 flex items-center justify-between"><h2 className="text-xl font-bold">{titre}</h2><button type="button" className="btn !p-1.5" onClick={onFermer} aria-label="Fermer"><X size={16} /></button></div>
      {children}
      <div className="mt-5 flex justify-end gap-2"><button type="button" className="btn" onClick={onFermer}>Annuler</button><button type="submit" className={danger ? 'btn-rouge' : 'btn'} data-valider>{valider}</button></div>
    </form>
  </div>
}
