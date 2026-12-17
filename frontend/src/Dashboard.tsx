import { useState, type CSSProperties } from 'react'
import { AlertTriangle, Boxes, CheckCircle2, ClipboardList, Clock3, Package, Plus, Truck, type LucideIcon } from 'lucide-react'
import { useResource } from './api'
import { Empty, ErrorState, Loading, Notice, StatusBadge, useProductNames } from './components'
import { OrderForm, ProductForm } from './Forms'
import { formatDate, formatNumber, orderNumber, type Dashboard as DashboardData, type User } from './types'

function Metric({ label, value, description, icon: Icon, color }: { label: string; value: number; description: string; icon: LucideIcon; color: string }) {
  return <article className="metric-card">
    <div className="metric-top"><span>{label}</span><span className={`metric-icon metric-${color}`}><Icon size={23} strokeWidth={1.8} /></span></div>
    <strong>{formatNumber(value)}</strong><small>{description}</small>
  </article>
}

function StatusChart({ data }: { data: DashboardData }) {
  const total = data.orders
  const pending = total ? 100 * data.pending / total : 0
  const transit = total ? 100 * data.in_transit / total : 0
  const style = { '--pending-percent': `${pending}%`, '--transit-percent': `${pending + transit}%` } as CSSProperties
  const series = [
    { name: 'Pendientes', value: data.pending, color: 'pending' },
    { name: 'En tránsito', value: data.in_transit, color: 'transit' },
    { name: 'Entregadas', value: data.delivered, color: 'delivered' },
  ]
  return <article className="panel status-panel">
    <header className="panel-heading"><div><h2>Estado de los envíos</h2><p>Distribución de órdenes por estado</p></div></header>
    <div className={`donut ${total ? '' : 'donut-empty'}`} style={style} role="img" aria-label={`${total} órdenes: ${data.pending} pendientes, ${data.in_transit} en tránsito, ${data.delivered} entregadas`}>
      <div className="donut-inner"><strong>{formatNumber(total)}</strong><span>Órdenes</span></div>
    </div>
    <div className="chart-legend">{series.map(item => <div key={item.name}><span className={`legend-dot legend-${item.color}`} /><span>{item.name}</span><strong>{formatNumber(item.value)}</strong></div>)}</div>
  </article>
}

export default function Dashboard({ user, token, goToOrders, goToProducts }: { user: User; token: string; goToOrders: () => void; goToProducts: () => void }) {
  const resource = useResource<DashboardData>('/dashboard', token)
  const [modal, setModal] = useState<'product' | 'order' | null>(null)
  const [notice, setNotice] = useState('')
  const data = resource.data
  const names = useProductNames(data?.recent_orders || [], token)
  const staff = user.role !== 'cliente'
  const today = new Intl.DateTimeFormat('es-CO', { day: 'numeric', month: 'long', year: 'numeric' }).format(new Date())

  function saved(message: string) {
    setModal(null)
    setNotice(message)
    resource.reload()
  }

  return <>
    <div className="page-heading"><div><h1>Resumen general</h1><p>{today}</p></div><button className="button primary" onClick={() => setModal(staff ? 'product' : 'order')}><Plus size={19} />{staff ? 'Nuevo producto' : 'Nueva orden'}</button></div>
    <Notice message={notice} />
    {resource.loading ? <Loading /> : resource.error ? <ErrorState message={resource.error} retry={resource.reload} /> : data && <>
      <div className="metrics-grid">
        {staff ? <>
          <Metric label="Productos" value={data.products} description="Productos en catálogo" icon={Package} color="teal" />
          <Metric label="Unidades en stock" value={data.stock} description="Existencias disponibles" icon={Boxes} color="blue" />
          <Metric label="Total de órdenes" value={data.orders} description="Envíos registrados" icon={ClipboardList} color="purple" />
          <Metric label="Stock bajo" value={data.low_stock} description="5 unidades o menos" icon={AlertTriangle} color="amber" />
        </> : <>
          <Metric label="Mis órdenes" value={data.orders} description="Envíos registrados" icon={ClipboardList} color="teal" />
          <Metric label="Pendientes" value={data.pending} description="En preparación" icon={Clock3} color="amber" />
          <Metric label="En tránsito" value={data.in_transit} description="En camino a destino" icon={Truck} color="blue" />
          <Metric label="Entregadas" value={data.delivered} description="Envíos finalizados" icon={CheckCircle2} color="purple" />
        </>}
      </div>
      <div className="dashboard-grid">
        <article className="panel recent-panel">
          <header className="panel-heading"><div><h2>Órdenes recientes</h2><p>Últimas solicitudes de envío</p></div><button className="text-link" onClick={goToOrders}>Ver todas</button></header>
          {data.recent_orders.length === 0 ? <Empty title="Aún no hay órdenes" description="Las nuevas solicitudes aparecerán aquí." action={<button className="button secondary" onClick={() => setModal('order')}>Crear una orden</button>} /> : <div className="table-scroll"><table className="data-table recent-table"><thead><tr><th>Orden</th><th>Producto</th><th>Fecha</th><th>Estado</th></tr></thead><tbody>
            {data.recent_orders.map(order => <tr key={order.id}><td data-label="Orden" className="table-primary">{orderNumber(order.id)}</td><td data-label="Producto">{names[order.product_id] || `Producto #${order.product_id}`}</td><td data-label="Fecha">{formatDate(order.created_at)}</td><td data-label="Estado"><StatusBadge status={order.status} /></td></tr>)}
          </tbody></table></div>}
        </article>
        <StatusChart data={data} />
      </div>
      <article className="panel quick-panel"><header className="panel-heading"><div><h2>Acciones rápidas</h2><p>Accede a las tareas de tu operación</p></div></header>
        <div className="quick-grid">
          <button className="quick-action" onClick={goToProducts}><span className="quick-icon"><Package size={24} /></span><span><strong>{staff ? 'Gestionar inventario' : 'Consultar catálogo'}</strong><small>Productos y disponibilidad</small></span></button>
          <button className="quick-action" onClick={() => setModal('order')}><span className="quick-icon blue"><ClipboardList size={24} /></span><span><strong>Nueva orden</strong><small>Registrar una solicitud de envío</small></span></button>
          <button className="quick-action" onClick={goToOrders}><span className="quick-icon amber"><Truck size={24} /></span><span><strong>Seguimiento de envíos</strong><small>Consultar estados de entrega</small></span></button>
        </div>
      </article>
    </>}
    {modal === 'product' && <ProductForm token={token} onClose={() => setModal(null)} onSuccess={() => saved('Producto creado correctamente.')} />}
    {modal === 'order' && <OrderForm token={token} onClose={() => setModal(null)} onSuccess={() => saved('Orden creada correctamente.')} />}
  </>
}
