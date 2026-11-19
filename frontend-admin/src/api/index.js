import http from './http'

export const authApi = {
  login: (data) => http.post('/admin/auth/login', data),
  me: () => http.get('/admin/auth/me'),
  logout: () => http.post('/admin/auth/logout'),
  password: (data) => http.post('/admin/auth/password', data)
}

export const dashboardApi = {
  get: () => http.get('/admin/dashboard')
}

export const syllabusApi = {
  list: (params) => http.get('/admin/syllabi', { params }),
  detail: (id) => http.get(`/admin/syllabi/${id}`),
  options: () => http.get('/admin/syllabi/options'),
  create: (data) => http.post('/admin/syllabi', data),
  rename: (id, data) => http.put(`/admin/syllabi/${id}`, data),
  remove: (id) => http.delete(`/admin/syllabi/${id}`),
  addCategory: (id, data) => http.post(`/admin/syllabi/${id}/categories`, data),
  updateCategory: (id, cid, data) => http.put(`/admin/syllabi/${id}/categories/${cid}`, data),
  removeCategory: (id, cid) => http.delete(`/admin/syllabi/${id}/categories/${cid}`),
  publish: (id, data) => http.post(`/admin/syllabi/${id}/publish`, data),
  import: (file) => upload('/admin/syllabi/import', file),
  templateUrl: '/api/admin/syllabi/template'
}

export const questionApi = {
  list: (params) => http.get('/admin/questions', { params }),
  detail: (id) => http.get(`/admin/questions/${id}`),
  create: (data) => http.post('/admin/questions', data),
  update: (id, data) => http.put(`/admin/questions/${id}`, data),
  remove: (id) => http.delete(`/admin/questions/${id}`),
  batchStatus: (data) => http.post('/admin/questions/batch-status', data),
  import: (file) => upload('/admin/questions/import', file),
  templateUrl: '/api/admin/questions/template',
  uploadImage: (file) => upload('/admin/upload', file)
}

export const paperApi = {
  list: (params) => http.get('/admin/papers', { params }),
  detail: (id) => http.get(`/admin/papers/${id}`),
  capacity: (params) => http.get('/admin/papers/capacity', { params }),
  draw: (data) => http.post('/admin/papers/draw', data),
  create: (data) => http.post('/admin/papers', data),
  update: (id, data) => http.put(`/admin/papers/${id}`, data),
  publish: (id, status) => http.post(`/admin/papers/${id}/publish`, { status }),
  remove: (id) => http.delete(`/admin/papers/${id}`)
}

export const examApi = {
  list: (params) => http.get('/admin/exams', { params }),
  detail: (id) => http.get(`/admin/exams/${id}`),
  create: (data) => http.post('/admin/exams', data),
  update: (id, data) => http.put(`/admin/exams/${id}`, data),
  publish: (id) => http.post(`/admin/exams/${id}/publish`),
  end: (id) => http.post(`/admin/exams/${id}/end`),
  remove: (id) => http.delete(`/admin/exams/${id}`),
  applications: (id, params) => http.get(`/admin/exams/${id}/applications`, { params }),
  approve: (id, aid) => http.post(`/admin/exams/${id}/applications/${aid}/approve`),
  reject: (id, aid) => http.post(`/admin/exams/${id}/applications/${aid}/reject`),
  createStudent: (id, aid) => http.post(`/admin/exams/${id}/applications/${aid}/create-student`),
  results: (id) => http.get(`/admin/exams/${id}/results`),
  record: (id, rid) => http.get(`/admin/exams/${id}/records/${rid}`),
  exportUrl: (id) => `/api/admin/exams/${id}/results/export`,
  answerSheet: (id) => http.get(`/admin/exams/${id}/answer-sheet`),
  entryCode: (id) => http.get(`/admin/exams/${id}/entry-code`)
}

export const studentApi = {
  list: (params) => http.get('/admin/students', { params }),
  create: (data) => http.post('/admin/students', data),
  update: (id, data) => http.put(`/admin/students/${id}`, data),
  remove: (id) => http.delete(`/admin/students/${id}`),
  batchDelete: (ids) => http.post('/admin/students/batch-delete', { ids }),
  import: (file) => upload('/admin/students/import', file),
  templateUrl: '/api/admin/students/template'
}

export const orgApi = {
  list: (params) => http.get('/admin/orgs', { params }),
  options: (params) => http.get('/admin/orgs/options', { params }),
  create: (data) => http.post('/admin/orgs', data),
  update: (id, data) => http.put(`/admin/orgs/${id}`, data),
  remove: (id) => http.delete(`/admin/orgs/${id}`),
  batchDelete: (ids) => http.post('/admin/orgs/batch-delete', { ids }),
  import: (file) => upload('/admin/orgs/import', file),
  templateUrl: '/api/admin/orgs/template'
}

export const accountApi = {
  list: (params) => http.get('/admin/accounts', { params }),
  create: (data) => http.post('/admin/accounts', data),
  update: (id, data) => http.put(`/admin/accounts/${id}`, data),
  remove: (id) => http.delete(`/admin/accounts/${id}`),
  reset: (id) => http.post(`/admin/accounts/${id}/reset-password`),
  kick: (id) => http.post(`/admin/accounts/${id}/kick`),
  status: (id, status) => http.post(`/admin/accounts/${id}/status`, { status })
}

export const roleApi = {
  list: (params) => http.get('/admin/roles', { params }),
  detail: (id) => http.get(`/admin/roles/${id}`),
  menus: () => http.get('/admin/roles/menus'),
  create: (data) => http.post('/admin/roles', data),
  update: (id, data) => http.put(`/admin/roles/${id}`, data),
  remove: (id) => http.delete(`/admin/roles/${id}`)
}

export const dictApi = {
  types: (params) => http.get('/admin/dicts/types', { params }),
  createType: (data) => http.post('/admin/dicts/types', data),
  updateType: (id, data) => http.put(`/admin/dicts/types/${id}`, data),
  removeType: (id) => http.delete(`/admin/dicts/types/${id}`),
  items: (id, params) => http.get(`/admin/dicts/types/${id}/items`, { params }),
  createItem: (id, data) => http.post(`/admin/dicts/types/${id}/items`, data),
  updateItem: (id, data) => http.put(`/admin/dicts/items/${id}`, data),
  removeItem: (id) => http.delete(`/admin/dicts/items/${id}`),
  sort: (id, ids) => http.put(`/admin/dicts/types/${id}/items/sort`, { ids })
}

function upload(url, file) {
  const form = new FormData()
  form.append('file', file)
  return http.post(url, form, { headers: { 'Content-Type': 'multipart/form-data' } })
}
