import type { EtapeDemo, Etat, StatutEtape, Travail } from './types'
import { constatV3 } from './v3'

/** Les donnees Oracle gardent leur orthographe d'origine (scripts valides) ; seul l'affichage est accentue. */
export const accents = (s: string) => s.replace(/\bapres\b/g, 'après')
export const nombre = (n: number) => n.toLocaleString('fr-FR')
/** Écart entre l'horloge d'Oracle et l'heure du PC, en minutes, mesuré par le serveur. Les données gardent l'heure d'Oracle ; seul l'affichage est converti. */
let decalage = 0
export const reglerDecalage = (m?: number) => { if (m != null) decalage = m }
export const ecartOracle = () => decalage
export const dateDe = (s?: string | null) => !s ? '—' : !decalage ? s : new Date(Date.parse(s.replace(' ', 'T') + 'Z') - decalage * 60000).toISOString().slice(0, 19).replace('T', ' ')
export const heureDe = (s?: string | null) => s ? dateDe(s).slice(11) : '—'
export const secondes = (a?: string | null, b?: string | null) => a && b ? Math.max(0, (Date.parse(b.replace(' ', 'T')) - Date.parse(a.replace(' ', 'T'))) / 1000) : null
export const duree = (s: number | null) => s == null ? '—' : s < 60 ? `${Math.round(s)} s` : `${Math.floor(s / 60)} min ${Math.round(s % 60)} s`

export const groupes = [
  { cle: 'g1', ids: [1, 2], titre: 'Clients 1 et 2', quand: 'Avant le niveau 0', explication: 'Ils sont dans la sauvegarde de niveau 0 : RESTORE les ramène.', texte: 'text-g1', fond: 'bg-g1', bord: 'border-g1' },
  { cle: 'g2', ids: [3, 4], titre: 'Clients 3 et 4', quand: 'Avant le niveau 1', explication: 'Ils sont dans la sauvegarde de niveau 1 : RECOVER l’applique.', texte: 'text-g2', fond: 'bg-g2', bord: 'border-g2' },
  { cle: 'g3', ids: [5, 6], titre: 'Clients 5 et 6', quand: 'Après les sauvegardes', explication: 'Ils ne sont dans aucune sauvegarde : RECOVER rejoue les journaux.', texte: 'text-g3', fond: 'bg-g3', bord: 'border-g3' },
] as const
export const groupeDe = (id: number) => groupes.find(g => (g.ids as readonly number[]).includes(id))

/** Statut d'une étape, établi par le serveur sur les preuves de la démonstration en cours (backend/preuves.py). */
export const statutEtape = (n: number, e: Etat): StatutEtape => e.etapes?.[n - 1]?.statut ?? 'attente'
export const etapeValide = (n: number, e: Etat) => statutEtape(n, e) === 'validee'
export const raisonEtape = (n: number, e: Etat) => e.etapes?.[n - 1]?.raison ?? null
const codes = (l?: string[]) => [...new Set((l ?? []).map(x => x.slice(0, 9)))].join(', ')

/** Numéros des jeux de la démonstration en cours, insérés dans les commandes. Jamais ceux d'une ancienne capture. */
export const avecJeux = (cmd: string, e: Etat) => cmd.replace('{JEUX}', e.jeux?.length ? e.jeux.map(j => j.cle).join(', ') : '<n° niveau 0>, <n° niveau 1>')
  .replace('{SEQ_A}', e.v3?.sequences.length ? String(e.v3.sequences[0].sequence) : '<première>').replace('{SEQ_B}', e.v3?.sequences.length ? String(e.v3.sequences[e.v3.sequences.length - 1].sequence) : '<dernière>')

/** Faits lus maintenant dans Oracle pour une étape (utiles quand la commande a été tapée dans un terminal). */
export function constat(n: number, e: Etat): [string, string][] {
  if ((e.scenario ?? 'entreprise') === 'entreprise') return constatV3(n, e)
  const clients = e.clients ? e.clients.map(c => `${c.id} ${c.nom}`).join(' · ') : e.erreur_clients ?? 'table absente'
  const depuis = e.datafile?.cree ?? '9999'
  const sauvegarde = (tag: string) => {
    const l = (e.sauvegardes ?? []).filter(s => s.tag === tag && s.fin >= depuis)
    return l.length ? `n° ${l[0].id}, ${heureDe(l[0].fin)}, ${l[0].statut === 'A' ? 'disponible' : l[0].statut}` : 'aucune depuis la création de TBS_RMAN'
  }
  const fichier: [string, string] = ['Fichier de données', e.datafile ? (e.fichiers?.dbf ? 'présent' : 'introuvable') : 'non créé']
  const p = e.panne, err = p?.erreurs
  const relus: [string, string][] = e.controle?.length ? e.controle.map(j => [`Niveau ${j.niveau}, n° ${j.cle} (${j.etiquette})`, j.relu ? `relu en entier à ${heureDe(j.relu)}` : 'pas encore relu']) : [['Sauvegardes à relire', 'aucune pour le fichier actuel']]
  const ts: [string, string] = ['Tablespace TBS_RMAN', e.tablespace?.statut ?? 'non créé']
  return ([
    [['Mode de journalisation', e.base?.log_mode ?? '—'], ['Ouverture', e.base?.open_mode ?? '—']], [ts, fichier],
    [['Utilisateur RMAN_DEMO', e.utilisateur_demo ? 'existe' : 'absent']], [['Table CLIENTS', e.table_clients ? 'existe' : 'absente']],
    [['Clients', clients]], [['Sauvegarde DEMO_N0', sauvegarde('DEMO_N0')]], [['Clients', clients]], [['Sauvegarde DEMO_N1', sauvegarde('DEMO_N1')]], [['Clients', clients]],
    relus, [ts, fichier],
    [fichier, ['Copie tbs_rman01.PANNE', p?.renomme ? `c’est bien l’ancien fichier (constaté à ${heureDe(p.renomme)})` : e.fichiers?.panne ? 'présente, origine pas prouvée' : 'absente']],
    [['Remise en ligne', err?.en_ligne ? `refusée à ${heureDe(err.en_ligne.heure)} : ${codes(err.en_ligne.lignes)}` : 'aucun refus constaté'], ['Lecture de CLIENTS', err?.lecture ? `refusée : ${codes(err.lecture.lignes)}` : e.clients ? 'possible' : e.erreur_clients ?? '—'], fichier],
    [['RESTORE', e.panne?.restore ? `terminé, début ${heureDe(e.panne.restore)}` : 'pas encore'], fichier],
    [['RECOVER', e.panne?.recover ? `terminé, début ${heureDe(e.panne.recover)}` : 'pas encore'], ts],
    [ts, ['Clients', clients], ['Fichiers à récupérer', String(e.a_recuperer ?? '—')]],
  ] as [string, string][][])[n - 1] ?? []
}

/** Prochaine action, déduite de l'état réel : la première étape pas encore validée. */
export function prochaine(e: Etat, demo: EtapeDemo[]): string {
  if (!e.base || e.erreur) return 'Attendre que la base Oracle réponde.'
  const doute = e.etapes?.filter(x => x.statut === 'a_confirmer') ?? []
  const v3 = (e.scenario ?? 'entreprise') === 'entreprise'
  if (v3 && e.v3?.identite) return `Aucune action : ${e.v3.identite}.`
  if (v3 && e.v3?.bilan.modifie) return 'Données modifiées depuis la vérification : relancer la comparaison ou ouvrir une nouvelle démonstration.'
  if (v3 && !e.prochaine) return doute.length ? `Reprise vérifiée ; étape ${doute.map(x => x.numero).join(', ')} à confirmer.` : 'Reprise prouvée. Ouvrir une nouvelle démonstration pour recommencer.'
  if (e.comparaison?.modifie) return 'Données modifiées depuis la vérification. Réinitialiser le laboratoire pour une nouvelle démonstration.'
  if (!e.prochaine) return doute.length ? `Récupération vérifiée ; étape ${doute.map(x => x.numero).join(', ')} à confirmer. Réinitialiser avant d’en recommencer une.` : 'Démonstration terminée. Réinitialiser le laboratoire avant d’en recommencer une.'
  const x = demo[e.prochaine - 1]
  if (!v3 && x.numero === 16 && e.phase === 'normal') return `Récupération pas encore prouvée : ${e.manques?.join(' ; ') || 'vérifier l’intégrité des données'}.`
  return `Étape ${x.numero} : ${x.titre}.`
}

export type Flux_ = { sauvegarde: boolean; archive: boolean; validation: boolean; restore: boolean; recover: boolean }
/** Quelle opération RMAN tourne réellement (application ou terminal). */
export function activite(e: Etat, t: Travail | null): Flux_ {
  const app = t?.statut === 'en cours' ? t.operation : ''
  const op = e.rman_operation?.operation ?? ''
  const validation = app === 'valider' || app === 'panne' || op.includes('VALIDATE')
  return {
    sauvegarde: ['complete', 'niveau0', 'niveau1', 'niveau1c', 'archives', 'controlfile'].includes(app) || op.startsWith('BACKUP'),
    archive: app === 'archives' || app === 'complete' || (op.startsWith('BACKUP') && e.rman_operation?.objet === 'ARCHIVELOG'),
    validation, restore: app === 'restore' || (op.startsWith('RESTOR') && !validation), recover: app === 'recover' || op.startsWith('RECOVER'),
  }
}
