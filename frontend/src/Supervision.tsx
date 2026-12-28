import { useEffect, useMemo, useRef, useState, type ReactNode } from 'react'
import { CheckCircle2, CircleDashed, FileX2, Loader2, Power, ShieldCheck, TriangleAlert, XCircle, RotateCcw, Unplug, LucideIcon } from 'lucide-react'
import { useApp } from './ui'
import { ecartOracle, heureDe, nombre } from './outils'
import { mad, type EtatV3 } from './v3'
import type { Etat } from './types'
import { chrono, ecart, mo, useDirect, type Direct, type Evenement } from './direct'
import { ChronologieV3 } from './pages/Reprise'

type Ton = 'vert' | 'bleu' | 'orange' | 'rouge' | 'gris'
const texte: Record<Ton, string> = { vert: 'text-emerald-700 dark:text-emerald-300', bleu: 'text-sky-700 dark:text-sky-300', orange: 'text-amber-700 dark:text-amber-300', rouge: 'text-red-700 dark:text-red-300', gris: 'doux' }
const fond: Record<Ton, string> = { vert: 'bg-emerald-600 text-white', bleu: 'bg-sky-600 text-white', orange: 'bg-amber-500 text-black', rouge: 'bg-oracle text-white', gris: 'bg-zinc-200 text-zinc-800 dark:bg-zinc-700 dark:text-zinc-100' }

/** Une seule règle pour toute la page : la comparaison compte quand elle est terminée ET inscrite au journal. */
const terminee = (v: EtatV3, d: Direct) => d.en_cours?.cle !== 'comparer' && !!v.comparaison && v.comparaison.session === v.session?.id && (d.evenements?.some(x => x.cle === 'comparaison:' + v.comparaison!.heure) ?? false)
const integre = (v: EtatV3, d: Direct) => !!v.verification && !v.bilan.modifie && terminee(v, d)

/** État technique réellement connu du fichier des ventes. Jamais « accessible » si le tablespace n'est pas en ligne. */
export function technique(e: Etat, d: Direct): { cle: string; nom: string; detail: string; ton: Ton; Icone: LucideIcon } {
  const v = e.v3!, p = v.panne, c = d.en_cours?.cle
  if (e.phase === 'absent') return { cle: 'absent', nom: 'Boutique pas encore créée', detail: 'Aucun tablespace TBS_VENTES.', ton: 'gris', Icone: CircleDashed }
  if (e.phase === 'normal') return integre(v, d) ? { cle: 'verifiee', nom: 'Intégrité vérifiée', detail: 'Les cinq tables sont identiques à la référence.', ton: 'vert', Icone: ShieldCheck } : { cle: 'accessibles', nom: 'Données accessibles', detail: 'TBS_VENTES est ONLINE.', ton: 'vert', Icone: CheckCircle2 }
  if (c === 'restore') return { cle: 'restauration', nom: 'Restauration en cours', detail: 'RMAN reconstruit ventes01.dbf depuis le niveau 0.', ton: 'bleu', Icone: Loader2 }
  if (c === 'recover') return { cle: 'recuperation', nom: 'Récupération en cours', detail: d.en_cours!.detail ?? 'RECOVER met le fichier à jour.', ton: 'bleu', Icone: Loader2 }
  if (e.phase === 'panne') return { cle: 'fichier_absent', nom: 'Fichier absent', detail: 'ventes01.dbf est introuvable sur le disque.', ton: 'rouge', Icone: FileX2 }
  // v$datafile.status : RECOVER = récupération nécessaire, OFFLINE = plus rien à récupérer. Lu chaque seconde par la sonde.
  if (e.phase === 'recupere' || (e.phase === 'restaure' && d.fichier?.statut === 'OFFLINE')) return { cle: 'attente_online', nom: 'En attente de remise ONLINE', detail: 'Récupération terminée. Le tablespace est encore hors ligne.', ton: 'orange', Icone: Power }
  if (e.phase === 'restaure') return { cle: 'restaure', nom: 'Fichier restauré', detail: 'État du niveau 0 : lot A seulement. RECOVER est nécessaire.', ton: 'orange', Icone: RotateCcw }
  return p?.perdu ? { cle: 'a_confirmer', nom: 'Fichier présent, à confirmer', detail: 'Oracle n’a pas encore confirmé la fin de RESTORE.', ton: 'orange', Icone: TriangleAlert } : { cle: 'hors_ligne', nom: 'Tablespace hors ligne', detail: 'Le fichier est présent, mais les ventes sont coupées.', ton: 'orange', Icone: Power }
}

/** Début de l'indisponibilité : la détection, sauf si l'application a été ouverte après la coupure ; alors l'heure exacte notée par Oracle. */
const debutPanne = (v: EtatV3, d: Direct) => { const o = v.panne?.observe; return d.coupure && (!o || (ecart(d.coupure, o) ?? 0) > 20) ? d.coupure : o }
type Valeurs = { lignes: number; factures: number; clients: number; produits: number; net: string; temoin: number; montant: string }
const moins = (a: Valeurs, b: Valeurs): Valeurs => ({ lignes: a.lignes - b.lignes, factures: a.factures - b.factures, clients: a.clients - b.clients, produits: a.produits - b.produits, net: (Number(a.net) - Number(b.net)).toFixed(3), temoin: a.temoin - b.temoin, montant: (Number(a.montant) - Number(b.montant)).toFixed(3) })
const dirhams = (x: string) => mad(x).replace(/\u00a0MAD$/, '')

/** Les états successifs des données. « Historique » : enregistré à l'heure indiquée. « En direct » : relu maintenant, seulement si le tablespace est ONLINE. */
function TableauDirect({ tech }: { tech: ReturnType<typeof technique> }) {
  const { etat: e } = useApp(), { direct: d } = useDirect(), v = e.v3 as EtatV3, p = v.panne, a = v.reference
  const c = terminee(v, d) && p?.retour && v.comparaison!.heure >= p.retour ? v.comparaison : null, b = c ? v.apres : null
  const t = e.phase === 'normal' ? v.tableau : null, hors = !['accessibles', 'verifiee', 'absent'].includes(tech.cle), prouve = integre(v, d) && !!c
  const photo = (x: EtatV3['reference']): Valeurs | null => x && { lignes: x.tables.lignes.lignes, factures: x.tables.factures.lignes, clients: x.tables.clients.lignes, produits: x.tables.produits.lignes, net: x.totaux.net, temoin: x.temoin.lignes, montant: x.temoin.montant }
  const rel = (n: number) => { const j = v.jeux.filter(x => x.niveau === n).pop(), r = j && d.etats?.[String(j.cle)]; return r ? { ...r, temoin: r.temoin_lignes, montant: r.temoin_montant } : null }
  const direct: Valeurs | null = t && { lignes: t.lignes, factures: t.factures + t.annulations + t.ajustements, clients: t.clients, produits: t.produits, net: t.net, temoin: t.temoin?.lignes.length ?? 0, montant: t.temoin?.montant ?? '0' }
  const avant = photo(a), n0 = rel(0), n1 = rel(1), apres = photo(b), complet = avant ?? (v.imports?.C ? direct : null), reste = complet && n1 ? moins(complet, n1) : null
  // Lot C : orange tant qu'il reste à récupérer ou à vérifier, rouge pendant l'indisponibilité, vert seulement après la comparaison finale.
  const redo = !!p?.recover_fin && (d.evenements?.some(x => x.cle === 'recover_redo') ?? false)
  const lotC: [Ton, string] = !reste ? ['gris', v.imports?.C ? 'calcul en attente' : 'pas encore arrivé'] : prouve ? ['vert', 'récupéré et vérifié'] : !hors ? ['orange', p?.perdu ? 'relu, à comparer' : 'dans aucune sauvegarde'] : redo ? ['orange', 'rejoué, à vérifier'] : p?.restore_fin ? ['orange', 'reste à récupérer'] : ['rouge', 'indisponible']
  const L: [string, keyof Valeurs][] = [['Lignes de vente', 'lignes'], ['Factures', 'factures'], ['Clients identifiés', 'clients'], ['Produits et services', 'produits'], ['Montant net (MAD)', 'net'], ['Facture 581587', 'temoin']]
  const val = (x: Valeurs | null, k: keyof Valeurs, plus = false) => !x ? '—' : k === 'temoin' ? (x.temoin ? <>{x.temoin} lignes<span className="block text-[0.8rem] font-normal">{mad(x.montant)}</span></> : <span className="font-sans font-normal">absente</span>) : (plus && Number(x[k]) > 0 ? '+' : '') + (k === 'net' ? dirhams(x.net) : nombre(x[k] as number))
  const diff = (k: keyof Valeurs) => !c || !a || !b ? null : k === 'net' ? +(a.totaux.net !== b.totaux.net) : k === 'temoin' ? +(JSON.stringify(a.temoin) !== JSON.stringify(b.temoin)) : c.tables[k].modifiees + c.tables[k].manquantes + c.tables[k].ajoutees
  const codes = [...new Set([...(p?.erreurs?.en_ligne?.lignes ?? []), ...(p?.erreurs?.lecture?.lignes ?? [])])], T = tech.Icone
  const Tete = ({ nom, sous, ton, droite, k }: { nom: string; sous: ReactNode; ton?: Ton; droite?: boolean; k: string }) => <th data-colonne={k} className={`pb-1 pr-2 align-bottom leading-tight ${droite ? 'text-right' : ''}`}><span className="block whitespace-nowrap font-bold">{nom}</span><span className={`block whitespace-nowrap text-[0.8rem] ${ton ? 'font-bold ' + texte[ton] : 'doux font-normal'}`}>{sous}</span></th>
  const hist = (h?: string | null) => h ? `historique · ${heureDe(h)}` : 'pas encore enregistré', mono = 'whitespace-nowrap pr-2 font-mono text-[0.95rem] leading-tight', fonce = 'bg-zinc-50 dark:bg-zinc-800/50'
  return <div data-tableau-direct data-technique={tech.cle} data-lot-c={lotC[1]}>
    <table className="w-full table-fixed text-left"><colgroup><col className="w-[14%]" /><col className="w-[13%]" /><col className="w-[12.5%]" /><col className="w-[13.5%]" /><col className="w-[14.5%]" /><col className="w-[13.5%]" /><col className="w-[11.5%]" /><col className="w-[7.5%]" /></colgroup>
      <thead><tr className="border-b border-zinc-300 text-[0.92rem] dark:border-zinc-600"><Tete k="indicateur" nom="Indicateur" sous={'\u00a0'} /><Tete k="avant" nom="Avant la panne" sous={hist(a?.heure)} /><Tete k="n0" nom="Niveau 0" sous={hist(n0?.heure)} /><Tete k="n1" nom="Niveau 0 + niveau 1" sous={hist(n1?.heure)} />
        <Tete k="lotc" nom="Lot C, redo seulement" ton={lotC[0]} sous={lotC[1]} /><Tete k="direct" nom="En direct" sous={<span className={`font-bold ${hors ? texte.rouge : texte.vert}`}><span className="mr-1 inline-block h-1.5 w-1.5 rounded-full bg-current align-middle" />{hors ? 'hors ligne' : tech.cle === 'verifiee' ? 'intégrité vérifiée' : 'données accessibles'}</span>} />
        <Tete k="apres" nom="Après RECOVER" sous={b ? `relu à ${heureDe(b.heure)}` : 'pas encore relu'} /><Tete k="difference" droite nom="Différence" sous="finale" /></tr></thead>
      <tbody>{L.map(([nom, k], i) => { const x = diff(k)
        return <tr key={k} data-rang={k} className={`border-b border-zinc-200 dark:border-zinc-700 ${k === 'temoin' ? 'h-[2.35rem]' : 'h-[1.58rem]'}`}><td className="whitespace-nowrap pr-2">{nom}</td>
          <td className={mono} data-c="avant">{val(avant, k)}</td><td className={mono} data-c="n0">{val(n0, k)}</td><td className={mono} data-c="n1">{val(n1, k)}</td>
          <td className={`${mono} pl-2 font-bold ${fonce} ${texte[lotC[0]]}`} data-c="lotc">{val(reste, k, true)}</td>
          {hors ? i === 0 && <td rowSpan={6} className="py-1 pl-3 pr-2 align-middle"><div className="flex flex-col gap-1" data-etat-technique>
            <div className={`flex items-start gap-1.5 text-[1.02rem] font-bold leading-tight ${texte[tech.ton]}`}><T size={18} className={`mt-0.5 shrink-0 ${tech.ton === 'bleu' ? 'animate-spin' : ''}`} />{tech.nom}</div>
            <div className="text-[0.84rem] leading-snug">Ventes indisponibles depuis <b className="font-mono text-[0.95rem]" data-chrono>{chrono(ecart(debutPanne(v, d), d.heure ?? e.heure_base))}</b></div>
            {codes.length > 0 && <div className={`flex flex-wrap gap-x-2 font-mono text-[0.8rem] font-bold leading-snug ${texte.rouge}`} data-codes-ora title={codes.join('\n')}>{[...new Set(codes.map(l => l.slice(0, 9)))].map(z => <span key={z}>{z}</span>)}</div>}</div></td>
            : <td className={`${mono} pl-3 font-bold`} data-c="direct">{e.phase === 'absent' ? '—' : direct ? val(direct, k) : 'lecture…'}</td>}
          <td className={mono} data-c="apres">{val(apres, k)}</td>
          <td className="pr-1 text-right">{x == null ? <CircleDashed size={15} className="doux ml-auto" aria-label="pas encore comparé" /> : <span className={`inline-flex items-center gap-1 font-bold ${x ? texte.rouge : texte.vert}`} data-difference={x}>{nombre(x)}{x ? <XCircle size={15} /> : <CheckCircle2 size={15} />}</span>}</td></tr> })}</tbody></table>
    <p className="flex h-[1.7rem] items-center text-[0.92rem]" data-lecon>{reste && n0 && n1 && complet ? <span className="truncate">{p?.perdu ? '' : 'En cas de panne : '}<b>RESTORE</b> ramène {nombre(n0.lignes)} lignes, le <b>niveau 1</b> porte à {nombre(n1.lignes)}, et {prouve ? 'les ' : 'seuls les '}<b>journaux redo</b> {prouve ? 'ont ramené' : 'peuvent ramener'} <b className={texte[lotC[0]]}>{nombre(reste.lignes)} lignes et {nombre(reste.factures)} factures</b> du lot C.</span>
      : <span className="doux">{hors && !v.session ? 'Application ouverte pendant une panne : l’historique de cette démonstration n’est pas disponible ici.' : !n0 ? 'Chaque sauvegarde enregistrera ici les vraies statistiques d’Oracle.' : !n1 ? 'Le niveau 0 contient seulement le lot A.' : 'Le niveau 1 ajoute le lot B. Le lot C n’est pas encore arrivé.'}</span>}</p>
  </div>
}

const TABLES = [['clients', 'Clients'], ['produits', 'Produits'], ['factures', 'Factures'], ['lignes', 'Lignes de facture'], ['imports', 'Suivi des lots']] as const
/** Comparaison des cinq tables : les chiffres apparaissent seulement quand le script a vraiment fini. */
function Comparaison() {
  const { etat: e } = useApp(), { direct: d } = useDirect(), v = e.v3!, tourne = d.en_cours?.cle === 'comparer' ? d.en_cours : null
  const c = terminee(v, d) ? v.comparaison : null, a = v.reference, b = c ? v.apres : null, lecture = tourne?.detail?.includes('lecture'), rang = TABLES.findIndex(t => t[0] === tourne?.table)
  const n = (x: number, mal: boolean) => <span className={mal && x > 0 ? 'font-bold ' + texte.rouge : ''}>{nombre(x)}</span>
  return <div className="flex min-h-0 flex-1 flex-col justify-center" data-comparaison={c ? 'finie' : tourne ? 'en cours' : 'attente'}>
    <table className="w-full table-fixed text-left"><colgroup><col className="w-[19%]" /><col className="w-[27%]" /><col className="w-[11%]" /><col className="w-[12%]" /><col className="w-[11%]" /><col className="w-[20%]" /></colgroup>
      <thead><tr className="doux text-[0.86rem]">{['Table', 'Lignes identiques', 'Modifiées', 'Manquantes', 'Ajoutées', 'Empreinte SHA-256'].map((x, i) => <th key={x} className={`pb-1.5 font-semibold ${i > 1 ? 'text-right' : ''}`}>{x}</th>)}</tr></thead>
      <tbody>{TABLES.map(([k, nom], i) => { const t = c?.tables[k], ici = tourne?.table === k, memes = a && b && a.tables[k] && b.tables[k] ? a.tables[k].sha256 === b.tables[k].sha256 : null
        return <tr key={k} className={`h-[1.95rem] border-t border-zinc-200 dark:border-zinc-700 ${ici ? 'bg-zinc-50 dark:bg-zinc-800/60' : ''}`} data-table={k}><td className="font-semibold">{nom}</td>
          <td className="pr-4">{t ? <><span className={`font-mono font-bold ${t.identiques === t.reference ? texte.vert : ''}`}>{nombre(t.identiques)}</span><span className="doux text-[0.86rem]"> sur {nombre(t.reference)}</span></>
            : ici ? <span className={`flex items-center gap-2 text-[0.9rem] font-semibold ${texte.bleu}`}><Loader2 size={15} className="animate-spin" />{lecture ? 'lecture dans Oracle' : 'comparaison'}</span> : <span className="doux text-[0.9rem]">{tourne && i < rang ? (lecture ? 'lue' : 'comparée') : tourne && !lecture && rang >= 0 ? 'lue' : 'en attente'}</span>}</td>
          {t ? [t.modifiees, t.manquantes, t.ajoutees].map((x, j) => <td key={j} className="text-right font-mono font-semibold">{n(x, true)}</td>) : [0, 1, 2].map(j => <td key={j} className="doux text-right">—</td>)}
          <td className="text-right">{memes == null ? <span className="doux">—</span> : memes ? <span className={`inline-flex items-center gap-1.5 font-bold ${texte.vert}`}>identique<CheckCircle2 size={16} /></span> : <span className={`inline-flex items-center gap-1.5 font-bold ${texte.rouge}`}>différente<XCircle size={16} /></span>}</td></tr> })}</tbody></table>
    <p className="mt-2 text-[1.05rem] font-bold" data-verdict>{integre(v, d) && c ? <span className={`flex items-center gap-2 ${texte.vert}`}><ShieldCheck size={22} />Récupération prouvée : 0 perte, {nombre(c.tables.lignes.identiques)} lignes de vente identiques.</span>
      : c?.differences ? <span className={`flex items-center gap-2 ${texte.rouge}`}><TriangleAlert size={20} />{nombre(c.differences)} différence(s) avec la référence.</span>
        : c ? <span className={`flex items-center gap-2 ${texte.orange}`}><TriangleAlert size={20} />Tables identiques. Preuve incomplète : {v.manques.join(' ; ') || 'panne et récupération pas encore constatées'}.</span>
          : <span className="doux text-[0.95rem] font-semibold">{tourne ? 'Aucun résultat avant la fin de la comparaison.' : 'La comparaison se fait à l’étape 14.'}</span>}</p>
  </div>
}

const STATUT: Record<Evenement['statut'], [Ton, string]> = { termine: ['vert', 'Terminé'], attention: ['orange', 'Hors ligne'], erreur: ['rouge', 'Erreur'], attendue: ['orange', 'Erreur attendue'] }
const libelle = (x: Evenement): [Ton, string] => x.type === 'panne' ? ['rouge', 'Panne'] : STATUT[x.statut]
const ORIGINE = { terminal: 'Terminal', interface: 'Interface', oracle: 'Oracle' }

function JournalDirect() {
  const { direct: d } = useDirect(), l = useMemo(() => [...(d.evenements ?? [])].reverse(), [d.evenements]), [ouvert, setOuvert] = useState<string | null>(null), c = d.compte, dernier = l[0]?.cle
  const liste = useRef<HTMLOListElement>(null)
  useEffect(() => { setOuvert(dernier ?? null); liste.current?.scrollTo({ top: 0 }) }, [dernier])
  return <section className="carte flex min-h-0 flex-col !p-3" data-journal-direct>
    <div className="mb-1.5 flex items-center justify-between gap-2"><h2 className="whitespace-nowrap font-bold">Journal en direct</h2>
      {c && <span className="flex gap-2.5 whitespace-nowrap text-[0.8rem] font-bold" data-compte><span className={texte.bleu} title="en cours">{c.en_cours} en cours</span><span className={texte.vert} title="terminées">{c.termines} ✓</span>{c.attendues > 0 && <span className={texte.orange} title="erreurs attendues">{c.attendues} voulue{c.attendues > 1 ? 's' : ''}</span>}<span className={c.erreurs ? texte.rouge : 'doux'} title="erreurs">{c.erreurs} ✕</span></span>}</div>
    <ol ref={liste} className="min-h-0 flex-1 overflow-y-auto pr-1" tabIndex={0} aria-label="Événements, du plus récent au plus ancien">
      {d.en_cours && <li className="mb-1 border-b border-zinc-200 px-1 pb-1.5 dark:border-zinc-700" data-evenement="en_cours"><div className={`flex items-center gap-1.5 text-[0.92rem] font-bold ${texte.bleu}`}><Loader2 size={14} className="shrink-0 animate-spin" />{d.en_cours.titre}</div><div className="text-[0.82rem]">{d.en_cours.detail ?? 'Opération en cours, résultat pas encore connu.'}</div></li>}
      {l.map(x => { const [ton] = libelle(x), plein = ouvert === x.cle
        return <li key={x.cle} data-evenement={x.cle} data-origine={x.origine} className="border-t border-zinc-200 first:border-0 dark:border-zinc-700"><button className="w-full px-1 py-1.5 text-left outline-none focus-visible:ring-2 focus-visible:ring-oracle/60" aria-expanded={plein} onClick={() => setOuvert(plein ? null : x.cle)}>
          <div className="flex items-baseline gap-1.5"><span className={`mt-1 h-2 w-2 shrink-0 self-center rounded-full ${fond[ton]}`} /><span className="shrink-0 font-mono text-[0.8rem]">{heureDe(x.heure)}</span><b className="min-w-0 text-[0.9rem] leading-tight">{x.titre}</b></div>
          <div className={`pl-3.5 text-[0.84rem] font-semibold ${texte[ton]}`}>{x.resultat}</div>
          {plein && <div className="apparition space-y-1 pl-3.5 pt-0.5 text-[0.82rem]">{x.commande && <code className="block rounded border border-zinc-200 bg-zinc-50 px-2 py-1 font-mono text-[0.78rem] dark:border-zinc-700 dark:bg-zinc-800/60 [overflow-wrap:anywhere]">{x.commande}</code>}
            {x.lignes?.filter(y => y.startsWith('ORA') || y.startsWith('RMAN')).map(y => <div key={y} className={`font-mono text-[0.76rem] [overflow-wrap:anywhere] ${texte.rouge}`}>{y}</div>)}
            <p className="leading-snug">{x.explication}</p><p className="doux text-[0.78rem]">{ORIGINE[x.origine]} · {x.commande ? (x.exacte ? 'commande exacte, source : ' : 'commande reconnue, preuve : ') : 'source : '}{x.source}</p></div>}
        </button></li> })}
      {!l.length && !d.en_cours && <li className="doux text-sm">En attente du premier événement.</li>}
    </ol></section>
}

/** Opération en cours ou dernier événement. Un pourcentage seulement si Oracle le donne. */
function Operation({ tech }: { tech: ReturnType<typeof technique> }) {
  const { direct: d, coupe } = useDirect(), c = d.en_cours, x = d.evenements?.[d.evenements.length - 1]
  if (coupe || !d.ok) return <div className={`flex items-center gap-2 font-bold ${texte.rouge}`} data-operation="coupe"><Unplug size={17} />Synchronisation interrompue : affichage figé{d.heure ? ` à ${heureDe(d.heure)}` : ''}.<span className="doux text-sm font-normal">{d.erreur}</span></div>
  const [ton, nom]: [Ton, string] = c ? ['bleu', 'En cours'] : x ? libelle(x) : ['gris', 'En attente'], p = c?.progres
  return <div className="flex min-w-0 items-center gap-3" data-operation={c ? 'en_cours' : x?.cle ?? 'attente'}>
    <span className={`inline-flex shrink-0 items-center gap-1.5 whitespace-nowrap text-[0.92rem] font-bold ${texte[ton]}`}>{c ? <Loader2 size={15} className="animate-spin" /> : <span className="h-2 w-2 rounded-full bg-current" />}{nom}</span>
    <b className="shrink-0 whitespace-nowrap">{c?.titre ?? x?.titre ?? tech.nom}</b>
    <span className="doux min-w-0 flex-1 truncate text-[0.92rem]">{c ? `${c.detail ? c.detail + ' · ' : 'depuis '}${c.depuis} s` : x ? x.resultat : ''}</span>
    {c && <span className="flex w-40 shrink-0 items-center gap-2 text-[0.84rem] font-semibold" data-progression={p ? 'mesuree' : 'indeterminee'}><span className="h-1.5 flex-1 overflow-hidden rounded bg-zinc-200 dark:bg-zinc-700">{p ? <span className="block h-full bg-sky-600" style={{ width: `${100 * p.fait / p.total}%` }} /> : <span className="indetermine block h-full w-1/3 bg-sky-600" />}</span>{p && (p.unite === 'tables' ? `${p.fait}/${p.total}` : `${Math.floor(100 * p.fait / p.total)} %`)}</span>}
  </div>
}

const go = (x: number) => (x / 1073741824).toLocaleString('fr-FR', { minimumFractionDigits: 1, maximumFractionDigits: 1 })
type Ligne = [string, ReactNode, Ton?]
const Bloc = ({ titre, lignes, nom }: { titre: string; lignes: Ligne[]; nom: string }) => <div className="min-w-0" data-bloc-etat={nom}><h3 className="border-b border-zinc-300 pb-0.5 text-[0.92rem] font-bold dark:border-zinc-600">{titre}</h3>
  <dl>{lignes.map(([k, v, ton]) => <div key={k} className="flex h-[1.4rem] items-center justify-between gap-2 border-b border-zinc-100 text-[0.92rem] last:border-0 dark:border-zinc-800" data-ligne={k}><dt className="doux whitespace-nowrap">{k}</dt><dd className={`whitespace-nowrap text-right font-semibold ${ton ? texte[ton] : ''}`}>{v}</dd></div>)}</dl></div>

/** États lus dans Oracle, RMAN et sur le disque. Une valeur inconnue reste « — ». */
function Etats({ tech }: { tech: ReturnType<typeof technique> }) {
  const { etat: e } = useApp(), { direct: d } = useDirect(), v = e.v3!, p = v.panne, c = d.en_cours?.cle, enLigne = v.tablespace?.statut === 'ONLINE', f = e.fra
  const evt = (k: string) => d.evenements?.find(x => x.cle === k), dernier = (n: number) => v.jeux.filter(j => j.niveau === n).pop(), redo = evt('recover_redo'), seq = v.sequences
  const jeu = (n: number): Ligne[] => { const j = dernier(n), s = j && evt(`n${n}:${j.cle}`)?.duree, k = `Niveau ${n}`
    return [[k, c === `n${n}` ? 'en cours…' : j ? `${mo(j.octets)}${s != null ? `, ${s || '< 1'} s` : ''}` : '—', c === `n${n}` ? 'bleu' : undefined], [`${k}, contrôle`, j ? (j.relu ? `relu à ${heureDe(j.relu)}` : 'pas encore relu') : '—', j?.relu ? 'vert' : undefined]] }
  const lots = ['A', 'B', 'C'].filter(l => v.imports?.[l]), lot = v.imports?.[lots[lots.length - 1]], absent = evt('panne')?.heure ?? p?.renomme, fin = (a?: string, b?: string | null) => a && b ? `${ecart(a, b) || '< 1'} s, fini à ${heureDe(b)}` : '—'
  return <div className="grid min-h-0 flex-1 grid-cols-3 content-start gap-x-6 pt-1" data-etats>
    <Bloc nom="base" titre="Base et stockage" lignes={[
      ['Instance XE', e.instance?.statut ?? '—'], ['Journalisation', e.base?.log_mode ?? '—'], ['TBS_VENTES', v.tablespace?.statut ?? '—', enLigne ? 'vert' : 'rouge'],
      ['ventes01.dbf', d.fichier?.present ? `présent, ${mo(d.fichier.octets ?? 0)}` : v.datafile ? 'absent du disque' : '—', d.fichier?.present || !v.datafile ? undefined : 'rouge'],
      ['Lignes de vente', enLigne && v.tableau ? nombre(v.tableau.lignes) : 'non lisibles', enLigne ? undefined : 'rouge'], ['Dernier lot', lot ? `${lots[lots.length - 1]}, +${nombre(lot.lignes)} lignes` : '—'],
      ['FRA', f ? `${go(f.utilise)} sur ${go(f.limite)} Go` : '—', f && f.limite - f.utilise < 6e8 ? 'orange' : undefined]]} />
    <Bloc nom="sauvegardes" titre="Sauvegardes et journaux" lignes={[...jeu(0), ...jeu(1), ['Journal courant', d.redo?.sequence != null ? `n° ${d.redo.sequence}` : '—'], ['Dernier archivé', e.archives?.sequence != null ? `n° ${e.archives.sequence}` : '—'],
      ['Journal du lot C', seq.length ? `n° ${seq.length > 2 ? `${seq[0].sequence} à ${seq[seq.length - 1].sequence}` : seq.map(s => s.sequence).join(', ')}, ${seq.every(s => s.relu) ? 'relu' : 'archivé'}` : '—', seq.length && seq.every(s => s.relu) ? 'vert' : undefined]]} />
    <Bloc nom="recuperation" titre="Récupération" lignes={[
      ['Fichier', !p?.perdu ? 'aucune perte' : absent ? `absent à ${heureDe(absent)}` : 'absent', p?.perdu && !p.restore_fin ? 'rouge' : undefined],
      ['RESTORE', c === 'restore' ? 'en cours…' : fin(p?.restore, p?.restore_fin), c === 'restore' ? 'bleu' : undefined], ['RECOVER', c === 'recover' ? 'en cours…' : fin(p?.recover, p?.recover_fin), c === 'recover' ? 'bleu' : undefined],
      ['Niveau 1 appliqué', evt('recover_n1') ? `à ${heureDe(evt('recover_n1')!.heure)}` : '—'], ['Journaux rejoués', redo?.sequences ? redo.sequences.map(x => `n° ${x}`).join(', ') : '—'],
      ['Remise ONLINE', p?.retour ? `à ${heureDe(p.retour)}` : tech.cle === 'attente_online' ? 'en attente' : '—', tech.cle === 'attente_online' ? 'orange' : undefined],
      ['Intégrité', c === 'comparer' ? 'comparaison en cours…' : integre(v, d) ? `vérifiée à ${heureDe(v.verification!.heure)}` : 'à vérifier', c === 'comparer' ? 'bleu' : integre(v, d) ? 'vert' : undefined],
      ['Indisponibilité', p ? chrono(ecart(p.retour ? p.observe : debutPanne(v, d), p.retour ?? d.heure)) : '—', p && !p.retour ? 'rouge' : undefined]]} />
  </div>
}

/** Vue « Avant / après » du mode présentation : supervision Oracle en temps réel. */
export default function Supervision() {
  const { etat: e } = useApp(), { direct: d, coupe } = useDirect(), v = e.v3
  const cible = d.en_cours?.cle === 'comparer' || (!d.en_cours && d.evenements?.[d.evenements.length - 1]?.type === 'comparer') ? 'tables' : 'etats'
  const [choix, setChoix] = useState<string | null>(null); useEffect(() => setChoix(null), [cible])
  if (!v) return <p className="carte doux">{e.erreur ?? 'Lecture d’Oracle…'}</p>
  const tech = technique(e, d), onglet = choix ?? cible, ok = d.ok && !coupe
  return <div className="grid h-full grid-rows-[auto_auto_minmax(0,1fr)] gap-2.5" data-supervision data-session={v.session?.id}>
    <section className="carte grid grid-cols-[minmax(0,1fr)_auto] items-center gap-3 !px-3 !py-2"><ChronologieV3 compact />
      <div className="w-[13.5rem] border-l border-zinc-200 pl-3 text-[0.84rem] leading-snug dark:border-zinc-700" data-synchro={ok ? 'ok' : 'coupee'}><div className={`flex items-center gap-1.5 font-bold ${ok ? texte.vert : texte.rouge}`}><span className="h-2 w-2 rounded-full bg-current" />{ok ? 'Synchronisé' : 'Interrompu'}</div>
        <div>à <b className="font-mono" data-derniere-synchro>{heureDe(d.heure)}</b>, {d.periode === 2 ? 'toutes les 2 s' : 'chaque seconde'}</div><div className="doux text-[0.78rem]" title="L’affichage est à l’heure du PC. Oracle garde sa propre horloge." data-horloge>{ecartOracle() ? `horloge d’Oracle : ${ecartOracle() > 0 ? '+' : '−'}${Math.abs(ecartOracle()) / 60} h` : `lecture en ${d.ms ?? '—'} ms`}</div></div></section>
    <section className="carte !px-4 !py-2"><TableauDirect tech={tech} /></section>
    <div className="grid min-h-0 grid-cols-[minmax(0,1fr)_24rem] gap-2.5">
      <section className="carte flex min-h-0 flex-col gap-1 !px-4 !py-2"><div className="flex items-center gap-3 border-b border-zinc-200 pb-1 dark:border-zinc-700"><div className="min-w-0 flex-1"><Operation tech={tech} /></div>
        <div className="flex shrink-0 gap-3 text-[0.88rem] font-semibold" role="tablist">{([['etats', 'États Oracle'], ['tables', 'Comparaison']] as const).map(([k, nom]) => <button key={k} role="tab" data-onglet={k} aria-selected={onglet === k} className={`rounded px-1 outline-none focus-visible:ring-2 focus-visible:ring-oracle/60 ${onglet === k ? 'text-oracle underline decoration-2 underline-offset-4 dark:text-oracle-clair' : 'doux hover:text-oracle'}`} onClick={() => setChoix(k)}>{nom}</button>)}</div></div>
        {onglet === 'etats' ? <Etats tech={tech} /> : <Comparaison />}</section>
      <JournalDirect />
    </div>
  </div>
}
