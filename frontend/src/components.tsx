import { useEffect, useRef, useState, type FormEvent, type ReactNode } from 'react'
import { AlertCircle, Box, CheckCircle2, ChevronLeft, ChevronRight, CircleAlert, LoaderCircle, PackageOpen, Search, X } from 'lucide-react'
import { api, errorMessage } from './api'
import { formatNumber, statusLabels, type Order, type OrderStatus, type Page, type Product } from './types'

export function Brand({ light = false }: { light?: boolean }) {
  return <div className={`brand ${light ? 'brand-light' : ''}`}>
    <div className="brand-mark"><Box size={24} strokeWidth={2.1} /></div>
    <div><strong>Nexo<span> Logístico</span></strong><small>Inventario y envíos</small></div>
  </div>
}

export function Notice({ message, error = false }: { message: string; error?: boolean }) {
  if (!message) return null
  const Icon = error ? AlertCircle : CheckCircle2
  return <div role={error ? 'alert' : 'status'} className={`notice ${error ? 'notice-error' : 'notice-success'}`}>
    <Icon size={19} /><span>{message}</span>
  </div>
}

export function Loading() {
  return <div className="data-state" role="status"><LoaderCircle className="animate-spin" size={26} /><p>Cargando información…</p></div>
}

export function ErrorState({ message, retry }: { message: string; retry: () => void }) {
  return <div className="data-state"><CircleAlert size={30} /><p>{message}</p><button type="button" className="button secondary" onClick={retry}>Reintentar</button></div>
}

export function Empty({ title, description, action }: { title: string; description: string; action?: ReactNode }) {
  return <div className="data-state empty-state">
    <div className="empty-icon"><PackageOpen size={32} strokeWidth={1.6} /></div>
    <h3>{title}</h3><p>{description}</p>{action}
  </div>
}

export function StatusBadge({ status }: { status: OrderStatus }) {
  return <span className={`status-badge status-${status}`}><span className="status-dot" />{statusLabels[status]}</span>
}

export function StockBadge({ stock }: { stock: number }) {
  const state = stock === 0 ? 'out' : stock <= 5 ? 'low' : 'available'
  const label = stock === 0 ? 'Agotado' : stock <= 5 ? 'Stock bajo' : 'Disponible'
  return <span className={`stock-badge stock-${state}`}><span className="status-dot" />{label}</span>
}

export function SearchInput({ value, onChange, placeholder }: { value: string; onChange: (value: string) => void; placeholder: string }) {
  return <label className="search-input"><Search size={18} />
    <input aria-label={placeholder} placeholder={placeholder} type="search" value={value} onChange={event => onChange(event.target.value)} onKeyDown={event => { if (event.key === 'Enter') event.preventDefault() }} />
  </label>
}

export function Pagination<T>({ page, onChange }: { page: Page<T>; onChange: (number: number) => void }) {
  const last = Math.max(1, Math.ceil(page.total / page.page_size))
  const start = page.total === 0 ? 0 : (page.page - 1) * page.page_size + 1
  const end = Math.min(page.page * page.page_size, page.total)
  return <div className="pagination">
    <span>{formatNumber(start)}–{formatNumber(end)} de {formatNumber(page.total)} resultados</span>
    <div className="flex items-center gap-3">
      <button className="icon-button" type="button" aria-label="Página anterior" disabled={page.page <= 1} onClick={() => onChange(page.page - 1)}><ChevronLeft size={19} /></button>
      <span>Página {page.page} de {last}</span>
      <button className="icon-button" type="button" aria-label="Página siguiente" disabled={page.page >= last} onClick={() => onChange(page.page + 1)}><ChevronRight size={19} /></button>
    </div>
  </div>
}

export function Dialog({ title, description, onClose, children }: { title: string; description?: string; onClose: () => void; children: ReactNode }) {
  const dialog = useRef<HTMLDialogElement>(null)
  useEffect(() => {
    const element = dialog.current
    element?.showModal()
    return () => element?.close()
  }, [])
  return <dialog ref={dialog} className="dialog" aria-labelledby="dialog-title" onCancel={event => { event.preventDefault(); onClose() }}>
    <div className="dialog-heading">
      <div><h2 id="dialog-title">{title}</h2>{description && <p>{description}</p>}</div>
      <button className="icon-button" aria-label="Cerrar ventana" onClick={onClose}><X size={21} /></button>
    </div>
    {children}
  </dialog>
}

export function FormActions({ label, busy, onClose, danger = false }: { label: string; busy: boolean; onClose: () => void; danger?: boolean }) {
  return <div className="form-actions">
    <button className="button secondary" type="button" onClick={onClose} disabled={busy}>Cancelar</button>
    <button className={`button ${danger ? 'danger' : 'primary'}`} type="submit" disabled={busy}>
      {busy && <LoaderCircle size={17} className="animate-spin" />}{label}
    </button>
  </div>
}

export function useSubmission(onSuccess: () => void) {
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  async function submit(event: FormEvent, action: () => Promise<unknown>) {
    event.preventDefault()
    if (busy) return
    setBusy(true)
    setError('')
    try {
      await action()
      onSuccess()
    } catch (cause) {
      setError(errorMessage(cause))
    } finally {
      setBusy(false)
    }
  }

  return { busy, error, submit }
}

export function useProductNames(orders: Order[], token: string) {
  const ids = [...new Set(orders.map(order => order.product_id))].sort((a, b) => a - b).join(',')
  const [names, setNames] = useState<Record<number, string>>({})
  useEffect(() => {
    const controller = new AbortController()
    if (!ids) return () => controller.abort()
    Promise.all(ids.split(',').map(async id => {
      const product = await api<Product>(`/products/${id}`, token, { signal: controller.signal }).catch(() => null)
      return [id, product?.name || `Producto #${id}`] as const
    })).then(entries => {
      if (!controller.signal.aborted) setNames(Object.fromEntries(entries))
    })
    return () => controller.abort()
  }, [ids, token])
  return names
}
