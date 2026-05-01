<template>
  <div>
    <h1 class="page-title">{{ t('overview.title') }}</h1>

    <div class="stats-grid">
      <div class="stat-card">
        <div class="label">{{ t('overview.collections') }}</div>
        <div class="value">{{ collections.length }}</div>
      </div>
      <div class="stat-card">
        <div class="label">{{ t('overview.documents') }}</div>
        <div class="value">{{ totalDocuments }}</div>
      </div>
      <div class="stat-card" v-if="defaultStats">
        <div class="label">{{ t('overview.groups') }}</div>
        <div class="value">{{ defaultStats.total_groups }}</div>
      </div>
    </div>

    <h2 style="font-size: 18px; margin-bottom: 16px;">{{ t('overview.collections') }}</h2>
    <div v-if="collections.length" class="card-grid">
      <div
        v-for="col in collections"
        :key="col.name"
        class="wing-card"
        @click="$router.push({ path: '/browse', query: { collection: col.name } })"
      >
        <div class="name">{{ col.name }}</div>
        <div class="meta">{{ t('overview.docCount', { count: col.count }) }}</div>
      </div>
    </div>

    <template v-if="defaultStats && defaultStats.groups.length">
      <h2 style="font-size: 18px; margin: 24px 0 16px;">{{ t('overview.groupBreakdown') }}</h2>
      <div class="card-grid">
        <div
          v-for="g in defaultStats.groups"
          :key="g.name"
          class="wing-card"
          @click="$router.push({ path: '/browse', query: { collection: defaultCollection, group: g.name } })"
        >
          <div class="name">{{ g.name }}</div>
          <div class="meta">{{ t('overview.groupMeta', { categories: g.category_count, documents: g.document_count }) }}</div>
        </div>
      </div>
    </template>

    <div v-if="error" class="empty-state">
      <div class="icon">!</div>
      <div class="hint">{{ error }}</div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { useI18n } from 'vue-i18n'
import type { CollectionInfo, SystemStats } from '@/types'

const { t } = useI18n()
const collections = ref<CollectionInfo[]>([])
const defaultStats = ref<SystemStats | null>(null)
const defaultCollection = ref('')
const error = ref('')

const totalDocuments = computed(() => collections.value.reduce((s, c) => s + c.count, 0))

onMounted(async () => {
  try {
    const res = await fetch('/api/collections')
    if (!res.ok) throw new Error(`HTTP ${res.status}`)
    collections.value = await res.json()
    if (collections.value.length > 0) {
      defaultCollection.value = collections.value[0]!.name
      const statsRes = await fetch(`/api/collections/${encodeURIComponent(defaultCollection.value)}/stats`)
      if (statsRes.ok) {
        defaultStats.value = await statsRes.json()
      }
    }
  } catch (e: any) {
    error.value = e.message || t('overview.loadFailed')
  }
})
</script>
