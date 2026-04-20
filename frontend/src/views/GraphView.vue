<template>
  <div>
    <h1 class="page-title">Knowledge Graph</h1>

    <div v-if="!data" class="empty-state">
      <div v-if="loading" class="hint">Loading graph...</div>
      <div v-else-if="error" class="hint">{{ error }}</div>
    </div>

    <template v-else>
      <div style="margin-bottom: 16px; font-size: 13px; color: var(--text-secondary);">
        {{ data.entities.length }} entities · {{ data.triples.length }} relationships
      </div>

      <div v-if="data.entities.length === 0" class="empty-state">
        <div class="icon">🕸️</div>
        <div class="hint">No knowledge graph data found</div>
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
import VChart from 'vue-echarts'
import type { GraphData } from '@/types'

use([GraphChart, TooltipComponent, LegendComponent, CanvasRenderer])

const data = ref<GraphData | null>(null)
const loading = ref(true)
const error = ref('')

onMounted(async () => {
  try {
    const res = await fetch('/api/graph')
    if (!res.ok) throw new Error(`HTTP ${res.status}`)
    data.value = await res.json()
  } catch (e: any) {
    error.value = e.message || 'Failed to load graph'
  } finally {
    loading.value = false
  }
})

const chartOption = computed(() => {
  if (!data.value) return {}

  const categories = ['person', 'project', 'concept', 'tool', 'unknown']
  const categoryColors: Record<string, string> = {
    person: '#58a6ff',
    project: '#3fb950',
    concept: '#d29922',
    tool: '#bc8cff',
    unknown: '#8b949e',
  }

  const nodes = data.value.entities.map((e) => ({
    id: e.id,
    name: e.name,
    symbolSize: 20 + (data.value!.triples.filter(
      (t) => t.subject === e.name || t.object === e.name
    ).length) * 5,
    itemStyle: { color: categoryColors[e.type] || categoryColors.unknown },
    category: categories.indexOf(e.type) >= 0 ? categories.indexOf(e.type) : 4,
  }))

  const links = data.value.triples.map((t) => ({
    source: data.value!.entities.find((e) => e.name === t.subject)?.id,
    target: data.value!.entities.find((e) => e.name === t.object)?.id,
    value: t.predicate,
    lineStyle: {
      color: t.valid_to ? '#6e7681' : '#58a6ff',
      opacity: t.valid_to ? 0.3 : 0.7,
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
