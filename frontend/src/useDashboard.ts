import { computed, onMounted, onUnmounted, ref } from 'vue'
import { readDashboard, readHistory, updateDemo } from './api'
import type { Check, Dashboard } from './api'

export function useDashboard() {
  const dashboard = ref<Dashboard | null>(null)
  const history = ref<Check[]>([])
  const selectedId = ref('')
  const selectedService = computed(() => dashboard.value?.services.find(service => service.id === selectedId.value))
  const connectionError = ref(false)
  const historyError = ref(false)
  const refreshing = ref(false)
  const demoBusy = ref(false)
  const demoError = ref(false)
  let refreshRequest: AbortController | undefined
  let historyRequest: AbortController | undefined
  let timer: ReturnType<typeof setInterval> | undefined
  let demoRevision = 0

  async function loadHistory(id: string) {
    historyRequest?.abort()
    const request = new AbortController()
    historyRequest = request
    try {
      const result = await readHistory(id, AbortSignal.any([request.signal, AbortSignal.timeout(5000)]))
      if (!request.signal.aborted) {
        history.value = result
        historyError.value = false
      }
    } catch {
      if (!request.signal.aborted) historyError.value = true
    }
  }

  function selectService(id: string) {
    if (selectedId.value === id) return
    selectedId.value = id
    history.value = []
    historyError.value = false
    void loadHistory(id)
  }

  async function refresh() {
    if (refreshing.value) return
    const request = new AbortController()
    const revision = demoRevision
    refreshRequest = request
    refreshing.value = true
    try {
      const result = await readDashboard(AbortSignal.any([request.signal, AbortSignal.timeout(5000)]))
      if (request.signal.aborted) return
      if (revision !== demoRevision && dashboard.value) result.demo = dashboard.value.demo
      dashboard.value = result
      connectionError.value = false
      if (selectedService.value) {
        await loadHistory(selectedId.value)
      } else if (result.services.length) {
        selectService(result.services[0].id)
      } else {
        historyRequest?.abort()
        selectedId.value = ''
        history.value = []
      }
    } catch {
      if (!request.signal.aborted) connectionError.value = true
    } finally {
      refreshing.value = false
    }
  }

  async function toggleDemo() {
    if (!dashboard.value?.demo || demoBusy.value) return
    demoBusy.value = true
    demoError.value = false
    try {
      const state = await updateDemo(!dashboard.value.demo.online)
      demoRevision++
      dashboard.value.demo = state
      await refresh()
    } catch {
      demoError.value = true
    } finally {
      demoBusy.value = false
    }
  }

  onMounted(() => {
    void refresh()
    timer = setInterval(refresh, 3000)
  })
  onUnmounted(() => {
    clearInterval(timer)
    refreshRequest?.abort()
    historyRequest?.abort()
  })

  return {
    dashboard, history, selectedService, selectedId, connectionError, historyError,
    refreshing, demoBusy, demoError, refresh, selectService, toggleDemo,
  }
}
