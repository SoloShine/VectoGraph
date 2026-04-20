<template>
  <div>
    <h1 class="page-title">Browse Drawers</h1>
    <div class="panel-layout">
      <div class="panel-left">
        <div v-for="wing in wings" :key="wing.name" class="wing-group">
          <div
            class="wing-group-header"
            @click="toggleWing(wing.name)"
          >
            <span>{{ wing.name }}</span>
            <span class="badge">{{ wing.drawer_count }}</span>
          </div>
          <template v-if="expandedWing === wing.name">
            <div
              v-for="room in wingRooms[wing.name] || []"
              :key="room.name"
              class="room-item"
              :class="{ active: selectedRoom === room.name && selectedWing === wing.name }"
              @click="selectRoom(wing.name, room.name)"
            >
              <span>{{ room.name }}</span>
              <span class="badge">{{ room.drawer_count }}</span>
            </div>
            <div v-if="!wingRooms[wing.name]" style="padding: 8px 28px; font-size: 12px; color: var(--text-muted);">
              Loading...
            </div>
          </template>
        </div>
      </div>

      <div class="panel-right">
        <div v-if="!selectedWing" class="empty-state">
          <div class="icon">📂</div>
          <div class="hint">Select a wing and room to browse drawers</div>
        </div>

        <template v-else-if="drawers">
          <div style="margin-bottom: 16px; font-size: 14px; color: var(--text-secondary);">
            {{ selectedWing }} / {{ selectedRoom }} — {{ drawers.total }} drawers
          </div>

          <DrawerCard
            v-for="d in drawers.items"
            :key="d.id"
            :drawer="d"
          />

          <div v-if="drawers.total_pages > 1" class="pagination">
            <button :disabled="drawers.page <= 1" @click="loadPage(drawers.page - 1)">Prev</button>
            <span class="page-info">{{ drawers.page }} / {{ drawers.total_pages }}</span>
            <button :disabled="drawers.page >= drawers.total_pages" @click="loadPage(drawers.page + 1)">Next</button>
          </div>
        </template>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import type { WingInfo, RoomInfo, DrawerPage } from '@/types'
import DrawerCard from '@/components/DrawerCard.vue'

const route = useRoute()
const wings = ref<WingInfo[]>([])
const wingRooms = reactive<Record<string, RoomInfo[]>>({})
const expandedWing = ref('')
const selectedWing = ref('')
const selectedRoom = ref('')
const drawers = ref<DrawerPage | null>(null)

onMounted(async () => {
  try {
    const res = await fetch('/api/wings')
    wings.value = await res.json()
    if (route.query.wing) {
      toggleWing(route.query.wing as string)
    }
  } catch {}
})

async function toggleWing(wing: string) {
  if (expandedWing.value === wing) {
    expandedWing.value = ''
    return
  }
  expandedWing.value = wing
  if (!wingRooms[wing]) {
    try {
      const res = await fetch(`/api/wings/${encodeURIComponent(wing)}/rooms`)
      wingRooms[wing] = await res.json()
    } catch {}
  }
}

async function selectRoom(wing: string, room: string) {
  selectedWing.value = wing
  selectedRoom.value = room
  await loadDrawers(1)
}

async function loadDrawers(page: number) {
  try {
    const w = encodeURIComponent(selectedWing.value)
    const r = encodeURIComponent(selectedRoom.value)
    const res = await fetch(`/api/rooms/${w}/${r}/drawers?page=${page}&size=20`)
    drawers.value = await res.json()
  } catch {}
}

function loadPage(page: number) {
  loadDrawers(page)
}
</script>
