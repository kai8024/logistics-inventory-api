import { useState } from 'react'
import { Plus, ShieldCheck, UserRound } from 'lucide-react'
import { useDebounced, useResource } from './api'
import { Empty, ErrorState, Loading, Notice, Pagination, SearchInput } from './components'
import { UserForm } from './Forms'
import { formatDate, formatNumber, roleLabels, type Page, type User } from './types'

export default function Users({ token }: { token: string }) {
  const [search, setSearch] = useState('')
  const [page, setPage] = useState(1)
  const [creating, setCreating] = useState(false)
  const [notice, setNotice] = useState('')
  const debounced = useDebounced(search)
  const resource = useResource<Page<User>>(`/users?page=${page}&page_size=10&search=${encodeURIComponent(debounced)}`, token)

  return <>
    <div className="page-heading"><div><h1>Usuarios</h1><p>Gestiona las cuentas y sus perfiles de acceso.</p></div><button className="button primary" onClick={() => setCreating(true)}><Plus size={19} />Nuevo usuario</button></div>
    <Notice message={notice} />
    <article className="panel table-panel">
      <div className="table-toolbar"><div><h2>Cuentas registradas</h2>{resource.data && <p>{formatNumber(resource.data.total)} cuentas</p>}</div><SearchInput value={search} onChange={value => { setSearch(value); setPage(1) }} placeholder="Buscar por correo" /></div>
      {resource.loading ? <Loading /> : resource.error ? <ErrorState message={resource.error} retry={resource.reload} /> : resource.data && <>
        {resource.data.items.length === 0 ? <Empty title="No se encontraron cuentas" description="Cambia la búsqueda o crea una nueva cuenta." /> : <div className="table-scroll"><table className="data-table users-table">
          <thead><tr><th>Usuario</th><th>Rol</th><th>Fecha de registro</th></tr></thead>
          <tbody>{resource.data.items.map(user => <tr key={user.id}><td data-label="Usuario"><div className="entity-cell"><span className="entity-icon"><UserRound size={21} /></span><strong>{user.email}</strong></div></td><td data-label="Rol"><span className={`role-tag role-${user.role}`}><ShieldCheck size={15} />{roleLabels[user.role]}</span></td><td data-label="Registro">{formatDate(user.created_at)}</td></tr>)}</tbody>
        </table></div>}
        <Pagination page={resource.data} onChange={setPage} />
      </>}
    </article>
    {creating && <UserForm token={token} onClose={() => setCreating(false)} onSuccess={() => { setCreating(false); setNotice('Usuario creado correctamente.'); resource.reload() }} />}
  </>
}
