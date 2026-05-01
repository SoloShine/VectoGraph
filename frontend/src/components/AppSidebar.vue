<template>
  <aside class="sidebar">
    <div class="sidebar-logo">{{ t('app.title') }}</div>
    <ul class="sidebar-nav">
      <li><router-link to="/">{{ t('nav.overview') }}</router-link></li>
      <li><router-link to="/browse">{{ t('nav.browse') }}</router-link></li>
      <li><router-link to="/search">{{ t('nav.search') }}</router-link></li>
      <li><router-link to="/graph">{{ t('nav.graph') }}</router-link></li>
      <li class="spacer"></li>
      <li><router-link to="/settings">{{ t('nav.settings') }}</router-link></li>
    </ul>
  </aside>
</template>

<script setup lang="ts">
import { useI18n } from 'vue-i18n'

const { t } = useI18n()
</script>

<style scoped>
.spacer {
  flex: 1;
  min-height: 16px;
}
</style>
