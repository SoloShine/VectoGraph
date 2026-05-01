<template>
  <div>
    <h1 class="page-title">{{ t('browser.title') }}</h1>

    <div class="search-input-row" style="margin-bottom: 16px;">
      <select v-model="selectedCollection" @change="onCollectionChange">
        <option v-for="col in collections" :key="col.name" :value="col.name">{{ col.name }} ({{ col.count }})</option>
      </select>
    </div>

    <div class="panel-layout">
      <div class="panel-left">
        <div v-for="g in groups" :key="g.name" class="wing-group">
          <div
            class="wing-group-header"
            @click="toggleGroup(g.name)"
          >
            <span>{{ g.name }}</span>
            <span class="badge">{{ g.document_count }}</span>
          </div>
          <template v-if="expandedGroup === g.name">
            <div
              v-for="cat in categoriesForGroup"
              :key="cat.name"
              class="room-item"
              :class="{ active: selectedCategory === cat.name && selectedGroup === g.name }"
              @click="selectCategory(g.name, cat.name)"
            >
              <span>{{ cat.name }}</span>
              <span class="badge">{{ cat.document_count }}</span>
            </div>
            <div v-if="!categoriesForGroup.length" style="padding: 8px 28px; font-size: 12px; color: var(--text-muted);">
              {{ t('browser.loading') }}
            </div>
          </template>
        </div>
      </div>

      <div class="panel-right">
        <div v-if="!selectedGroup" class="empty-state">
          <div class="icon">📂</div>
          <div class="hint">{{ t('browser.selectHint') }}</div>
        </div>

        <template v-else-if="documents">
          <div style="margin-bottom: 16px; font-size: 14px; color: var(--text-secondary);">
            {{ selectedGroup }} / {{ selectedCategory }} — {{ t('browser.docCount', { total: documents.total }) }}
          </div>

          <DocumentCard
            v-for="d in documents.items"
            :key="d.id"
            :doc="d"
          />

          <div v-if="documents.total_pages > 1" class="pagination">
            <button :disabled="documents.page <= 1" @click="loadPage(documents.page - 1)">{{ t('browser.prev') }}</button>
            <span class="page-info">{{ documents.page }} / {{ documents.total_pages }}</span>
            <button :disabled="documents.page >= documents.total_pages" @click="loadPage(documents.page + 1)">{{ t('browser.next') }}</button>
          </div>
        </template>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { useI18n } from 'vue-i18n'
import type { CollectionInfo, GroupInfo, CategoryInfo, DocumentPage } from '@/types'
import DocumentCard from '@/components/DocumentCard.vue'

const { t } = useI18n()
const route = useRoute()
const collections = ref<CollectionInfo[]>([])
const selectedCollection = ref('')
const groups = ref<GroupInfo[]>([])
const categoriesForGroup = ref<CategoryInfo[]>([])
const expandedGroup = ref('')
const selectedGroup = ref('')
const selectedCategory = ref('')
const documents = ref<DocumentPage | null>(null)

onMounted(async () => {
  try {
    const res = await fetch('/api/collections')
    collections.value = await res.json()
    const colFromQuery = route.query.collection as string
    if (colFromQuery && collections.value.some(c => c.name === colFromQuery)) {
      selectedCollection.value = colFromQuery
    } else if (collections.value.length > 0) {
      selectedCollection.value = collections.value[0]!.name
    }
    if (selectedCollection.value) {
      await loadGroups()
      if (route.query.group) {
        toggleGroup(route.query.group as string)
      }
    }
  } catch {}
})

async function onCollectionChange() {
  groups.value = []
  categoriesForGroup.value = []
  expandedGroup.value = ''
  selectedGroup.value = ''
  selectedCategory.value = ''
  documents.value = null
  await loadGroups()
}

async function loadGroups() {
  if (!selectedCollection.value) return
  try {
    const res = await fetch(`/api/collections/${encodeURIComponent(selectedCollection.value)}/groups`)
    groups.value = await res.json()
  } catch {}
}

async function toggleGroup(group: string) {
  if (expandedGroup.value === group) {
    expandedGroup.value = ''
    return
  }
  expandedGroup.value = group
  categoriesForGroup.value = []
  try {
    const res = await fetch(
      `/api/collections/${encodeURIComponent(selectedCollection.value)}/categories?group=${encodeURIComponent(group)}`
    )
    categoriesForGroup.value = await res.json()
  } catch {}
}

async function selectCategory(group: string, category: string) {
  selectedGroup.value = group
  selectedCategory.value = category
  await loadDocuments(1)
}

async function loadDocuments(page: number) {
  try {
    const col = encodeURIComponent(selectedCollection.value)
    const g = encodeURIComponent(selectedGroup.value)
    const c = encodeURIComponent(selectedCategory.value)
    const res = await fetch(`/api/collections/${col}/documents?group=${g}&category=${c}&page=${page}&size=20`)
    documents.value = await res.json()
  } catch {}
}

function loadPage(page: number) {
  loadDocuments(page)
}
</script>
