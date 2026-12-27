import type { Etat } from './types'
import { heureDe } from './outils'

export type LigneFacture = { id: number; code: string; nom: string | null; quantite: number; prix: string; montant: string }
export type Facture = { numero: string; date: string; client: number | null; pays: string; genre: string; lot: string; montant: string; lignes: LigneFacture[] }
export type TableauV3 = {
  lignes: number; ventes: string; retours: string; net: string; factures: number; annulations: number; ajustements: number; clients: number; produits: number; sans_client: number; derniere: string
  jours: { jour: string; ventes: string; retours: string; lot: string }[]; lots: { lot: string; lignes: number; factures: number; net: string }[]
  produits_tete: { code: string; nom: string | null; net: string; unites: number }[]; pays: { pays: string; net: string; factures: number }[]; temoin: Facture | null
}
export type Photo = { session: number; heure: string; scn: number; tables: Record<string, { lignes: number; sha256: string }>; totaux: { lignes: number; factures: number; ventes: string; retours: string; net: string }; temoin: { numero: string; lignes: number; montant: string } }
export type CompteTable = { reference: number; identiques: number; modifiees: number; manquantes: number; ajoutees: number }
export type ComparaisonV3 = { session: number; heure: string; differences: number; tables: Record<string, CompteTable> }
type Import = { session: number; heure: string; scn: number; clients: number; produits: number; factures: number; lignes: number }
type PanneV3 = { observe: string; perdu: boolean; renomme?: string; retour?: string; restore?: string; restore_fin?: string; recover?: string; recover_fin?: string; erreurs?: { lecture?: { heure: string; lignes: string[] }; en_ligne?: { heure: string; lignes: string[] } } }
export type EtatV3 = {
  identite: string | null; tablespace: { nom: string; statut: string } | null; datafile: { num: number; nom: string; octets: number } | null; fichiers: { dbf: boolean; panne: boolean }; a_recuperer: number | null
  session: { id: number; debut: string; scn: number } | null; imports: Record<string, Import> | null; panne: PanneV3 | null; manques: string[]
  jeux: { cle: number; niveau: number; etiquette: string; octets: number; fin: string; relu: string | null }[]; sequences: { sequence: number; relu: string | null }[]
  reference: Photo | null; apres: Photo | null; comparaison: ComparaisonV3 | null; verification: { heure: string; comparaison: ComparaisonV3 } | null
  bilan: { objectifs: { rpo: string; rto: number }; detection: string | null; remise_en_ligne: string | null; verification: string | null; duree_indisponible: number | null; duree_totale: number | null; restore: number | null; recover: number | null; perte: Record<string, number> | null; differences: number | null; modifie: boolean }
  tableau: TableauV3 | null; lu: string | null; dernier: { heure: string; tableau: TableauV3 } | null
}
export const LOTS = {
  A: { nom: 'Lot A', periode: 'Déc. 2010 → oct. 2011', ou: 'dans le niveau 0', fond: 'bg-g1', texte: 'text-g1', bord: 'border-g1', couleur: 'var(--g1)' },
  B: { nom: 'Lot B', periode: 'Novembre 2011', ou: 'dans le niveau 1', fond: 'bg-g2', texte: 'text-g2', bord: 'border-g2', couleur: 'var(--g2)' },
  C: { nom: 'Lot C', periode: 'Décembre 2011', ou: 'dans aucune sauvegarde : seulement dans les journaux', fond: 'bg-g3', texte: 'text-g3', bord: 'border-g3', couleur: 'var(--g3)' },
} as const
export type Taux = { taux: string; source: string; adresse: string; date_cours: string; consulte_le: string }
let TAUX: Taux | null = null
/** Taux fixe envoyé par le serveur (donnees/taux_mad.json) : une seule source pour toute l'application. */
export const reglerTaux = (t: Taux) => { TAUX = t }
export const taux = () => TAUX
/** Centimes de MAD, calculés en entiers : la valeur GBP exacte (3 décimales) est convertie et arrondie une seule fois. */
export function centimes(gbp: string | number): bigint {
  if (!TAUX) return 0n
  const p = BigInt(Math.round(Number(gbp) * 1000)) * BigInt(Math.round(Number(TAUX.taux) * 100)), a = p < 0n ? -p : p, c = (a + 500n) / 1000n
  return p < 0n ? -c : c
}
/** 1250000 → « 1 250 000,00 MAD » */
export const mad = (gbp: string | number) => TAUX ? (Number(centimes(gbp)) / 100).toLocaleString('fr-FR', { minimumFractionDigits: 2, maximumFractionDigits: 2 }) + '\u00a0MAD' : '—'
export const jourFr = (s: string) => s.slice(0, 10).split('-').reverse().join('/')

const codes = (l?: string[]) => [...new Set((l ?? []).map(x => x.slice(0, 9)))].join(', ')
/** Faits lus maintenant pour une étape du mode Entreprise. */
export function constatV3(n: number, e: Etat): [string, string][] {
  const v = e.v3; if (!v) return []
  const nb = (x: number) => x.toLocaleString('fr-FR'), p = v.panne, err = p?.erreurs
  const lot = (l: string): [string, string] => { const i = v.imports?.[l]; return [`Lot ${l}`, i ? `${nb(i.factures)} factures, ${nb(i.lignes)} lignes, validé à ${heureDe(i.heure)}` : 'pas encore chargé'] }
  const jeu = (k: number): [string, string] => { const j = v.jeux.filter(x => x.niveau === k).pop(); return [`Niveau ${k} de cette session`, j ? `n° ${j.cle}, ${(j.octets / 1048576).toFixed(1)} Mo, terminé à ${heureDe(j.fin)}` : 'aucun'] }
  const relu = (h: string | null) => h ? `relu à ${heureDe(h)}` : 'pas encore relu'
  const ts: [string, string] = ['Tablespace TBS_VENTES', v.tablespace?.statut ?? 'non créé'], fic: [string, string] = ['Fichier ventes01.dbf', v.fichiers.dbf ? 'présent' : 'introuvable']
  const t = v.tableau?.temoin, temoin: [string, string] = ['Facture 581587', t ? `${t.lignes.length} lignes, ${mad(t.montant)}` : v.tableau ? 'pas encore enregistrée' : 'indisponible']
  return [
    [['Journalisation', e.base?.log_mode ?? '—'], ['Laboratoire V3', v.identite ?? 'conteneur, volumes et base vérifiés'], lot('A')], [jeu(0)], [lot('B')], [jeu(1), jeu(0)],
    [lot('C'), temoin, ['Journaux nécessaires', v.sequences.length ? `${v.sequences.length > 1 ? 'séquences' : 'séquence'} ${v.sequences.map(s => s.sequence).join(', ')}, ${v.sequences.length > 1 ? 'archivées' : 'archivée'}` : 'pas encore archivés']],
    [['Référence', v.reference ? `${nb(v.reference.tables.lignes.lignes)} lignes figées à ${heureDe(v.reference.heure)}` : 'pas encore figée'], ['Empreinte des lignes', v.reference ? v.reference.tables.lignes.sha256.slice(0, 24) + '…' : '—']],
    [...v.jeux.map((j): [string, string] => [`Niveau ${j.niveau}, n° ${j.cle}`, relu(j.relu)]), ...v.sequences.map((s): [string, string] => [`Journal ${s.sequence}`, relu(s.relu)])],
    [ts, fic], [fic, ['Copie ventes01.PANNE', p?.renomme ? `c’est bien l’ancien fichier (constaté à ${heureDe(p.renomme)})` : v.fichiers.panne ? 'présente, origine pas prouvée' : 'absente']],
    [['Remise en ligne', err?.en_ligne ? `refusée à ${heureDe(err.en_ligne.heure)} : ${codes(err.en_ligne.lignes)}` : 'aucun refus constaté'], ['Lecture des ventes', err?.lecture ? `refusée : ${codes(err.lecture.lignes)}` : v.tableau ? 'possible' : '—']],
    [['RESTORE', p?.restore ? `terminé, de ${heureDe(p.restore)} à ${heureDe(p.restore_fin)}` : 'pas encore'], fic], [['RECOVER', p?.recover ? `terminé, de ${heureDe(p.recover)} à ${heureDe(p.recover_fin)}` : 'pas encore'], ts],
    [ts, ['Fichiers à récupérer', String(v.a_recuperer ?? '—')], temoin], [],
  ][n - 1] as [string, string][] ?? []
}
