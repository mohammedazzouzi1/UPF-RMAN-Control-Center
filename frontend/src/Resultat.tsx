import { ScanEye } from 'lucide-react'
import { Badge, BadgeStatut, erreurConfirmee, SensErreurs, useApp, useResultat } from './ui'
import { Sortie } from './code'
import { constat, heureDe, raisonEtape } from './outils'
import type { EtapeDemo, Travail } from './types'
import VerificationFinale from './VerificationFinale'
import AvantApres from './AvantApres'

/** « Simuler une panne » exécute plusieurs scripts : chaque étape ne montre que la partie qui la concerne. */
const PARTIES: Record<string, string[]> = { valider: ['15_valider', '15b_valider_jeux'], hors_ligne: ['20_hors_ligne'], renommer: ['21_panne'], erreur: ['22_erreur_attendue'] }
function partie(t: Travail, operation: string): string[] {
  if (t.operation !== 'panne' || !PARTIES[operation]) return t.lignes
  const titre = /^=+ (\S+)\.\w+ =+$/
  let garde = false
  return t.lignes.filter(l => { const m = l.match(titre)?.[1]; if (m) garde = PARTIES[operation].includes(m); return garde && !m })
}

/** Résultat de la démonstration en cours : la sortie de l'application et les faits lus dans Oracle. Jamais la référence ni un ancien résultat. */
export default function ResultatDirect({ x, classe = 'max-h-56', plein = false }: { x: EtapeDemo; classe?: string; plein?: boolean }) {
  const { etat: e } = useApp()
  const propre = useResultat([x.operation]), panne = useResultat(PARTIES[x.operation] ? ['panne'] : [])
  const t = [propre, panne].filter((v): v is Travail => !!v).sort((a, b) => b.debut.localeCompare(a.debut))[0]
  const lignes = t ? partie(t, x.operation) : []
  const etapeErreur = x.operation === 'erreur' || x.operation === 'v3_erreur'
  const faits = constat(x.numero, e)
  // Panne provoquée dans un terminal : les erreurs viennent du journal d'alerte d'Oracle et de la lecture faite par l'application.
  const erreurs = (e.scenario === 'entreprise' ? e.v3?.panne : e.panne)?.erreurs, observees = [...(erreurs?.en_ligne?.lignes ?? []), ...(erreurs?.lecture?.lignes ?? [])]
  const erreurLue = etapeErreur && !t && !!erreurs?.en_ligne
  const raison = raisonEtape(x.numero, e)
  return <div className={plein ? 'flex h-full min-h-0 flex-col gap-2' : 'space-y-2'} data-resultat-direct>
    <div className="flex flex-wrap items-center gap-2"><span className="titre"><ScanEye size={15} />Résultat de la session actuelle</span>
      {t && (etapeErreur ? <BadgeStatut t={t} lignes={lignes} /> : <Badge ton={t.statut === 'réussie' ? 'vert' : t.statut === 'échec' ? 'rouge' : 'orange'}>{t.statut}</Badge>)}
      {erreurLue && <Badge ton="orange">Erreur attendue confirmée</Badge>}
      {t && <span className="doux text-sm">{t.operation !== x.operation && `${t.titre} · `}{heureDe(t.debut)}{t.duree != null && ` · ${t.duree} s`}</span>}</div>
    {x.operation === 'v3_comparer' ? <AvantApres compact /> : x.operation === 'en_ligne' ? <VerificationFinale />
      : <ul className="rounded-xl border border-emerald-600/30 bg-emerald-500/5 px-3 py-2" title={`Lu dans Oracle à ${heureDe(e.heure_base)}`}>{faits.map(([k, v]) => <li key={k} className="flex flex-wrap gap-x-2"><span className="doux">{k} :</span><b className="break-all">{v}</b></li>)}</ul>}
    {raison && <p className="rounded-xl border border-amber-500/40 bg-amber-500/10 px-3 py-1.5 text-sm" data-raison><b>À confirmer :</b> {raison}.</p>}
    {etapeErreur && <SensErreurs lignes={t && erreurConfirmee(t.operation, lignes) ? lignes : observees} />}
    {t ? <Sortie lignes={lignes} attendues={etapeErreur} versErreur={etapeErreur} className={plein ? '' : classe} plein={plein} />
      : <p className="doux text-sm">Pas exécutée depuis l'application pendant cette démonstration. Si vous l'avez tapée dans un terminal, sa sortie est dans ce terminal ; les faits ci-dessus sont lus dans Oracle.</p>}
  </div>
}
