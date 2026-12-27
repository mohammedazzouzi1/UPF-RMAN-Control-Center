import { useEffect, useRef, useState } from 'react'
import { Lock, Pencil, Plus, Search, Trash2, Users, ListOrdered, DatabaseZap } from 'lucide-react'
import { api } from '../api'
import type { Client } from '../types'
import { Badge, BoutonOp, Commande, Entete, Modale, useApp } from '../ui'
import { accents, groupeDe, groupes } from '../outils'

const q = (s: string) => s.replace(/'/g, "''")

export default function Clients() {
  const { etat: e, manuel, signaler } = useApp()
  const [filtre, setFiltre] = useState('')
  const [edition, setEdition] = useState<{ nouveau: boolean; c: Client } | null>(null)
  const [suppression, setSuppression] = useState<Client | null>(null)
  const [sql, setSql] = useState<string[]>(['SELECT * FROM rman_demo.clients ORDER BY id;'])
  const accessible = e.phase === 'normal' && !!e.clients
  const liste = (e.clients ?? []).filter(c => `${c.id} ${c.nom} ${accents(c.etape)}`.toLowerCase().includes(filtre.toLowerCase()))
  const vus = useRef<Set<number>>(new Set())
  const [nouveaux, setNouveaux] = useState<Set<number>>(new Set())
  useEffect(() => {                                   // surligne les lignes qui apparaissent (ajout ou retour après récupération)
    const ids = new Set((e.clients ?? []).map(c => c.id))
    setNouveaux(new Set([...ids].filter(i => !vus.current.has(i))))
    vus.current = ids
  }, [JSON.stringify(e.clients?.map(c => c.id) ?? null)])
  const connus = e.clients ?? e.dernier_etat_connu ?? []

  const executer = async (url: string, methode: string, corps: unknown, requete: string) => {
    try { await api(url, methode, corps); setSql(['ALTER SESSION SET CONTAINER = XEPDB1;', requete, 'COMMIT;']); setEdition(null); setSuppression(null) }
    catch (x) { signaler((x as Error).message) }
  }
  const enregistrer = () => {
    const { nouveau, c } = edition!
    nouveau ? executer('/api/clients', 'POST', c, `INSERT INTO rman_demo.clients VALUES (${c.id},'${q(c.nom)}','${q(c.etape)}');`)
      : executer(`/api/clients/${c.id}`, 'PUT', c, `UPDATE rman_demo.clients SET nom='${q(c.nom)}', etape='${q(c.etape)}' WHERE id=${c.id};`)
  }
  return <>
    <Entete icone={Users} titre="Clients" texte="Table réelle RMAN_DEMO.CLIENTS. Un ajout fait dans SQL*Plus apparaît ici après son COMMIT.">
      <Badge ton={accessible ? 'vert' : 'rouge'}>{accessible ? `${e.clients!.length} clients lisibles` : e.table_clients ? 'Données temporairement inaccessibles' : 'Table non créée'}</Badge>
    </Entete>

    <div className="grid gap-4 lg:grid-cols-3" data-groupes>{groupes.map(g => {
      const membres = connus.filter(c => (g.ids as readonly number[]).includes(c.id))
      return <section key={g.cle} data-groupe={g.cle} className={`carte border-t-4 ${g.bord} ${!membres.length ? 'opacity-70' : ''}`}>
        <div className="flex items-center justify-between"><h2 className={'text-lg font-bold ' + g.texte}>{g.titre}</h2><span className="doux text-sm font-semibold">{g.quand}</span></div>
        <div className="mt-3 flex min-h-[2.75rem] flex-wrap gap-2">{membres.length ? membres.map(c =>
          <span key={c.id} className={`apparition flex items-center gap-2 rounded-xl px-3 py-2 text-lg font-bold text-white ${g.fond} ${!accessible ? 'opacity-50' : ''}`}>
            {!accessible && <Lock size={15} />}<span className="rounded-md bg-black/25 px-1.5 text-sm">{c.id}</span>{c.nom}</span>) : <span className="doux text-sm">pas encore insérés</span>}</div>
        <p className="doux mt-3 text-sm">{g.explication}</p></section>
    })}</div>

    <div className="carte mt-4"><div className="titre mb-3"><ListOrdered size={16} />Scénario : insertion progressive</div>
      <div className="flex flex-wrap gap-2"><BoutonOp cle="creer_tablespace" /><BoutonOp cle="creer_utilisateur" /><BoutonOp cle="creer_table" /><BoutonOp cle="clients_1_2" /><BoutonOp cle="clients_3_4" /><BoutonOp cle="clients_5_6" /></div></div>
    {e.erreur_clients && <div className="carte alerte mt-4 !border-oracle" data-erreur><div className="titre !text-oracle"><DatabaseZap size={16} />Erreur Oracle réelle</div><p className="mt-1 font-mono text-lg">{e.erreur_clients}</p>
      <p className="doux mt-1">Les clients existent toujours : ils sont seulement illisibles tant que le fichier n'est pas récupéré.</p></div>}
    <section className="carte mt-4">
      <div className="mb-3 flex gap-2"><div className="relative flex-1"><Search size={16} className="absolute left-3 top-2.5 text-zinc-400" /><input className="champ !pl-9" placeholder="Rechercher un client" value={filtre} onChange={x => setFiltre(x.target.value)} /></div>
        <button className="btn-rouge" data-ajouter disabled={!accessible || manuel} onClick={() => setEdition({ nouveau: true, c: { id: Math.max(0, ...e.clients!.map(c => c.id)) + 1, nom: '', etape: 'ajout depuis le Web' } })}><Plus size={16} />Ajouter</button></div>
      <table className="tableau"><thead><tr><th>ID</th><th>Nom</th><th>Étape</th><th>Groupe</th><th className="text-right">Actions</th></tr></thead>
        <tbody>{accessible && liste.map(c => { const g = groupeDe(c.id)
          return <tr key={c.id} data-client={c.id} className={nouveaux.has(c.id) ? 'flash apparition' : ''}><td className="font-mono">{c.id}</td><td className="text-lg font-bold">{c.nom}</td><td>{accents(c.etape)}</td>
            <td>{g ? <span className="inline-flex items-center gap-2 text-sm"><span className={'h-3 w-3 rounded-full ' + g.fond} />{g.quand}</span> : <span className="doux text-sm">hors scénario</span>}</td>
            <td className="text-right"><button className="btn !p-1.5" aria-label={'Modifier ' + c.nom} disabled={manuel} onClick={() => setEdition({ nouveau: false, c: { ...c } })}><Pencil size={15} /></button>{' '}
              <button className="btn !p-1.5" aria-label={'Supprimer ' + c.nom} disabled={manuel} onClick={() => setSuppression(c)}><Trash2 size={15} /></button></td></tr> })}</tbody></table>
      {!accessible && <p className="doux py-6 text-center">{e.table_clients ? 'Lecture impossible pour le moment.' : 'Créez la table pour commencer.'}</p>}
    </section>
    {!accessible && e.phase !== 'absent' && e.dernier_etat_connu && <p className="doux mt-2 text-sm">Les pastilles grisées montrent le <b>dernier état lu avant l'indisponibilité</b> (référence), pas les données actuelles.</p>}
    <section className="carte mt-4"><Commande outil="SQL" lignes={sql} /></section>

    {edition && <Modale titre={edition.nouveau ? 'Ajouter un client' : 'Modifier le client'} valider="Enregistrer" danger onFermer={() => setEdition(null)} onValider={enregistrer}>
      <div className="space-y-3">{(['id', 'nom', 'etape'] as const).map(k => <label key={k} className="block text-sm font-semibold capitalize">{k === 'etape' ? 'Étape' : k}
        <input name={k} required maxLength={30} type={k === 'id' ? 'number' : 'text'} min={1} disabled={k === 'id' && !edition.nouveau} autoFocus={k === 'nom'} className="champ mt-1" value={edition.c[k]}
          onChange={x => setEdition({ ...edition, c: { ...edition.c, [k]: k === 'id' ? Number(x.target.value) : x.target.value } })} /></label>)}</div>
    </Modale>}
    {suppression && <Modale titre="Supprimer le client" valider="Supprimer" danger onFermer={() => setSuppression(null)}
      onValider={() => executer(`/api/clients/${suppression.id}`, 'DELETE', undefined, `DELETE FROM rman_demo.clients WHERE id=${suppression.id};`)}>
      <p>Supprimer définitivement <b>{suppression.nom}</b> (ID {suppression.id}) de la table ? La suppression est validée immédiatement.</p></Modale>}
  </>
}
