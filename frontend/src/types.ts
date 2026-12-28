import type { EtatV3, Taux } from './v3'

export type Client = { id: number; nom: string; etape: string }
export type Sauvegarde = { id: number; type: string; niveau: number | null; tag: string; octets: number; fin: string; statut: string }
export type Histo = { operation: string; statut: string; objet: string | null; debut: string; fin: string; octets: number | null }
export type StatutEtape = 'validee' | 'a_confirmer' | 'attente'
export type Constat = { heure: string; lignes: string[] }
export type Jeu = { cle: number; niveau: number; etiquette: string; piece: string; fin: string }
export type Scenario = 'entreprise' | 'six'
export type Phase = 'absent' | 'normal' | 'hors_ligne' | 'panne' | 'restaure' | 'recupere'
export type Etat = {
  erreur?: string
  session?: number | string | null
  scenario?: Scenario
  v3?: EtatV3
  heure_base?: string
  decalage?: number
  disque_libre?: number
  conteneur?: { present: boolean; actif: boolean; sante: string | null }
  instance?: { nom: string; statut: string; version: string }
  base?: { nom: string; log_mode: string; open_mode: string }
  pdb?: { nom: string; open_mode: string }
  tablespace?: { nom: string; statut: string } | null
  datafile?: { num: number; nom: string; statut: string; erreur: string | null; a_recuperer: string | null; octets: number; cree: string } | null
  a_recuperer?: number
  fichiers?: { dbf: boolean; panne: boolean }
  utilisateur_demo?: boolean
  table_clients?: boolean
  clients?: Client[] | null
  erreur_clients?: string | null
  sauvegardes?: Sauvegarde[]
  total_sauvegardes?: { nombre: number; octets: number; derniere: string | null }
  fra?: { dossier: string; limite: number; utilise: number; fichiers: number }
  fra_detail?: { type: string; pct: number; fichiers: number }[]
  redo?: { groupe: number; sequence: number; octets: number; groupes: number }
  archives?: { nombre: number; sequence: number | null; dernier: string | null }
  niveaux?: number[]
  historique?: Histo[]
  rman_en_cours?: boolean
  rman_operation?: { operation: string; objet: string | null } | null
  phase?: Phase
  panne?: { heure: string; observe?: string; reference_heure?: string | null; renomme?: string; retour?: string; erreurs?: { lecture?: Constat; en_ligne?: Constat }; reference: Client[] | null; fichier_perdu: boolean; restore?: string | null; recover?: string | null; restore_fin?: string; recover_fin?: string } | null
  verification?: { heure: string; apres: Client[] } | null
  comparaison?: { avant: number; apres: number; identiques: number; differences: number; modifie: boolean } | null
  manques?: string[]
  bilans?: { heure: string; clients: number }[]
  jeux?: Jeu[]
  controle?: (Jeu & { relu: string | null })[]
  etapes?: { numero: number; statut: StatutEtape; raison: string | null }[]
  prochaine?: number | null
  dernier_etat_connu?: Client[] | null
}
export type Travail = { id: string; operation: string; titre: string; outil: string; commandes: string[]; statut: string; debut: string; duree: number | null; octets: number | null; lignes: string[]; session?: number | string | null }
export type Operation = { id: string; scenario: Scenario; titre: string; outil: 'RMAN' | 'SQL' | 'SCRIPT'; commandes: string[]; role: string; attendu: string; confirmation: boolean }
export type EtapeDemo = { numero: number; fen: 'SQL' | 'RMAN' | 'PS'; titre: string; cmd: string[]; pourquoi: string; params: [string, string][]; attendu: string; darija: string; dire: string; operation: string; resultat_reference: string; note_reference: string | null }
export type Flux = { etat: Etat; travail: Travail | null; empechements: Record<string, string | null> }
export type Catalogue = { operations: Operation[]; demonstration: EtapeDemo[]; entreprise: EtapeDemo[]; taux: Taux; conteneur: string }
