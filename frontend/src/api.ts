export class ErreurApi extends Error { constructor(message: string, public code: number) { super(message) } }

export async function api<T = unknown>(url: string, method = 'GET', corps?: unknown): Promise<T> {
  let r: Response
  try {
    r = await fetch(url, { method, headers: { 'X-RMAN': '1', 'Content-Type': 'application/json' }, body: corps ? JSON.stringify(corps) : undefined })
  } catch { throw new ErreurApi('Serveur injoignable', 0) }
  if (!r.ok) {
    const d = await r.json().catch(() => ({}))
    throw new ErreurApi(typeof d.detail === 'string' ? d.detail : 'Saisie refusée (valeur invalide)', r.status)
  }
  return r.json()
}
export const octets = (n?: number | null) => n == null ? '—' : n >= 1e9 ? (n / 1073741824).toFixed(2) + ' Go' : n >= 1e6 ? (n / 1048576).toFixed(1) + ' Mo' : Math.round(n / 1024) + ' Ko'
