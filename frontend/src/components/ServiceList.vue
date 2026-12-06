<script setup lang="ts">
import type { Service } from '../api'
import { statusNames } from '../format'

defineProps<{ services: Service[]; selectedId: string }>()
defineEmits<{ select: [id: string] }>()

function historyStrip(checks: boolean[]) {
  return [...Array<null>(24 - checks.length).fill(null), ...checks]
}
</script>

<template>
  <ul v-if="services.length" class="service-list">
    <li v-for="service in services" :key="service.id">
      <button
        type="button" class="service-tile" :aria-pressed="selectedId === service.id"
        :data-testid="`service-${service.id}`" @click="$emit('select', service.id)"
      >
        <span class="service-line">
          <strong>{{ service.name }}</strong>
          <span class="status" :data-status="service.status">{{ statusNames[service.status] }}</span>
        </span>
        <span class="service-detail">
          <span>{{ service.last_http_status ? `HTTP ${service.last_http_status}` : 'Sin código HTTP' }}</span>
          <span v-if="service.last_latency_ms !== null">{{ service.last_latency_ms }} ms</span>
        </span>
        <span class="check-strip" aria-hidden="true">
          <span v-for="(check, index) in historyStrip(service.recent)" :key="index" :data-result="String(check)"></span>
        </span>
        <span class="sr-only">{{ service.recent.filter(Boolean).length }} de {{ service.recent.length }} comprobaciones recientes correctas</span>
      </button>
    </li>
  </ul>
  <p v-else class="empty-line">Aún no hay servicios configurados.</p>
</template>
