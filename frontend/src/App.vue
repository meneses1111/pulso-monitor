<script setup lang="ts">
import { computed, ref } from 'vue'
import LatencyChart from './components/LatencyChart.vue'
import ServiceList from './components/ServiceList.vue'
import { day, decimal, duration, formatTime, statusNames } from './format'
import { useDashboard } from './useDashboard'

const {
  dashboard, history, selectedService, selectedId, connectionError, historyError,
  refreshing, demoBusy, demoError, refresh, selectService, toggleDemo,
} = useDashboard()

const selectedNav = ref('resumen')
const services = computed(() => dashboard.value?.services ?? [])
const available = computed(() => services.value.filter(service => service.status === 'online').length)
const offline = computed(() => services.value.filter(service => service.status === 'offline').length)
const lastCheck = computed(() => {
  const times = services.value.flatMap(service => service.last_checked_at ? [service.last_checked_at] : [])
  return times.length ? new Date(Math.max(...times.map(time => Date.parse(time)))).toISOString() : null
})
const onlineText = computed(() => {
  if (connectionError.value) return 'Sin conexión al monitor'
  if (!dashboard.value || !lastCheck.value) return 'Esperando comprobaciones'
  const elapsed = Date.parse(dashboard.value.observed_at) - Date.parse(lastCheck.value)
  return elapsed > dashboard.value.interval_seconds * 3000 ? 'Comprobaciones retrasadas' : 'Monitoreo activo'
})

const metrics = computed(() => [
  { label: 'Servicios en línea', value: available.value, unit: `de ${services.value.length}`, note: 'Estado actual', icon: 'signal' },
  { label: 'Disponibilidad', value: dashboard.value?.metrics.uptime == null ? '—' : decimal.format(dashboard.value.metrics.uptime),
    unit: '%', note: `${dashboard.value?.metrics.samples ?? 0} comprobaciones · 24 h`, icon: 'uptime' },
  { label: 'Latencia p95', value: dashboard.value?.metrics.p95_ms ?? '—', unit: 'ms', note: 'Respuestas correctas · 24 h', icon: 'clock' },
  { label: 'Incidentes activos', value: offline.value, unit: '', note: 'Servicios fuera de línea', icon: 'incident' },
])
</script>

<template>
  <a class="skip-link" href="#resumen">Ir al contenido</a>
  <div class="layout">
    <aside class="sidebar" aria-label="Navegación de Pulso">
      <a class="brand" href="#resumen" @click="selectedNav = 'resumen'">
        <span class="brand-mark" aria-hidden="true"><i></i><i></i><i></i><i></i></span>
        <span><strong>Pulso</strong><small>Monitor de servicios</small></span>
      </a>
      <nav aria-label="Secciones">
        <a v-for="item in [{ id: 'resumen', text: 'Resumen' }, { id: 'servicios', text: 'Servicios' }, { id: 'incidentes', text: 'Incidentes' }]"
          :key="item.id" :href="`#${item.id}`" :aria-current="selectedNav === item.id ? 'location' : undefined"
          @click="selectedNav = item.id">
          <span class="nav-glyph" :data-nav="item.id" aria-hidden="true"></span>{{ item.text }}
        </a>
      </nav>
      <div class="sidebar-foot">
        <span class="sidebar-divider"></span>
        <a href="/docs" target="_blank" rel="noopener">Documentación API <span aria-hidden="true">↗</span></a>
        <small>Hora de Colombia · UTC−5</small>
      </div>
    </aside>

    <main id="resumen" class="main" tabindex="-1">
      <div class="topbar">
        <span class="live-label" :class="{ healthy: onlineText === 'Monitoreo activo' }"><i></i>{{ onlineText }}</span>
        <span v-if="lastCheck" class="last-update">Última comprobación <time :datetime="lastCheck">{{ formatTime(lastCheck) }}</time></span>
      </div>

      <div class="content">
        <header class="page-heading">
          <div><h1>Estado de tus servicios</h1><p>Disponibilidad, tiempos de respuesta e incidentes.</p></div>
          <button type="button" class="button button-quiet" :aria-busy="refreshing" @click="refresh">
            <span aria-hidden="true">↻</span> Actualizar
          </button>
        </header>

        <p v-if="connectionError" role="alert" class="notice">No se pudo conectar al monitor. Pulso reintentará automáticamente.</p>

        <section class="metrics" aria-label="Indicadores de monitoreo">
          <article v-for="metric in metrics" :key="metric.label" class="metric">
            <header><span>{{ metric.label }}</span><span class="metric-icon" :data-icon="metric.icon" aria-hidden="true"></span></header>
            <div class="metric-value">{{ metric.value }}<small v-if="metric.unit">{{ metric.unit }}</small></div>
            <p>{{ metric.note }}</p>
          </article>
        </section>

        <div class="panels">
          <section class="panel chart-panel" aria-labelledby="chart-heading">
            <header class="panel-heading">
              <div><h2 id="chart-heading">Tiempo de respuesta</h2><p>{{ selectedService?.name ?? 'Selecciona un servicio' }}</p></div>
              <span v-if="selectedService" class="status" :data-status="selectedService.status">{{ statusNames[selectedService.status] }}</span>
            </header>
            <LatencyChart :checks="history" :name="selectedService?.name ?? 'servicio'" :error="historyError" />
            <footer class="chart-footer"><span class="legend"><i></i> Respuesta exitosa</span><span>Últimas {{ history.length }} comprobaciones</span></footer>
          </section>

          <section id="servicios" class="panel services-panel" aria-labelledby="services-heading">
            <header class="panel-heading">
              <div><h2 id="services-heading">Servicios</h2><p v-if="dashboard">Se comprueban cada {{ dashboard.interval_seconds }} s.</p></div>
            </header>
            <ServiceList :services="services" :selected-id="selectedId" @select="selectService" />
            <div v-if="dashboard?.demo" class="demo-controls">
              <div><strong>Control de demostración</strong><p>Alterna la respuesta del servicio de prueba.</p></div>
              <button type="button" class="button button-demo" :disabled="demoBusy" @click="toggleDemo">
                {{ dashboard.demo.online ? 'Simular caída' : 'Restaurar servicio' }}
              </button>
              <p v-if="demoError" role="alert">No se pudo cambiar el estado de la demostración.</p>
            </div>
          </section>
        </div>

        <section id="incidentes" class="panel incidents-panel" aria-labelledby="incidents-heading">
          <header class="panel-heading">
            <div><h2 id="incidents-heading">Historial de incidentes</h2><p v-if="dashboard">Un incidente se abre tras {{ dashboard.failure_threshold }} fallos consecutivos.</p></div>
          </header>
          <p v-if="!dashboard?.incidents.length" class="empty-line">Todavía no hay incidentes registrados.</p>
          <div v-else class="incident-table">
            <table>
              <thead><tr><th>Servicio</th><th>Estado</th><th>Inicio</th><th>Recuperación</th><th>Duración</th></tr></thead>
              <tbody>
                <tr v-for="incident in dashboard.incidents" :key="incident.id" :data-service="incident.service_id">
                  <th scope="row">{{ incident.service_name }}</th>
                  <td><span class="status" :data-status="incident.closed_at ? 'online' : 'offline'">{{ incident.closed_at ? 'Recuperado' : 'Activo' }}</span></td>
                  <td><time :datetime="incident.opened_at">{{ day.format(new Date(incident.opened_at)) }}</time></td>
                  <td><time v-if="incident.closed_at" :datetime="incident.closed_at">{{ day.format(new Date(incident.closed_at)) }}</time><span v-else>—</span></td>
                  <td>{{ duration(incident.opened_at, incident.closed_at ?? dashboard.observed_at) }}</td>
                </tr>
              </tbody>
            </table>
          </div>
        </section>
      </div>
    </main>
  </div>
</template>
