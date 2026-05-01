<template>
  <div class="path-picker">
    <div class="path-input-row">
      <input
        :value="modelValue"
        type="text"
        :placeholder="placeholder"
        @input="$emit('update:modelValue', ($event.target as HTMLInputElement).value)"
      />
      <button class="btn-browse" @click="openPicker">{{ t('settings.browse') }}</button>
    </div>
    <div v-if="isOpen" class="picker-panel">
      <div class="picker-header">
        <button class="picker-btn" @click="goUp" :disabled="!fs.parent">..</button>
        <span class="picker-path">{{ fs.current }}</span>
      </div>
      <div class="picker-list">
        <div
          v-for="item in fs.items"
          :key="item.path"
          class="picker-item"
          :class="{ selected: item.path === modelValue }"
          @click="onSelect(item)"
        >
          <span class="item-icon">{{ item.type === 'folder' ? '📁' : '📄' }}</span>
          <span class="item-name">{{ item.name }}</span>
        </div>
        <div v-if="!fs.items.length" class="picker-empty">{{ t('settings.emptyDir') }}</div>
      </div>
      <div class="picker-footer">
        <button class="btn-confirm" @click="confirm">{{ t('settings.confirm') }}</button>
        <button class="btn-cancel" @click="closePicker">{{ t('settings.cancel') }}</button>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import { useI18n } from 'vue-i18n'

const props = defineProps<{
  modelValue: string
  placeholder?: string
  pick?: 'folder' | 'file'
}>()

const emit = defineEmits<{
  'update:modelValue': [value: string]
}>()

const { t } = useI18n()
const isOpen = ref(false)
const fs = ref<{ current: string; parent: string | null; items: { name: string; path: string; type: string }[] }>({
  current: '',
  parent: null,
  items: [],
})

function openPicker() {
  isOpen.value = true
  browse(props.modelValue || '')
}

function closePicker() { isOpen.value = false }

async function browse(path: string) {
  try {
    const res = await fetch(`/api/fs/browse?path=${encodeURIComponent(path)}&pick=${props.pick || 'folder'}`)
    fs.value = await res.json()
  } catch {}
}

function goUp() {
  if (fs.value.parent) browse(fs.value.parent)
}

function onSelect(item: { path: string; type: string }) {
  if (item.type === 'folder') {
    browse(item.path)
  } else {
    emit('update:modelValue', item.path)
    closePicker()
  }
}

function confirm() {
  emit('update:modelValue', fs.value.current)
  closePicker()
}
</script>

<style scoped>
.path-picker {
  position: relative;
}
.path-input-row {
  display: flex;
  gap: 8px;
}
.path-input-row input {
  flex: 1;
  background: var(--bg-primary);
  border: 1px solid var(--border-color);
  border-radius: 6px;
  padding: 10px 12px;
  font-size: 13px;
  color: var(--text-primary);
  outline: none;
}
.path-input-row input:focus {
  border-color: var(--accent);
}
.btn-browse {
  background: var(--bg-primary);
  border: 1px solid var(--border-color);
  color: var(--text-secondary);
  border-radius: 6px;
  padding: 0 14px;
  font-size: 12px;
  cursor: pointer;
  white-space: nowrap;
}
.btn-browse:hover { border-color: var(--accent); color: var(--accent); }
.picker-panel {
  position: absolute;
  top: 100%;
  left: 0;
  right: 0;
  z-index: 100;
  background: var(--bg-secondary);
  border: 1px solid var(--border-color);
  border-radius: 8px;
  margin-top: 4px;
  box-shadow: 0 8px 24px rgba(0,0,0,0.4);
}
.picker-header {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 12px;
  border-bottom: 1px solid var(--border-color);
}
.picker-btn {
  background: var(--bg-card);
  border: 1px solid var(--border-color);
  color: var(--text-secondary);
  border-radius: 4px;
  padding: 2px 8px;
  cursor: pointer;
  font-size: 12px;
}
.picker-btn:disabled { opacity: 0.3; }
.picker-btn:not(:disabled):hover { border-color: var(--accent); }
.picker-path {
  flex: 1;
  font-size: 12px;
  color: var(--text-muted);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.picker-list {
  max-height: 260px;
  overflow-y: auto;
}
.picker-item {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 12px;
  cursor: pointer;
  font-size: 13px;
  color: var(--text-secondary);
}
.picker-item:hover { background: var(--bg-hover); color: var(--text-primary); }
.picker-item.selected { background: rgba(88,166,255,0.1); color: var(--accent); }
.item-icon { font-size: 14px; }
.item-name { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.picker-empty {
  padding: 20px;
  text-align: center;
  font-size: 13px;
  color: var(--text-muted);
}
.picker-footer {
  display: flex;
  gap: 8px;
  padding: 8px 12px;
  border-top: 1px solid var(--border-color);
  justify-content: flex-end;
}
.btn-confirm {
  background: var(--accent);
  color: #fff;
  border: none;
  border-radius: 4px;
  padding: 6px 14px;
  font-size: 12px;
  cursor: pointer;
}
.btn-confirm:hover { background: var(--accent-hover); }
.btn-cancel {
  background: var(--bg-card);
  border: 1px solid var(--border-color);
  color: var(--text-secondary);
  border-radius: 4px;
  padding: 6px 14px;
  font-size: 12px;
  cursor: pointer;
}
.btn-cancel:hover { border-color: var(--accent); }
</style>
