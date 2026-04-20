<template>
  <div class="drawer-card">
    <div class="header">
      <span class="source">{{ drawer.source_file || 'unknown' }}</span>
      <span class="time">{{ drawer.filed_at || 'unknown' }}</span>
    </div>
    <div class="content" :class="{ collapsed: !expanded }">{{ drawer.content }}</div>
    <button v-if="drawer.content.length > 300" class="toggle-btn" @click="expanded = !expanded">
      {{ expanded ? 'Collapse' : 'Expand' }}
    </button>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import type { DrawerItem } from '@/types'

defineProps<{ drawer: DrawerItem }>()
const expanded = ref(false)
</script>
