export type AdminUserRow = {
  id: string
  email: string
  name: string | null
  is_active: boolean
  is_admin: boolean
  created_at: string
}

export type AdminUserListResponse = {
  users: AdminUserRow[]
}
