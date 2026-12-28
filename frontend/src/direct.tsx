import { createContext, useContext } from 'react'

/** Relevé de la sonde du serveur (backend/direct.py), reçu environ une fois par seconde. */
export type Progres = { fait: number; total: number; unite: 'octets' | 'blocs' | 'tables'; source: string }
export type EnCours = { cle: string; titre: string; debut: string; depuis: number; detail: string | null; progres: Progres | null; origine: 'interface' | 'terminal'; source: string; table?: string }
export type Evenement = {
  cle: string; heure: string; type: string; titre: string; resultat: string; explication: string; commande: string | null; exacte: boolean; source: string
  origine: 'interface' | 'terminal' | 'oracle'; statut: 'termine' | 'attention' | 'erreur' | 'attendue'; duree: number | null; lot?: string; niveau?: number; octets?: number; sequence?: number; sequences?: number[]; lignes?: string[]; differences?: number
}
/** Vraies statistiques d'Oracle au moment d'une sauvegarde, enregistrées par le serveur. */
export type Releve = { cle: number; niveau: number; scn: number; heure: string; releve: string; methode: string; lignes: number; factures: number; clients: number; produits: number; net: string; temoin_lignes: number; temoin_montant: string }
export type Direct = {
  ok: boolean; actif?: boolean; erreur?: string | null; heure?: string; decalage?: number; coupure?: string | null; ms?: number; periode?: number; session?: number; en_cours?: EnCours | null; evenements?: Evenement[]
  compte?: { en_cours: number; termines: number; erreurs: number; attendues: number }
  etats?: Record<string, Releve>
  fichier?: { present: boolean; octets: number | null; copie: boolean; statut: string | null }; redo?: { sequence: number; groupe: number }
}
export const DirectContexte = createContext<{ direct: Direct; coupe: boolean }>({ direct: { ok: false }, coupe: false })
export const useDirect = () => useContext(DirectContexte)

/** Oracle garde l'heure : les durées en direct sont calculées avec son horloge, jamais avec celle du navigateur. */
export const ecart = (a?: string | null, b?: string | null) => a && b ? Math.max(0, Math.round((Date.parse(b.replace(' ', 'T')) - Date.parse(a.replace(' ', 'T'))) / 1000)) : null
export const chrono = (s: number | null) => s == null ? '—' : [Math.floor(s / 3600), Math.floor(s / 60) % 60, s % 60].map(x => String(x).padStart(2, '0')).join(':')
export const mo = (o: number) => (o / 1048576).toLocaleString('fr-FR', { minimumFractionDigits: 1, maximumFractionDigits: 1 }) + ' Mo'
