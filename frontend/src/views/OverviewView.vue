<template>
  <div>
    <h1 class="page-title">Palace Overview</h1>

    <div class="stats-grid">
      <div class="stat-card">
        <div class="label">Wings</div>
        <div class="value">{{ stats?.total_wings ?? '—' }}</div>
      </div>
      <div class="stat-card">
        <div class="label">Rooms</div>
        <div class="value">{{ stats?.total_rooms ?? '—' }}</div>
      </div>
      <div class="stat-card">
        <div class="label">Drawers</div>
        <div class="value">{{ stats?.total_drawers ?? '—' }}</div>
      </div>
    </div>

    <h2 style="font-size: 18px; margin-bottom: 16px;">Wings</h2>
    <div v-if="stats" class="card-grid">
      <div
        v-for="wing in stats.wings"
        :key="wing.name"
        class="wing-card"
        @click="$router.push({ path: '/browse', query: { wing: wing.name } })"
      >
        <div class="name">{{ wing.name }}</div>
        <div class="meta">{{ wing.room_count }} rooms · {{ wing.drawer_count }} drawers</div>
      </div>
    </div>
    <div v-if="error" class="empty-state">
      <div class="icon">!</div>
      <div class="hint">{{ error }}</div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import type { PalaceStats } from '@/types'

const stats = ref<PalaceStats | null>(null)
const error = ref('')

onMounted(async () => {
  try {
    const res = await fetch('/api/stats')
    if (!res.ok) throw new Error(`HTTP ${res.status}`)
    stats.value = await res.json()
  } catch (e: any) {
    error.value = e.message || 'Failed to load palace data'
  }
})
</script>
