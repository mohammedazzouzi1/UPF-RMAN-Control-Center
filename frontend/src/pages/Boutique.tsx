import { useState } from 'react'
import { Area, AreaChart, CartesianGrid, ReferenceArea, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { CalendarClock, FileSearch, FileText, Globe2, Layers, LineChart, Package, Banknote, Receipt, RefreshCw, Rows3, Search, ShoppingBag, Star, TriangleAlert, Undo2, Users, LucideIcon } from 'lucide-react'
import { api } from '../api'
import { Badge, Entete, useApp } from '../ui'
import { heureDe, nombre } from '../outils'
import { Facture, jourFr, centimes, LOTS, mad, taux, TableauV3 } from '../v3'

const GENRES: Record<string, string> = { VENTE: 'Vente', ANNULATION: 'Annulation', AJUSTEMENT: 'Ajustement' }

export const NoteTaux = () => { const t = taux(); return t && <>1 GBP = {t.taux.replace('.', ',')} MAD, Bank Al-Maghrib, cours de référence du {jourFr(t.date_cours)}. Montants d’origine gardés en GBP dans Oracle.</> }

export function FicheFacture({ f, compact }: { f: Facture; compact?: boolean }) {
  const lot = LOTS[f.lot as keyof typeof LOTS]
  return <div data-facture={f.numero}><div className="mb-2 flex flex-wrap items-center gap-x-4 gap-y-1"><b className="text-2xl">Facture {f.numero}</b><Badge ton={f.genre === 'VENTE' ? 'vert' : 'orange'}>{GENRES[f.genre]}</Badge>
    <span className="doux">{jourFr(f.date)} {heureDe(f.date).slice(0, 5)} · {f.client ? `client ${f.client}` : 'client non renseigné'} · {f.pays}</span><span className="ml-auto text-2xl font-bold" data-montant>{mad(f.montant)}</span></div>
    <p className="mb-2 flex items-center gap-2 text-sm"><span className={`h-3 w-3 rounded-full ${lot.fond}`} />{lot.nom}, {lot.ou}. {f.lignes.length} lignes.</p>
    <div className={compact ? 'max-h-[30vh] overflow-auto' : 'max-h-96 overflow-auto'}><table className="tableau"><thead><tr><th>Ligne source</th><th>Code</th><th>Produit</th><th className="text-right">Quantité</th><th className="text-right">Prix</th><th className="text-right">Montant</th></tr></thead>
      <tbody>{f.lignes.map(l => <tr key={l.id}><td className="font-mono text-sm">{l.id}</td><td className="font-mono text-sm">{l.code}</td><td>{l.nom ?? <span className="doux">sans description</span>}</td><td className="text-right">{nombre(l.quantite)}</td><td className="text-right">{mad(l.prix)}</td><td className="text-right font-semibold">{mad(l.montant)}</td></tr>)}</tbody></table></div>
    <p className="doux mt-2 text-xs" data-note-taux><NoteTaux /> Le total est converti depuis le montant exact ; la somme des lignes arrondies peut différer de quelques centimes.</p></div>
}

const Barres = ({ lignes }: { lignes: [string, number, string][] }) => { const max = Math.max(...lignes.map(l => l[1]), 1)
  return <ul className="space-y-2.5">{lignes.map(([nom, v, detail]) => <li key={nom} title={detail}><div className="flex justify-between gap-3 text-sm"><span className="truncate">{nom}</span><b className="shrink-0">{mad(v)}</b></div>
    <div className="mt-1 h-2 rounded bg-zinc-100 dark:bg-zinc-800"><div className="h-2 rounded bg-g1 transition-all duration-700" style={{ width: `${Math.max(1, 100 * v / max)}%` }} /></div></li>)}</ul> }

export default function Boutique() {
  const { etat: e, signaler } = useApp(), v = e.v3
  const [q, setQ] = useState(''), [f, setF] = useState<Facture | null>(null)
  const t = v?.tableau ?? null, dernier = !t ? v?.dernier : null
  const chercher = (n: string) => api<Facture>('/api/v3/factures/' + encodeURIComponent(n)).then(setF).catch(x => { setF(null); signaler(x.message) })
  const tuile = (Icone: LucideIcon, titre: string, valeur: (t: TableauV3) => string, detail: (t: TableauV3) => string) => <div className={`carte flex items-start gap-4 !p-4 ${t ? '' : '!border-oracle/60'}`} key={titre} data-tuile={titre}>
    <span className={`rounded-xl p-3 ${t ? 'bg-sky-500/10 text-sky-600 dark:text-sky-400' : 'bg-red-500/15 text-red-600 dark:text-red-400'}`}><Icone size={26} /></span>
    <div className="min-w-0"><div className="titre !text-[0.72rem]">{titre}</div><div className={`mt-0.5 font-bold leading-tight tracking-tight whitespace-nowrap ${t ? (valeur(t).length > 13 ? 'text-[1.2rem] leading-8' : 'text-[1.45rem]') : 'text-xl text-red-700 dark:text-red-300'}`}>{t ? valeur(t) : 'Indisponible'}</div><div className="doux text-sm leading-snug">{t ? detail(t) : 'fichier des ventes hors ligne'}</div></div></div>
  const jours = (t?.jours ?? []).map(j => ({ jour: j.jour, lot: j.lot, ventes: Number(centimes(j.ventes)) / 100 })), bornes = (l: string) => { const x = jours.filter(j => j.lot === l); return x.length ? [x[0].jour, x[x.length - 1].jour] : null }
  return <>
    <Entete icone={ShoppingBag} titre="Boutique en ligne" texte="Ventes réelles d’un site britannique de cadeaux (UCI Online Retail), lues dans Oracle.">
      <span className="doux flex items-center gap-2 text-sm" data-actualisation><RefreshCw size={15} />{t ? <>Lu dans Oracle à <b>{heureDe(v!.lu)}</b></> : <b className="text-red-700 dark:text-red-300">Ventes indisponibles</b>}</span></Entete>
    {!t && v?.panne && <div className="alerte mb-4 rounded-2xl border-[3px] border-oracle bg-red-50 p-5 dark:bg-red-950/40" data-indisponible><div className="flex items-center gap-3 text-2xl font-bold text-oracle dark:text-red-300"><TriangleAlert size={30} />Les ventes sont indisponibles</div>
      <p className="mt-1">Oracle ne peut plus lire le fichier des ventes. Aucun chiffre actuel n’est affiché.</p>
      {dernier && <p className="doux mt-2 text-sm" data-dernier>Historique, lu à {heureDe(dernier.heure)} avant l’incident : {nombre(dernier.tableau.lignes)} lignes, net {mad(dernier.tableau.net)}.</p>}</div>}
    <div className="grid grid-cols-2 gap-4 xl:grid-cols-4">
      {tuile(Banknote, 'Montant net signé', t => mad(t.net), () => 'ventes moins retours')}
      {tuile(Receipt, 'Chiffre d’affaires', t => mad(t.ventes), t => `ventes positives, ${nombre(t.factures)} factures`)}
      {tuile(Undo2, 'Retours et corrections', t => mad(t.retours), t => `${nombre(t.annulations)} annulations, ${t.ajustements} ajustements`)}
      {tuile(Rows3, 'Lignes de facture', t => nombre(t.lignes), t => `dernière vente le ${jourFr(t.derniere)}`)}
      {tuile(Users, 'Clients identifiés', t => nombre(t.clients), t => `${nombre(t.sans_client)} factures sans client`)}
      {tuile(Package, 'Produits et services', t => nombre(t.produits), () => 'codes distincts, casse conservée')}
      {tuile(Star, 'Facture témoin', t => t.temoin ? '581587' : 'à venir', t => t.temoin ? `${t.temoin.lignes.length} lignes, ${mad(t.temoin.montant)}` : 'dans le lot C')}
      {tuile(CalendarClock, 'Session', () => `n° ${v?.session?.id ?? '—'}`, () => `ouverte à ${heureDe(v?.session?.debut)}`)}
    </div>
    <section className="carte mt-4"><div className="titre mb-3"><FileSearch size={16} />Retrouver une facture</div>
      <form className="flex flex-wrap gap-2" onSubmit={x => { x.preventDefault(); chercher(q) }}><div className="relative min-w-[16rem] flex-1"><Search size={16} className="absolute left-3 top-2.5 text-zinc-400" /><input className="champ !pl-9" name="facture" placeholder="Numéro de facture, par exemple 536365 ou C536379" value={q} onChange={x => setQ(x.target.value)} disabled={!t} /></div>
        <button className="btn" disabled={!t || !q}>Chercher</button><button type="button" className="btn-rouge" data-temoin disabled={!t} onClick={() => { setQ('581587'); chercher('581587') }}><Star size={16} />Facture témoin</button></form>
      {f && t && <div className="apparition mt-4 rounded-xl border border-zinc-200 p-4 dark:border-zinc-700"><FicheFacture f={f} /></div>}</section>
    <section className="carte mt-4"><div className="flex flex-wrap items-center justify-between gap-2"><div className="titre"><LineChart size={16} />Ventes par jour en MAD, jours de vente seulement</div>
      <div className="flex flex-wrap gap-4 text-sm">{(['A', 'B', 'C'] as const).filter(l => bornes(l)).map(l => <span key={l} className="flex items-center gap-1.5"><span className={`h-3 w-3 rounded-sm ${LOTS[l].fond}`} />{LOTS[l].nom} : {LOTS[l].periode}</span>)}</div></div>
      <div className="mt-3 h-72">{t ? <ResponsiveContainer><AreaChart data={jours} margin={{ left: 8, right: 8 }}><CartesianGrid vertical={false} stroke="#8884" /><XAxis dataKey="jour" tickFormatter={jourFr} stroke="#888" fontSize={12} minTickGap={60} tickLine={false} /><YAxis stroke="#888" fontSize={12} width={64} tickLine={false} axisLine={false} tickFormatter={x => `${(x / 1e6).toLocaleString('fr-FR', { maximumFractionDigits: 1 })} M`} />
        <Tooltip contentStyle={{ background: '#17161a', border: 'none', borderRadius: 10, color: '#eee' }} itemStyle={{ color: '#eee' }} labelFormatter={x => jourFr(String(x))} formatter={(x: number) => [x.toLocaleString('fr-FR', { minimumFractionDigits: 2, maximumFractionDigits: 2 }) + ' MAD', 'Ventes']} />
        {(['A', 'B', 'C'] as const).map(l => { const b = bornes(l); return b && <ReferenceArea key={l} x1={b[0]} x2={b[1]} fill={LOTS[l].couleur} fillOpacity={0.12} /> })}
        <Area dataKey="ventes" stroke="#C74634" strokeWidth={2} fill="#C74634" fillOpacity={0.12} isAnimationActive={false} dot={false} /></AreaChart></ResponsiveContainer> : <p className="doux flex h-full items-center justify-center">Courbe indisponible pendant l’incident.</p>}</div></section>
    <div className="mt-4 grid gap-4 xl:grid-cols-3">
      <section className="carte"><div className="titre mb-3"><Package size={16} />Produits principaux</div>{t ? <Barres lignes={t.produits_tete.map(p => [p.nom ?? p.code, Number(p.net), `${p.code} : ${nombre(p.unites)} unités`])} /> : <p className="doux">Indisponible</p>}<p className="doux mt-3 text-xs">Frais de port et codes de service exclus de ce classement.</p></section>
      <section className="carte"><div className="titre mb-3"><Globe2 size={16} />Pays, montant net</div>{t ? <Barres lignes={t.pays.slice(0, 8).map(p => [p.pays, Number(p.net), `${nombre(p.factures)} factures`])} /> : <p className="doux">Indisponible</p>}</section>
      <section className="carte"><div className="titre mb-3"><Layers size={16} />Où sont les ventes ?</div><ul className="space-y-3">{(['A', 'B', 'C'] as const).map(l => { const x = v?.imports?.[l], L = LOTS[l]
        return <li key={l} data-lot={l} className={`rounded-xl border-l-4 bg-zinc-50 p-3 dark:bg-zinc-800/60 ${L.bord} ${x ? '' : 'opacity-60'}`}><div className="flex justify-between"><b className={L.texte}>{L.nom}</b><span className="doux text-sm">{L.periode}</span></div>
          <div className="text-sm">{x ? <>{nombre(x.factures)} factures, {nombre(x.lignes)} lignes<br />{L.ou}</> : 'pas encore chargé'}</div></li> })}</ul></section>
    </div>
    <p className="doux mt-4 flex items-start gap-2 text-xs"><FileText size={14} className="mt-0.5 shrink-0" />Source : D. Chen (2015), Online Retail, UCI Machine Learning Repository, DOI 10.24432/C5BW33, licence CC BY 4.0. Transformations : répartition en trois lots chronologiques, numéros de ligne conservés, aucune ligne rejetée ni inventée. <NoteTaux /> Taux fixe : équivalent à cette date, pas la valeur de l’époque des ventes.</p>
  </>
}
