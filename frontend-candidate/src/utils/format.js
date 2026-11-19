export function formatTime(value) {
  if (!value) return ''
  return String(value).slice(0, 16)
}

export function durationMinutes(start, end) {
  if (!start || !end) return 0
  const s = new Date(String(start).replace(' ', 'T'))
  const e = new Date(String(end).replace(' ', 'T'))
  return Math.max(0, Math.round((e - s) / 60000))
}

export function formatSeconds(seconds) {
  const total = Math.max(0, Math.floor(seconds))
  const h = Math.floor(total / 3600)
  const m = Math.floor((total % 3600) / 60)
  const s = total % 60
  const pad = (n) => String(n).padStart(2, '0')
  return h > 0 ? `${pad(h)}:${pad(m)}:${pad(s)}` : `${pad(m)}:${pad(s)}`
}

export function durationText(seconds) {
  const total = Math.max(0, Math.floor(seconds || 0))
  const m = Math.floor(total / 60)
  const s = total % 60
  if (m >= 60) {
    const h = Math.floor(m / 60)
    return `${h} 小时 ${m % 60} 分`
  }
  return s ? `${m} 分 ${s} 秒` : `${m} 分钟`
}

export function maskPhone(phone) {
  return phone ? String(phone).replace(/(\d{3})\d{4}(\d{4})/, '$1****$2') : ''
}

export const EXAM_STATUS_TEXT = { not_started: '未开始', ongoing: '进行中', ended: '已结束' }
export const EXAM_STATUS_CLASS = { not_started: 'blue', ongoing: 'green', ended: 'orange' }
export const TYPE_LABEL = { single: '单选题', multiple: '多选题', judge: '判断题' }
