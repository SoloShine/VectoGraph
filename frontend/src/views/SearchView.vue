<template>
  <div class="search-container">
    <h1 class="page-title">{{ t('search.title') }}</h1>

    <div class="search-input-row">
      <input
        v-model="query"
        type="text"
        :placeholder="t('search.placeholder')"
        @input="debouncedSearch"
      />
      <select v-model="collectionFilter" @change="doSearch">
        <option value="">{{ t('search.allCollections') }}</option>
        <option v-for="c in collections" :key="c.name" :value="c.name">{{ c.name }}</option>
      </select>
    </div>

    <div v-if="loading" style="text-align: center; color: var(--text-muted); padding: 40px;">
      {{ t('search.searching') }}
    </div>

    <div v-else-if="results">
      <div style="margin-bottom: 16px; font-size: 13px; color: var(--text-secondary);">
        {{ t('search.resultCount', { count: results.results.length, query: results.query }) }}
      </div>

      <div v-for="(r, i) in results.results" :key="i" class="search-result">
        <div class="result-header">
          <div>
            <span
              v-for="(value, key) in topMeta(r.metadata)"
              :key="key"
              class="tag wing"
              style="margin-right: 6px;"
            >{{ value }}</span>
          </div>
          <span class="similarity">{{ (r.similarity * 100).toFixed(1) }}%</span>
        </div>
        <div class="text">{{ r.text }}</div>
      </div>

      <div v-if="results.results.length === 0" class="empty-state">
        <div class="hint">{{ t('search.noResults') }}</div>
      </div>
    </div>

    <div v-else class="empty-state">
      <div class="icon">🔍</div>
      <div class="hint">{{ t('search.typeHint') }}</div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useI18n } from 'vue-i18n'
import type { SearchResponse, CollectionInfo } from '@/types'

const { t } = useI18n()
const query = ref('')
const collectionFilter = ref('')
const results = ref<SearchResponse | null>(null)
const loading = ref(false)
const collections = ref<CollectionInfo[]>([])
let timer: ReturnType<typeof setTimeout> | null = null

function topMeta(meta: Record<string, string | number | null>): Record<string, string | number | null> {
  const entries = Object.entries(meta).filter(([, v]) => v != null && v !== '').slice(0, 3)
  return Object.fromEntries(entries)
}

onMounted(async () => {
  try {
    const res = await fetch('/api/collections')
    collections.value = await res.json()
  } catch {}
})

function debouncedSearch() {
  if (timer) clearTimeout(timer)
  timer = setTimeout(() => doSearch(), 300)
}

async function doSearch() {
  if (!query.value.trim()) {
    results.value = null
    return
  }
  loading.value = true
  try {
    let url = `/api/search?q=${encodeURIComponent(query.value)}&limit=10`
    if (collectionFilter.value) url += `&collection=${encodeURIComponent(collectionFilter.value)}`
    const res = await fetch(url)
    results.value = await res.json()
  } catch {} finally {
    loading.value = false
  }
}
</script>
