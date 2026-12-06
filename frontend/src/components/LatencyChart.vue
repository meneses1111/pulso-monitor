<script setup lang="ts">
import {
  CategoryScale, Chart, Filler, LineController, LineElement, LinearScale, PointElement, Tooltip,
} from 'chart.js'
import { computed, onBeforeUnmount, ref, watch } from 'vue'
import type { Check } from '../api'
import { formatTime } from '../format'

Chart.register(CategoryScale, Filler, LineController, LineElement, LinearScale, PointElement, Tooltip)

const props = defineProps<{ checks: Check[]; name: string; error: boolean }>()
const canvas = ref<HTMLCanvasElement | null>(null)
const hasResponses = computed(() => props.checks.some(check => check.ok))
let chart: Chart<'line', (number | null)[], string> | undefined

watch([canvas, () => props.checks], ([element, checks]) => {
  if (!element) return
  const values = checks.map(check => check.ok ? check.latency_ms : null)
  const labels = checks.map(check => formatTime(check.checked_at))
  if (chart) {
    chart.data.labels = labels
    chart.data.datasets[0].data = values
    chart.data.datasets[0].pointRadius = values.length < 4 ? 3 : 0
    chart.update('none')
    return
  }
  chart = new Chart(element, {
    type: 'line',
    data: {
      labels,
      datasets: [{
        label: 'Latencia', data: values, borderColor: '#18816c', borderWidth: 2,
        pointRadius: values.length < 4 ? 3 : 0, pointHoverRadius: 5, fill: 'origin', tension: 0.25,
        backgroundColor: (context) => {
          const area = context.chart.chartArea
          if (!area) return 'rgba(24,129,108,.10)'
          const gradient = context.chart.ctx.createLinearGradient(0, area.top, 0, area.bottom)
          gradient.addColorStop(0, 'rgba(24,129,108,.24)')
          gradient.addColorStop(1, 'rgba(24,129,108,.02)')
          return gradient
        },
      }],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      animation: false,
      interaction: { intersect: false, mode: 'index' },
      scales: {
        x: { grid: { display: false }, border: { display: false }, ticks: { maxTicksLimit: 5, maxRotation: 0, color: '#566962' } },
        y: { beginAtZero: true, suggestedMax: 10, border: { display: false }, grid: { color: '#e8eeeb' }, ticks: {
          precision: 0, maxTicksLimit: 5, color: '#566962', callback: value => `${value} ms`,
        } },
      },
      plugins: { tooltip: { callbacks: { label: item => `${item.formattedValue} ms` } } },
    },
  })
}, { flush: 'post' })

onBeforeUnmount(() => chart?.destroy())
</script>

<template>
  <div class="chart-body">
    <div v-if="error" class="empty-chart" role="status">No se pudo cargar la latencia de este servicio.</div>
    <div v-else-if="!hasResponses" class="empty-chart">La gráfica aparecerá cuando haya una respuesta exitosa.</div>
    <div v-show="hasResponses && !error" class="chart-frame">
      <canvas ref="canvas" role="img" :aria-label="`Gráfica de latencia de ${name}`"></canvas>
    </div>
  </div>
</template>
