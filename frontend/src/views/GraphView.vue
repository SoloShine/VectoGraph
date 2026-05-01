<template>
  <div>
    <h1 class="page-title">{{ t('graph.title') }}</h1>

    <div v-if="!data" class="empty-state">
      <div v-if="loading" class="hint">{{ t('graph.loading') }}</div>
      <div v-else-if="error" class="hint">{{ error }}</div>
    </div>

    <template v-else>
      <div style="margin-bottom: 16px; font-size: 13px; color: var(--text-secondary);">
        {{ t('graph.summary', { entities: data.entities.length, relations: data.triples.length }) }}
      </div>

      <div v-if="data.entities.length === 0" class="empty-state">
        <div class="icon">🕸️</div>
        <div class="hint">{{ t('graph.noData') }}</div>
      </div>

      <v-chart v-else class="graph-container" :option="chartOption" autoresize />
    </template>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { use } from 'echarts/core'
import { GraphChart } from 'echarts/charts'
import { TooltipComponent, LegendComponent } from 'echarts/components'
import { CanvasRenderer } from 'echarts/renderers'
import { useI18n } from 'vue-i18n'
import VChart from 'vue-echarts'
import type { GraphData } from '@/types'

use([GraphChart, TooltipComponent, LegendComponent, CanvasRenderer])

const { t } = useI18n()
const data = ref<GraphData | null>(null)
const loading = ref(true)
const error = ref('')

onMounted(async () => {
  try {
    const res = await fetch('/api/graph')
    if (!res.ok) throw new Error(`HTTP ${res.status}`)
    data.value = await res.json()
  } catch (e: any) {
    error.value = e.message || t('graph.loadFailed')
  } finally {
    loading.value = false
  }
})

const chartOption = computed(() => {
  if (!data.value) return {}

  const typeSet = new Set(data.value.entities.map(e => e.type))
  const categories = [...typeSet, 'unknown']
  const categoryColors: Record<string, string> = {
    person: '#58a6ff',
    project: '#3fb950',
    concept: '#d29922',
    tool: '#bc8cff',
    unknown: '#8b949e',
  }
  const colorPalette = ['#58a6ff', '#3fb950', '#d29922', '#bc8cff', '#f85149', '#79b8ff', '#8b949e']
  let colorIdx = 0
  for (const cat of categories) {
    if (!categoryColors[cat]) {
      categoryColors[cat] = colorPalette[colorIdx % colorPalette.length]!
      colorIdx++
    }
  }

  const nodes = data.value.entities.map((e) => ({
    id: e.id,
    name: e.name,
    symbolSize: 20 + (data.value!.triples.filter(
      (tr) => tr.subject === e.name || tr.object === e.name
    ).length) * 5,
    itemStyle: { color: categoryColors[e.type] || categoryColors.unknown },
    category: categories.indexOf(e.type) >= 0 ? categories.indexOf(e.type) : categories.length - 1,
  }))

  const links = data.value.triples.map((tr) => ({
    source: data.value!.entities.find((e) => e.name === tr.subject)?.id,
    target: data.value!.entities.find((e) => e.name === tr.object)?.id,
    value: tr.predicate,
    lineStyle: {
      color: tr.valid_to ? '#6e7681' : '#58a6ff',
      opacity: tr.valid_to ? 0.3 : 0.7,
    },
  })).filter((l) => l.source && l.target)

  return {
    tooltip: {
      trigger: 'item',
      formatter: (params: any) => {
        if (params.dataType === 'edge') {
          return `${params.data.source} → ${params.data.value} → ${params.data.target}`
        }
        return params.name
      },
    },
    legend: {
      data: categories,
      textStyle: { color: '#8b949e' },
      top: 10,
    },
    series: [{
      type: 'graph',
      layout: 'force',
      animation: false,
      draggable: true,
      data: nodes,
      links,
      categories: categories.map((c) => ({
        name: c,
        itemStyle: { color: categoryColors[c] },
      })),
      force: {
        repulsion: 200,
        edgeLength: [80, 200],
        gravity: 0.1,
      },
      roam: true,
      label: {
        show: true,
        position: 'right',
        color: '#e6edf3',
        fontSize: 11,
      },
      edgeLabel: {
        show: false,
        fontSize: 10,
        color: '#8b949e',
        formatter: '{b}',
      },
      emphasis: {
        focus: 'adjacency',
        edgeLabel: { show: true },
      },
    }],
  }
})
</script>
