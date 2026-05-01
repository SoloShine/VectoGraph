<template>
  <div class="settings-container">
    <h1 class="page-title">{{ t('settings.title') }}</h1>

    <div class="settings-card">
      <h2 class="section-title">{{ t('settings.chromaConnection') }}</h2>
      <p class="section-desc">{{ t('settings.chromaDesc') }}</p>

      <div class="form-group">
        <label>{{ t('settings.chromaPath') }}</label>
        <PathPicker v-model="form.chroma_path" pick="folder" placeholder="C:\Users\xxx\.mempalace\palace" />
      </div>

      <div class="form-divider">{{ t('settings.or') }}</div>

      <div class="form-row">
        <div class="form-group flex-1">
          <label>{{ t('settings.chromaHost') }}</label>
          <input v-model="form.chroma_host" type="text" placeholder="localhost" />
        </div>
        <div class="form-group" style="width: 120px;">
          <label>{{ t('settings.chromaPort') }}</label>
          <input v-model.number="form.chroma_port" type="number" />
        </div>
      </div>
    </div>

    <div class="settings-card">
      <h2 class="section-title">{{ t('settings.kgConnection') }}</h2>
      <p class="section-desc">{{ t('settings.kgDesc') }}</p>

      <div class="form-group">
        <label>{{ t('settings.kgPath') }}</label>
        <PathPicker v-model="form.kg_path" pick="file" placeholder="C:\Users\xxx\.mempalace\knowledge_graph.sqlite3" />
      </div>
    </div>

    <div class="settings-card">
      <h2 class="section-title">{{ t('settings.defaults') }}</h2>
      <div class="form-group">
        <label>{{ t('settings.defaultCollection') }}</label>
        <input v-model="form.default_collection" type="text" :placeholder="t('settings.autoDetect')" />
      </div>
    </div>

    <div class="settings-card">
      <h2 class="section-title">{{ t('settings.appearance') }}</h2>
      <div class="form-group">
        <label>{{ t('settings.language') }}</label>
        <select v-model="locale" @change="onLocaleChange" class="lang-select">
          <option value="zh-CN">中文</option>
          <option value="en">English</option>
        </select>
      </div>
    </div>

    <div class="actions">
      <button class="btn-primary" @click="save" :disabled="saving">
        {{ saving ? t('settings.saving') : t('settings.save') }}
      </button>
      <button class="btn-secondary" @click="testConnection" :disabled="testing">
        {{ testing ? t('settings.testing') : t('settings.testConnection') }}
      </button>
    </div>

    <div v-if="statusMsg" class="status-msg" :class="statusType">
      {{ statusMsg }}
    </div>

    <div v-if="status" class="status-card">
      <div class="status-row">
        <span class="status-label">ChromaDB</span>
        <span :class="status.chroma_connected ? 'badge-ok' : 'badge-err'">
          {{ status.chroma_connected ? t('settings.connected') : t('settings.disconnected') }}
        </span>
        <span v-if="status.chroma_connected" class="status-detail">
          {{ status.collection_count }} {{ t('settings.collections') }}
        </span>
        <span v-if="status.chroma_error" class="status-error">{{ status.chroma_error }}</span>
      </div>
      <div class="status-row">
        <span class="status-label">{{ t('settings.knowledgeGraph') }}</span>
        <span :class="status.kg_available ? 'badge-ok' : 'badge-err'">
          {{ status.kg_available ? t('settings.available') : t('settings.notAvailable') }}
        </span>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useI18n } from 'vue-i18n'
import PathPicker from '@/components/PathPicker.vue'

const { t, locale } = useI18n()

interface StatusData {
  chroma_connected: boolean
  chroma_error: string | null
  collection_count: number
  kg_available: boolean
}

const form = ref({
  chroma_path: '',
  chroma_host: '',
  chroma_port: 8000,
  kg_path: '',
  default_collection: '',
})
const saving = ref(false)
const testing = ref(false)
const status = ref<StatusData | null>(null)
const statusMsg = ref('')
const statusType = ref('info')

onMounted(async () => {
  const saved = localStorage.getItem('vectograph-locale')
  if (saved) locale.value = saved
  try {
    const res = await fetch('/api/config')
    const data = await res.json()
    form.value = { ...data }
  } catch {}
  await refreshStatus()
})

function onLocaleChange() {
  localStorage.setItem('vectograph-locale', locale.value)
}

async function refreshStatus() {
  try {
    const res = await fetch('/api/config/status')
    status.value = await res.json()
  } catch {}
}

async function save() {
  saving.value = true
  statusMsg.value = ''
  try {
    const res = await fetch('/api/config', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(form.value),
    })
    if (res.ok) {
      statusMsg.value = t('settings.saveSuccess')
      statusType.value = 'success'
      await refreshStatus()
    } else {
      statusMsg.value = t('settings.saveFailed')
      statusType.value = 'error'
    }
  } catch {
    statusMsg.value = t('settings.saveFailed')
    statusType.value = 'error'
  } finally {
    saving.value = false
  }
}

async function testConnection() {
  testing.value = true
  statusMsg.value = ''
  try {
    await fetch('/api/config', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(form.value),
    })
    await refreshStatus()
    if (status.value?.chroma_connected) {
      statusMsg.value = t('settings.testSuccess')
      statusType.value = 'success'
    } else {
      statusMsg.value = t('settings.testFailed')
      statusType.value = 'error'
    }
  } catch {
    statusMsg.value = t('settings.testFailed')
    statusType.value = 'error'
  } finally {
    testing.value = false
  }
}
</script>

<style scoped>
.settings-container {
  max-width: 640px;
  margin: 0 auto;
}
.settings-card {
  background: var(--bg-card);
  border: 1px solid var(--border-color);
  border-radius: 8px;
  padding: 20px;
  margin-bottom: 16px;
}
.section-title {
  font-size: 16px;
  font-weight: 600;
  margin-bottom: 4px;
}
.section-desc {
  font-size: 13px;
  color: var(--text-secondary);
  margin-bottom: 16px;
}
.form-group {
  margin-bottom: 12px;
}
.form-group label {
  display: block;
  font-size: 12px;
  color: var(--text-secondary);
  margin-bottom: 4px;
  text-transform: uppercase;
  letter-spacing: 0.3px;
}
.form-group input {
  width: 100%;
  background: var(--bg-primary);
  border: 1px solid var(--border-color);
  border-radius: 6px;
  padding: 10px 12px;
  font-size: 13px;
  color: var(--text-primary);
  outline: none;
}
.form-group input:focus {
  border-color: var(--accent);
}
.lang-select {
  background: var(--bg-primary);
  border: 1px solid var(--border-color);
  border-radius: 6px;
  padding: 10px 12px;
  font-size: 13px;
  color: var(--text-primary);
  outline: none;
  min-width: 160px;
}
.lang-select:focus { border-color: var(--accent); }
.form-row {
  display: flex;
  gap: 12px;
}
.form-divider {
  text-align: center;
  color: var(--text-muted);
  font-size: 12px;
  margin: 12px 0;
}
.flex-1 { flex: 1; }
.actions {
  display: flex;
  gap: 12px;
  margin-bottom: 16px;
}
.btn-primary {
  background: var(--accent);
  color: #fff;
  border: none;
  border-radius: 6px;
  padding: 10px 20px;
  font-size: 14px;
  cursor: pointer;
}
.btn-primary:disabled { opacity: 0.5; cursor: default; }
.btn-primary:hover:not(:disabled) { background: var(--accent-hover); }
.btn-secondary {
  background: var(--bg-card);
  border: 1px solid var(--border-color);
  color: var(--text-primary);
  border-radius: 6px;
  padding: 10px 20px;
  font-size: 14px;
  cursor: pointer;
}
.btn-secondary:disabled { opacity: 0.5; cursor: default; }
.btn-secondary:hover:not(:disabled) { border-color: var(--accent); }
.status-msg {
  padding: 10px 16px;
  border-radius: 6px;
  font-size: 13px;
  margin-bottom: 16px;
}
.status-msg.success { background: rgba(63, 185, 80, 0.15); color: var(--success); }
.status-msg.error { background: rgba(248, 81, 73, 0.15); color: var(--danger); }
.status-msg.info { background: rgba(88, 166, 255, 0.15); color: var(--accent); }
.status-card {
  background: var(--bg-card);
  border: 1px solid var(--border-color);
  border-radius: 8px;
  padding: 16px;
}
.status-row {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 6px 0;
}
.status-row + .status-row {
  border-top: 1px solid var(--border-color);
  padding-top: 10px;
  margin-top: 4px;
}
.status-label {
  font-size: 13px;
  color: var(--text-secondary);
  min-width: 120px;
}
.badge-ok {
  font-size: 12px;
  padding: 2px 8px;
  border-radius: 10px;
  background: rgba(63, 185, 80, 0.15);
  color: var(--success);
}
.badge-err {
  font-size: 12px;
  padding: 2px 8px;
  border-radius: 10px;
  background: rgba(248, 81, 73, 0.15);
  color: var(--danger);
}
.status-detail {
  font-size: 12px;
  color: var(--text-muted);
}
.status-error {
  font-size: 12px;
  color: var(--danger);
}
</style>
