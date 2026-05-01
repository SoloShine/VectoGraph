<template>
  <div class="drawer-card">
    <div class="header">
      <span
        v-for="(value, key) in displayMeta"
        :key="key"
        class="source"
      >{{ key }}: {{ value || t('drawer.unknown') }}</span>
    </div>
    <div class="content" :class="{ collapsed: !expanded }">{{ doc.content }}</div>
    <button v-if="doc.content.length > 300" class="toggle-btn" @click="expanded = !expanded">
      {{ expanded ? t('drawer.collapse') : t('drawer.expand') }}
    </button>
  </div>
</template>

<script setup lang="ts">
import { ref, computed } from 'vue'
import { useI18n } from 'vue-i18n'
import type { DocumentItem } from '@/types'

const props = defineProps<{ doc: DocumentItem }>()
const expanded = ref(false)
const { t } = useI18n()

const displayMeta = computed(() => {
  const m = props.doc.metadata
  const result: Record<string, string | number | null> = {}
  for (const [k, v] of Object.entries(m)) {
    if (k !== 'content' && v != null && v !== '') {
      result[k] = v
    }
  }
  return result
})
</script>
