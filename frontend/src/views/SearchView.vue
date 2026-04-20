<template>
  <div class="search-container">
    <h1 class="page-title">Search Memories</h1>

    <div class="search-input-row">
      <input
        v-model="query"
        type="text"
        placeholder="Search your memories..."
        @input="debouncedSearch"
      />
      <select v-model="wingFilter" @change="doSearch">
        <option value="">All Wings</option>
        <option v-for="w in wings" :key="w" :value="w">{{ w }}</option>
      </select>
    </div>

    <div v-if="loading" style="text-align: center; color: var(--text-muted); padding: 40px;">
      Searching...
    </div>

    <div v-else-if="results">
      <div style="margin-bottom: 16px; font-size: 13px; color: var(--text-secondary);">
        {{ results.results.length }} results for "{{ results.query }}"
      </div>

      <div v-for="(r, i) in results.results" :key="i" class="search-result">
        <div class="result-header">
          <div>
            <span class="tag wing">{{ r.wing }}</span>
            <span class="tag room" style="margin-left: 6px;">{{ r.room }}</span>
          </div>
          <span class="similarity">{{ (r.similarity * 100).toFixed(1) }}%</span>
        </div>
        <div class="meta-line">
          {{ r.source_file }} · via {{ r.matched_via }}
        </div>
        <div class="text">{{ r.text }}</div>
      </div>

      <div v-if="results.results.length === 0" class="empty-state">
        <div class="hint">No results found</div>
      </div>
    </div>

    <div v-else class="empty-state">
      <div class="icon">🔍</div>
      <div class="hint">Type a query to search your palace</div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import type { SearchResponse, WingInfo } from '@/types'

const query = ref('')
const wingFilter = ref('')
const results = ref<SearchResponse | null>(null)
const loading = ref(false)
const wings = ref<string[]>([])
let timer: ReturnType<typeof setTimeout> | null = null

onMounted(async () => {
  try {
    const res = await fetch('/api/wings')
    wings.value = (await res.json()).map((w: WingInfo) => w.name)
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
    if (wingFilter.value) url += `&wing=${encodeURIComponent(wingFilter.value)}`
    const res = await fetch(url)
    results.value = await res.json()
  } catch {} finally {
    loading.value = false
  }
}
</script>
