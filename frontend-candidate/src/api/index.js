import http from './http'

export const authApi = {
  sendCode: (phone) => http.post('/app/auth/send-code', { phone }),
  login: (data) => http.post('/app/auth/login', data),
  logout: () => http.post('/app/auth/logout'),
  me: () => http.get('/app/auth/me')
}

export const profileApi = {
  get: () => http.get('/app/profile'),
  update: (data) => http.put('/app/profile', data),
  orgs: () => http.get('/app/orgs')
}

export const examApi = {
  list: () => http.get('/app/exams'),
  detail: (id) => http.get(`/app/exams/${id}`),
  scan: (code) => http.post('/app/scan', { code }),
  supplement: (id, data) => http.post(`/app/exams/${id}/supplement`, data),
  entry: (id) => http.get(`/app/exams/${id}/entry`),
  start: (id) => http.post(`/app/exams/${id}/start`),
  save: (id, data) => http.post(`/app/exams/${id}/save`, data),
  submit: (id, data) => http.post(`/app/exams/${id}/submit`, data),
  reportSwitch: (id, data) => http.post(`/app/exams/${id}/switch`, data),
  result: (id) => http.get(`/app/exams/${id}/result`),
  records: () => http.get('/app/records')
}
