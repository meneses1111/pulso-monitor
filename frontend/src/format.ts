import type { Status } from './api'

export const statusNames: Record<Status, string> = {
  pending: 'Pendiente',
  online: 'En línea',
  offline: 'Fuera de línea',
}

export const clock = new Intl.DateTimeFormat('es-CO', {
  timeZone: 'America/Bogota', hour: '2-digit', minute: '2-digit', second: '2-digit', hourCycle: 'h23',
})

export const day = new Intl.DateTimeFormat('es-CO', {
  timeZone: 'America/Bogota', day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit', hourCycle: 'h23',
})

export const decimal = new Intl.NumberFormat('es-CO', { maximumFractionDigits: 2 })

export function formatTime(value: string) {
  return clock.format(new Date(value))
}

export function duration(start: string, end: string) {
  const seconds = Math.max(0, Math.floor((Date.parse(end) - Date.parse(start)) / 1000))
  if (seconds < 60) return `${seconds} s`
  if (seconds < 3600) return `${Math.floor(seconds / 60)} min ${seconds % 60} s`
  return `${Math.floor(seconds / 3600)} h ${Math.floor((seconds % 3600) / 60)} min`
}
