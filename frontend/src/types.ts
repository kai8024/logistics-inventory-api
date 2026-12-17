export type Role = 'admin' | 'operador' | 'cliente'
export type OrderStatus = 'pendiente' | 'en_transito' | 'entregado'

export interface User {
  id: number
  email: string
  role: Role
  created_at: string
}

export interface Product {
  id: number
  sku: string
  name: string
  description: string | null
  stock: number
  created_at: string
}

export interface Order {
  id: number
  user_id: number
  product_id: number
  quantity: number
  delivery_address: string
  status: OrderStatus
  created_at: string
}

export interface Page<T> {
  items: T[]
  page: number
  page_size: number
  total: number
}

export interface Dashboard {
  products: number
  stock: number
  low_stock: number
  orders: number
  pending: number
  in_transit: number
  delivered: number
  recent_orders: Order[]
}

export const roleLabels: Record<Role, string> = {
  admin: 'Administrador',
  operador: 'Operador',
  cliente: 'Cliente',
}

export const statusLabels: Record<OrderStatus, string> = {
  pendiente: 'Pendiente',
  en_transito: 'En tránsito',
  entregado: 'Entregado',
}

export function formatNumber(value: number) {
  return new Intl.NumberFormat('es-CO').format(value)
}

export function formatDate(value: string) {
  const date = new Date(value)
  return new Intl.DateTimeFormat('es-CO', { day: '2-digit', month: 'short', year: 'numeric' }).format(date)
}

export const orderNumber = (id: number) => `ORD-${String(id).padStart(4, '0')}`
