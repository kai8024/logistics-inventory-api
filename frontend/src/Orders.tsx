import { useState } from 'react'
import { Check, Clock3, Eye, MapPin, Plus, Truck } from 'lucide-react'
import { api, errorMessage, useResource } from './api'
import { Dialog, Empty, ErrorState, Loading, Notice, Pagination, StatusBadge, useProductNames } from './components'
import { OrderForm } from './Forms'
import { formatDate, formatNumber, orderNumber, statusLabels, type Order, type OrderStatus, type Page, type User } from './types'

const stages: OrderStatus[] = ['pendiente', 'en_transito', 'entregado']

function OrderDetail({ order, product, onClose }: { order: Order; product: string; onClose: () => void }) {
  const current = stages.indexOf(order.status)
  const icons = [Clock3, Truck, Check]
  return <Dialog title={orderNumber(order.id)} description={`Registrada el ${formatDate(order.created_at)}`} onClose={onClose}>
    <div className="dialog-fields">
      <StatusBadge status={order.status} />
      <dl className="order-detail"><div><dt>Producto</dt><dd>{product}</dd></div><div><dt>Cantidad</dt><dd>{formatNumber(order.quantity)} unidades</dd></div><div><dt>Dirección de entrega</dt><dd><MapPin size={18} />{order.delivery_address}</dd></div></dl>
      <div className="tracking-steps" aria-label="Progreso del envío">{stages.map((stage, index) => {
        const Icon = icons[index]
        return <div className={`tracking-step ${index <= current ? 'complete' : ''}`} key={stage}><span><Icon size={21} /></span><small>{statusLabels[stage]}</small></div>
      })}</div>
    </div>
    <div className="form-actions"><button className="button secondary" onClick={onClose}>Cerrar</button></div>
  </Dialog>
}

export default function Orders({ user, token }: { user: User; token: string }) {
  const [page, setPage] = useState(1)
  const [status, setStatus] = useState<OrderStatus | ''>('')
  const [create, setCreate] = useState(false)
  const [detail, setDetail] = useState<Order | null>(null)
  const [notice, setNotice] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState<number | null>(null)
  const resource = useResource<Page<Order>>(`/orders?page=${page}&page_size=10${status ? `&status=${status}` : ''}`, token)
  const names = useProductNames(resource.data?.items || [], token)
  const staff = user.role !== 'cliente'

  async function advance(order: Order) {
    const next = stages[stages.indexOf(order.status) + 1]
    if (!next || busy !== null) return
    setBusy(order.id)
    setNotice('')
    setError('')
    try {
      await api(`/orders/${order.id}/status`, token, { method: 'PATCH', body: { status: next } })
      setNotice(`${orderNumber(order.id)}: ${statusLabels[next]}.`)
      if (status && resource.data?.items.length === 1 && page > 1) setPage(value => value - 1)
      else resource.reload()
    } catch (cause) {
      setError(errorMessage(cause))
    } finally {
      setBusy(null)
    }
  }

  return <>
    <div className="page-heading"><div><h1>{staff ? 'Órdenes de envío' : 'Mis órdenes'}</h1><p>{staff ? 'Consulta las solicitudes y actualiza el estado de los envíos.' : 'Consulta tus solicitudes y el seguimiento de cada envío.'}</p></div><button className="button primary" onClick={() => setCreate(true)}><Plus size={19} />Nueva orden</button></div>
    <Notice message={error || notice} error={!!error} />
    <article className="panel table-panel">
      <div className="table-toolbar"><div><h2>{staff ? 'Todos los envíos' : 'Mis envíos'}</h2>{resource.data && <p>{formatNumber(resource.data.total)} órdenes</p>}</div><label className="filter-label">Estado<select aria-label="Estado" value={status} onChange={event => { setStatus(event.target.value as OrderStatus | ''); setPage(1) }}><option value="">Todos los estados</option>{stages.map(stage => <option key={stage} value={stage}>{statusLabels[stage]}</option>)}</select></label></div>
      {resource.loading ? <Loading /> : resource.error ? <ErrorState message={resource.error} retry={resource.reload} /> : resource.data && <>
        {resource.data.items.length === 0 ? <Empty title={status ? 'No hay órdenes con este estado' : 'Aún no hay órdenes'} description={status ? 'Selecciona otro estado para consultar los envíos.' : 'Registra una solicitud de envío para comenzar.'} action={!status ? <button className="button primary" onClick={() => setCreate(true)}><Plus size={18} />Crear orden</button> : undefined} /> : <div className="table-scroll"><table className="data-table orders-table">
          <thead><tr><th>Orden</th><th>Producto</th><th>Cantidad</th><th>Dirección</th><th>Estado</th><th className="text-right">Acciones</th></tr></thead>
          <tbody>{resource.data.items.map(order => <tr key={order.id}>
            <td data-label="Orden"><strong className="table-primary">{orderNumber(order.id)}</strong><small className="table-subtitle">{formatDate(order.created_at)}</small></td><td data-label="Producto">{names[order.product_id] || `Producto #${order.product_id}`}</td><td data-label="Cantidad">{formatNumber(order.quantity)}</td><td data-label="Dirección" className="address-cell">{order.delivery_address}</td><td data-label="Estado"><StatusBadge status={order.status} /></td>
            <td data-label="Acciones"><div className="row-actions"><button className="icon-button" aria-label={`Ver ${orderNumber(order.id)}`} title="Ver detalles" onClick={() => setDetail(order)}><Eye size={18} /></button>{staff && order.status !== 'entregado' && <button className="button secondary small" disabled={busy !== null} onClick={() => advance(order)}>{order.status === 'pendiente' ? <Truck size={16} /> : <Check size={16} />}{busy === order.id ? 'Guardando…' : order.status === 'pendiente' ? 'Iniciar tránsito' : 'Marcar entregado'}</button>}</div></td>
          </tr>)}</tbody>
        </table></div>}
        <Pagination page={resource.data} onChange={setPage} />
      </>}
    </article>
    {create && <OrderForm token={token} onClose={() => setCreate(false)} onSuccess={() => { setCreate(false); setNotice('Orden creada correctamente.'); setStatus(''); setPage(1); resource.reload() }} />}
    {detail && <OrderDetail order={detail} product={names[detail.product_id] || `Producto #${detail.product_id}`} onClose={() => setDetail(null)} />}
  </>
}
