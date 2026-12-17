import { useState } from 'react'
import { Package, Check } from 'lucide-react'
import { api, useDebounced, useResource } from './api'
import { Dialog, ErrorState, FormActions, Loading, Notice, Pagination, SearchInput, StockBadge, useSubmission } from './components'
import { formatNumber, roleLabels, type Page, type Product, type Role } from './types'

interface FormProps {
  token: string
  onClose: () => void
  onSuccess: () => void
}

export function ProductForm({ token, product, onClose, onSuccess }: FormProps & { product?: Product }) {
  const [sku, setSku] = useState(product?.sku || '')
  const [name, setName] = useState(product?.name || '')
  const [description, setDescription] = useState(product?.description || '')
  const [stock, setStock] = useState('0')
  const submission = useSubmission(onSuccess)
  const fields = { sku: sku.trim(), name: name.trim(), description: description.trim() || null }
  return <Dialog title={product ? 'Editar producto' : 'Nuevo producto'} description="Completa los datos del artículo." onClose={onClose}>
    <form onSubmit={event => submission.submit(event, () => api(product ? `/products/${product.id}` : '/products', token, {
      method: product ? 'PUT' : 'POST', body: product ? fields : { ...fields, stock: Number(stock) },
    }))}>
      <div className="dialog-fields">
        <Notice message={submission.error} error />
        <label className="field">SKU<input required value={sku} onChange={event => setSku(event.target.value)} pattern="[A-Za-z0-9][A-Za-z0-9._\-]{0,63}" maxLength={64} placeholder="Ej. CAJA-01" /></label>
        <label className="field">Nombre<input required value={name} onChange={event => setName(event.target.value)} maxLength={120} placeholder="Nombre del producto" /></label>
        <label className="field">Descripción<textarea rows={3} value={description} onChange={event => setDescription(event.target.value)} maxLength={1000} placeholder="Detalles del artículo (opcional)" /></label>
        {!product && <label className="field">Stock inicial<input type="number" required min={0} max={2147483647} step={1} value={stock} onChange={event => setStock(event.target.value)} /></label>}
      </div>
      <FormActions label={product ? 'Guardar cambios' : 'Crear producto'} busy={submission.busy} onClose={onClose} />
    </form>
  </Dialog>
}

export function StockForm({ token, product, onClose, onSuccess }: FormProps & { product: Product }) {
  const [kind, setKind] = useState<'in' | 'out'>('in')
  const [amount, setAmount] = useState('1')
  const submission = useSubmission(onSuccess)
  const delta = Number(amount) * (kind === 'in' ? 1 : -1)
  return <Dialog title="Ajustar existencias" description={product.name} onClose={onClose}>
    <form onSubmit={event => submission.submit(event, () => api(`/products/${product.id}/stock`, token, { method: 'PATCH', body: { delta } }))}>
      <div className="dialog-fields">
        <Notice message={submission.error} error />
        <div className="stock-preview"><span>Existencias actuales</span><strong>{formatNumber(product.stock)} uds.</strong></div>
        <label className="field">Tipo de movimiento<select aria-label="Tipo de movimiento" value={kind} onChange={event => setKind(event.target.value as 'in' | 'out')}><option value="in">Entrada de stock</option><option value="out">Salida de stock</option></select></label>
        <label className="field">Cantidad<input type="number" required min={1} max={kind === 'out' ? product.stock : 2147483647 - product.stock} step={1} value={amount} onChange={event => setAmount(event.target.value)} /></label>
        <div className="stock-preview"><span>Existencias resultantes</span><strong>{formatNumber(product.stock + delta)} uds.</strong></div>
      </div>
      <FormActions label="Confirmar ajuste" busy={submission.busy} onClose={onClose} />
    </form>
  </Dialog>
}

export function DeleteProductForm({ token, product, onClose, onSuccess }: FormProps & { product: Product }) {
  const submission = useSubmission(onSuccess)
  return <Dialog title="Eliminar producto" description={`¿Deseas eliminar ${product.name} del catálogo?`} onClose={onClose}>
    <form onSubmit={event => submission.submit(event, () => api(`/products/${product.id}`, token, { method: 'DELETE' }))}>
      <div className="dialog-fields"><Notice message={submission.error} error /><p className="muted">El producto solo se puede eliminar si no tiene órdenes asociadas.</p></div>
      <FormActions label="Eliminar producto" danger busy={submission.busy} onClose={onClose} />
    </form>
  </Dialog>
}

function ProductPicker({ token, selected, onSelect }: { token: string; selected: Product | null; onSelect: (product: Product) => void }) {
  const [search, setSearch] = useState('')
  const [page, setPage] = useState(1)
  const debounced = useDebounced(search)
  const resource = useResource<Page<Product>>(`/products?page=${page}&page_size=5&search=${encodeURIComponent(debounced)}`, token)
  return <div className="product-picker">
    <SearchInput value={search} onChange={value => { setSearch(value); setPage(1) }} placeholder="Buscar producto por nombre o SKU" />
    {resource.loading ? <Loading /> : resource.error ? <ErrorState message={resource.error} retry={resource.reload} /> : resource.data && <>
      {resource.data.items.length === 0 && <p className="muted p-3">No se encontraron productos.</p>}
      {resource.data.items.map(product => <button className={`product-option ${selected?.id === product.id ? 'selected' : ''}`} type="button" key={product.id} disabled={product.stock === 0} onClick={() => onSelect(product)}>
        <span className="product-option-icon"><Package size={21} /></span>
        <span className="option-info"><strong>{product.name}</strong><small>{product.sku}</small></span>
        <span>{formatNumber(product.stock)} uds.</span>{selected?.id === product.id && <Check size={17} />}
      </button>)}
      <Pagination page={resource.data} onChange={setPage} />
    </>}
  </div>
}

export function OrderForm({ token, product, onClose, onSuccess }: FormProps & { product?: Product }) {
  const [selected, setSelected] = useState<Product | null>(product || null)
  const [choosing, setChoosing] = useState(!product)
  const [quantity, setQuantity] = useState('1')
  const [address, setAddress] = useState('')
  const submission = useSubmission(onSuccess)
  return <Dialog title="Nueva orden de envío" description="Selecciona un producto y la dirección de entrega." onClose={onClose}>
    <form onSubmit={event => submission.submit(event, () => {
      if (!selected) return Promise.reject(new Error('Selecciona un producto'))
      return api('/orders', token, { method: 'POST', body: { product_id: selected.id, quantity: Number(quantity), delivery_address: address.trim() } })
    })}>
      <div className="dialog-fields">
        <Notice message={submission.error} error />
        <div className="field">Producto
          {selected && <div className="selected-product"><Package size={22} /><div><strong>{selected.name}</strong><small>{selected.sku} · {formatNumber(selected.stock)} disponibles</small></div><StockBadge stock={selected.stock} /><button className="text-link" type="button" onClick={() => setChoosing(value => !value)}>{choosing ? 'Cerrar' : 'Cambiar'}</button></div>}
        </div>
        {choosing && <ProductPicker token={token} selected={selected} onSelect={value => { setSelected(value); setQuantity('1'); setChoosing(false) }} />}
        <label className="field">Cantidad<input type="number" value={quantity} onChange={event => setQuantity(event.target.value)} required min={1} max={selected?.stock || 1} step={1} /></label>
        <label className="field">Dirección de entrega<textarea required rows={3} maxLength={300} value={address} onChange={event => setAddress(event.target.value)} placeholder="Calle, número, ciudad" /></label>
      </div>
      <div className="form-actions"><button className="button secondary" type="button" onClick={onClose}>Cancelar</button><button type="submit" className="button primary" disabled={submission.busy || !selected || selected.stock === 0}>{submission.busy ? 'Creando…' : 'Crear orden'}</button></div>
    </form>
  </Dialog>
}

export function UserForm({ token, onClose, onSuccess }: FormProps) {
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [role, setRole] = useState<Role>('cliente')
  const submission = useSubmission(onSuccess)
  return <Dialog title="Nuevo usuario" description="Define el perfil de acceso de la cuenta." onClose={onClose}>
    <form onSubmit={event => submission.submit(event, () => api('/users', token, { method: 'POST', body: { email, password, role } }))}>
      <div className="dialog-fields">
        <Notice message={submission.error} error />
        <label className="field">Correo electrónico<input type="email" value={email} required onChange={event => setEmail(event.target.value)} placeholder="usuario@empresa.com" /></label>
        <label className="field">Contraseña<input type="password" autoComplete="new-password" value={password} required minLength={12} maxLength={128} onChange={event => setPassword(event.target.value)} placeholder="Mínimo 12 caracteres" /></label>
        <label className="field">Rol<select aria-label="Rol" value={role} onChange={event => setRole(event.target.value as Role)}>{Object.entries(roleLabels).map(([value, label]) => <option key={value} value={value}>{label}</option>)}</select></label>
      </div>
      <FormActions label="Crear usuario" busy={submission.busy} onClose={onClose} />
    </form>
  </Dialog>
}
