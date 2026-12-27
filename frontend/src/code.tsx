import { Fragment, useEffect, useRef, useState, ReactNode } from 'react'
import { Check, Copy, Maximize2, TerminalSquare, X } from 'lucide-react'

export function Copier({ texte }: { texte: string }) {
  const [ok, setOk] = useState(false)
  return <button className="btn !px-2.5 !py-1 !text-xs" onClick={() => { navigator.clipboard.writeText(texte); setOk(true); setTimeout(() => setOk(false), 1500) }}>
    {ok ? <Check size={14} /> : <Copy size={14} />}{ok ? 'Copié' : 'Copier'}</button>
}

const MOTS = /('(?:[^']|'')*'?)|\b(SELECT|FROM|WHERE|ORDER|BY|INSERT|INTO|VALUES|UPDATE|SET|DELETE|COMMIT|CREATE|ALTER|DROP|TABLE|TABLESPACE|USER|SESSION|SYSTEM|DATAFILE|SIZE|ONLINE|OFFLINE|IMMEDIATE|SHOW|PARAMETER|PRIMARY|KEY|NOT|NULL|QUOTA|UNLIMITED|AUTHENTICATION|DEFAULT|ARCHIVE|LOG|CURRENT|CONTAINER|BACKUP|RESTORE|RECOVER|INCREMENTAL|LEVEL|CUMULATIVE|TAG|VALIDATE|LIST|SUMMARY|DATABASE|PLUS|ARCHIVELOG|CONTROLFILE|COMPRESSED|BACKUPSET|TIME|AS|OF|ALL|ON)\b|\b(docker|exec|bash|sqlplus|rman|mv)\b|(\b\d+[KMG]?\b)/gi

function colorer(ligne: string): ReactNode[] {
  const out: ReactNode[] = []; let i = 0
  for (const m of ligne.matchAll(MOTS)) {
    out.push(ligne.slice(i, m.index))
    out.push(<span key={m.index} className={m[1] ? 'text-emerald-300' : m[2] ? 'font-semibold text-sky-300' : m[3] ? 'font-semibold text-violet-300' : 'text-amber-300'}>{m[0]}</span>)
    i = m.index! + m[0].length
  }
  out.push(ligne.slice(i))
  return out
}
/** Découpe une commande en clauses : le retour à la ligne se fait de préférence entre deux clauses. L'espace reste entre les morceaux. */
const COUPURE = /(?<!\b(?:ALTER|CREATE|DEFAULT|DROP|OF|BACKUP|RESTORE|RECOVER)) (?=TABLESPACE\b)| (?=(?:TAG|FROM|WHERE|ORDER BY|VALUES|DEFAULT|QUOTA|DATAFILE|SIZE|PLUS|INCLUDE|VALIDATE|SET CONTAINER|OFFLINE|ONLINE|mv|bash|sqlplus|rman|target)\b)| (?=\/opt\/)|(?<=,) /i
/** Affiche la commande entière, sans jamais modifier le texte (Copier utilise la commande d'origine). */
export const Code = ({ lignes, className = '' }: { lignes: string[]; className?: string }) =>
  <pre className={'console replie ' + className} data-code>{lignes.map((l, i) => <div key={i} className="pl-[2ch] -indent-[2ch]" data-ligne={l}>
    {l ? (/^\s*(--|#)/.test(l) ? [l] : l.split(COUPURE)).map((m, k) => <Fragment key={k}>{k > 0 && ' '}<span className="inline-block max-w-full indent-0">{colorer(m)}</span></Fragment>) : ' '}</div>)}</pre>

/** Sortie réelle d'Oracle : erreurs en rouge (ambre si elles sont voulues), réussites en vert. */
function ton(l: string, attendues: boolean) {
  if (/^(ORA-|SP2-|RMAN-\d)|^ERROR|ECHEC|Connexion interrompue/.test(l)) return attendues ? 'bg-amber-400/15 text-amber-300' : 'bg-red-500/20 text-red-300'
  if (/(Finished |complete\b|altered|created\.|rows? selected|Commit complete|validation complete|Récupération réussie)/.test(l)) return 'text-emerald-300'
  if (/^(Starting |RMAN>|SQL>)/.test(l)) return 'text-sky-300'
  return ''
}
export function Sortie({ lignes, attendues = false, className = '', vide = 'En attente de la sortie…', suivre = true, versErreur = false, plein: remplir = false, titre = 'Sortie réelle d’Oracle' }: { lignes: string[]; attendues?: boolean; className?: string; vide?: string; suivre?: boolean; versErreur?: boolean; plein?: boolean; titre?: string }) {
  const ref = useRef<HTMLPreElement>(null)
  const [plein, setPlein] = useState(false)
  useEffect(() => {
    const p = ref.current
    if (!suivre || !p) return
    const placer = () => {                          // la dernière erreur Oracle au milieu, sinon la fin de la sortie
      const e = versErreur ? Array.from(p.querySelectorAll<HTMLElement>('[data-err]')).pop() : undefined
      p.scrollTop = e ? p.scrollTop + e.getBoundingClientRect().top - p.getBoundingClientRect().top - p.clientHeight / 2 : p.scrollHeight
    }
    placer()
    const o = new ResizeObserver(placer); o.observe(p); return () => o.disconnect()
  }, [lignes.length, suivre, versErreur])
  useEffect(() => { if (!plein) return; const f = (e: KeyboardEvent) => e.key === 'Escape' && setPlein(false); addEventListener('keydown', f); return () => removeEventListener('keydown', f) }, [plein])
  const corps = lignes.length ? lignes.map((l, i) => <div key={i} data-err={/^(ORA-|SP2-|RMAN-\d)/.test(l) || undefined} className={ton(l, attendues)}>{l || ' '}</div>) : vide
  return <div className={remplir ? 'flex min-h-0 flex-1 flex-col' : 'min-w-0'} data-sortie>
    <div className="mb-1.5 flex items-center justify-between gap-2"><span className="titre"><TerminalSquare size={15} />{titre}</span>
      {!!lignes.length && <button className="btn !px-2.5 !py-1 !text-xs" data-agrandir onClick={() => setPlein(true)}><Maximize2 size={13} />Agrandir</button>}</div>
    <div className={'sortie ' + (remplir ? 'flex min-h-0 flex-1 flex-col' : '')}><pre ref={ref} className={`console replie ${remplir ? 'min-h-0 flex-1' : ''} ${className}`}>{corps}</pre></div>
    {plein && <div className="fixed inset-0 z-[60] flex flex-col gap-3 bg-black/80 p-6" role="dialog" aria-modal="true">
      <div className="flex justify-end gap-2"><Copier texte={lignes.join('\n')} /><button className="btn !py-1 !text-xs" onClick={() => setPlein(false)}><X size={14} />Fermer</button></div>
      <pre className="console replie min-h-0 flex-1 !text-lg">{corps}</pre></div>}
  </div>
}
