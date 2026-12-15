// Shapes returned by the API. Money comes as a string so no paise are lost in JSON.

export type Role = 'sales' | 'manager'
export type OrderStatus = 'pending_approval' | 'completed' | 'rejected' | 'cancelled'

export interface Page<T> {
  items: T[]
  total: number
  page: number
  page_size: number
}

export interface User {
  id: number
  name: string
  email: string
  role: Role
  is_active: boolean
}

export interface Session {
  user: User
  approval_limit: number
}

export interface Customer {
  id: number
  name: string
  email: string | null
  phone: string
  gstin: string | null
  address: string
  is_active: boolean
}

export interface Product {
  id: number
  sku: string
  name: string
  unit: string
  price: string
  tax_rate: string
  on_hand: number
  reserved: number
  available: number
  reorder_level: number
  is_active: boolean
}

interface Ref {
  id: number
  name: string
}

type ProductRef = Pick<Product, 'id' | 'sku' | 'name' | 'unit'>

export interface StockMovement {
  id: number
  product: ProductRef
  type: 'opening' | 'received' | 'correction' | 'sale'
  quantity: number
  balance_after: number
  order_id: number | null
  user: Ref
  note: string
  created_at: string
}

export interface Approval {
  status: 'pending' | 'approved' | 'rejected' | 'withdrawn'
  limit_amount: string
  requested_at: string
  decided_by: Ref | null
  decided_at: string | null
  comment: string
}

export interface OrderSummary {
  id: number
  number: string
  customer: Ref
  created_by: Ref
  status: OrderStatus
  total: string
  created_at: string
  approval: Approval | null
}

export interface Order extends Omit<OrderSummary, 'customer'> {
  customer: Customer
  subtotal: string
  tax: string
  notes: string
  completed_at: string | null
  items: {
    id: number
    product: ProductRef
    quantity: number
    unit_price: string
    tax_rate: string
    line_total: string
  }[]
  events: { id: number; message: string; user: Ref; created_at: string }[]
  emails: {
    id: number
    recipient: string
    subject: string
    status: 'pending' | 'sent' | 'failed'
    attempts: number
    created_at: string
    sent_at: string | null
  }[]
  can_decide: boolean
  can_cancel: boolean
}

export interface DaySales {
  day: string
  amount: string
  orders: number
}

export interface Dashboard {
  days: number
  sales_total: string
  previous_sales_total: string
  orders_created: number
  orders_by_status: Record<OrderStatus, number>
  sales_by_day: DaySales[]
  top_products: { name: string; sku: string; unit: string; quantity: number; amount: string }[]
  approvals: { waiting: number; waiting_value: string; approved: number; rejected: number }
  waiting_orders: OrderSummary[]
  inventory: {
    active_products: number
    stock_value: string
    low_stock: number
    out_of_stock: number
  }
  low_stock_products: Product[]
}
