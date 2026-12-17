import { useState } from 'react'
import { Package, Pencil, Plus, SlidersHorizontal, Trash2, Truck } from 'lucide-react'
import { useDebounced, useResource } from './api'
import { Empty, ErrorState, Loading, Notice, Pagination, SearchInput, StockBadge } from './components'
import { DeleteProductForm, OrderForm, ProductForm, StockForm } from './Forms'
import { formatNumber, type Page, type Product, type User } from './types'

type Modal = { kind: 'new' } | { kind: 'edit' | 'stock' | 'delete' | 'order'; product: Product }

export default function Inventory({ user, token }: { user: User; token: string }) {
  const [page, setPage] = useState(1)
  const [search, setSearch] = useState('')
  const [modal, setModal] = useState<Modal | null>(null)
  const [notice, setNotice] = useState('')
  const debounced = useDebounced(search)
  const resource = useResource<Page<Product>>(`/products?page=${page}&page_size=10&search=${encodeURIComponent(debounced)}`, token)
  const staff = user.role !== 'cliente'

  function saved(message: string, deleted = false) {
    setNotice(message)
    setModal(null)
    if (deleted && resource.data?.items.length === 1 && page > 1) setPage(value => value - 1)
    else resource.reload()
  }

  return <>
    <div className="page-heading"><div><h1>{staff ? 'Inventario' : 'Catálogo de productos'}</h1><p>{staff ? 'Administra los productos y las existencias del almacén.' : 'Consulta los productos disponibles y solicita un envío.'}</p></div>{staff && <button className="button primary" onClick={() => setModal({ kind: 'new' })}><Plus size={19} />Nuevo producto</button>}</div>
    <Notice message={notice} />
    <article className="panel table-panel">
      <div className="table-toolbar"><div><h2>Productos</h2>{resource.data && <p>{formatNumber(resource.data.total)} productos registrados</p>}</div><SearchInput value={search} onChange={value => { setSearch(value); setPage(1) }} placeholder="Buscar por nombre o SKU" /></div>
      {resource.loading ? <Loading /> : resource.error ? <ErrorState message={resource.error} retry={resource.reload} /> : resource.data && <>
        {resource.data.items.length === 0 ? <Empty title={search ? 'No se encontraron productos' : 'Aún no hay productos'} description={search ? 'Prueba con otro nombre o SKU.' : 'Los productos se mostrarán en este catálogo.'} action={staff && !search ? <button className="button primary" onClick={() => setModal({ kind: 'new' })}><Plus size={18} />Crear producto</button> : undefined} /> : <div className="table-scroll"><table className="data-table inventory-table">
          <thead><tr><th>Producto</th><th>SKU</th><th>Existencias</th><th>Disponibilidad</th><th className="text-right">Acciones</th></tr></thead>
          <tbody>{resource.data.items.map(product => <tr key={product.id}>
            <td data-label="Producto"><div className="entity-cell"><span className="entity-icon"><Package size={21} strokeWidth={1.8} /></span><span><strong>{product.name}</strong>{product.description && <small>{product.description}</small>}</span></div></td>
            <td data-label="SKU" className="sku">{product.sku}</td><td data-label="Existencias" className="table-primary"><span>{formatNumber(product.stock)} <span className="muted font-normal">uds.</span></span></td><td data-label="Disponibilidad"><StockBadge stock={product.stock} /></td>
            <td data-label="Acciones"><div className="row-actions">
              {staff ? <><button className="icon-button" title="Editar producto" aria-label={`Editar ${product.name}`} onClick={() => setModal({ kind: 'edit', product })}><Pencil size={17} /></button><button className="icon-button" title="Ajustar stock" aria-label={`Ajustar stock de ${product.name}`} onClick={() => setModal({ kind: 'stock', product })}><SlidersHorizontal size={18} /></button>{user.role === 'admin' && <button className="icon-button destructive" title="Eliminar producto" aria-label={`Eliminar ${product.name}`} onClick={() => setModal({ kind: 'delete', product })}><Trash2 size={17} /></button>}</> : <button className="button secondary small" disabled={product.stock === 0} onClick={() => setModal({ kind: 'order', product })}><Truck size={17} />Solicitar envío</button>}
            </div></td>
          </tr>)}</tbody>
        </table></div>}
        <Pagination page={resource.data} onChange={setPage} />
      </>}
    </article>
    {modal?.kind === 'new' && <ProductForm token={token} onClose={() => setModal(null)} onSuccess={() => saved('Producto creado correctamente.')} />}
    {modal?.kind === 'edit' && <ProductForm token={token} product={modal.product} onClose={() => setModal(null)} onSuccess={() => saved('Producto actualizado.')} />}
    {modal?.kind === 'stock' && <StockForm token={token} product={modal.product} onClose={() => setModal(null)} onSuccess={() => saved('Existencias actualizadas.')} />}
    {modal?.kind === 'delete' && <DeleteProductForm token={token} product={modal.product} onClose={() => setModal(null)} onSuccess={() => saved('Producto eliminado.', true)} />}
    {modal?.kind === 'order' && <OrderForm token={token} product={modal.product} onClose={() => setModal(null)} onSuccess={() => saved('Orden creada correctamente.')} />}
  </>
}
