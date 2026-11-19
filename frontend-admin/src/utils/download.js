import http from '../api/http'

export async function downloadFile(url, filename) {
  const blob = await http.get(url, { responseType: 'blob' })
  const link = document.createElement('a')
  const href = URL.createObjectURL(new Blob([blob]))
  link.href = href
  link.download = filename
  document.body.appendChild(link)
  link.click()
  document.body.removeChild(link)
  URL.revokeObjectURL(href)
}
