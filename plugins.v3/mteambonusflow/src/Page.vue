<script setup>
import { ref, computed, onMounted, onUnmounted, watch } from 'vue'
const props = defineProps({ api: Object })
const view = ref({})
const error = ref('')
const tab = ref('seeds')
const page = ref(1)
const loading = ref(false)
let timer
const names = { seeds: '当前做种', ranked: '本轮入选', pending: '等待站点确认' }
const rows = computed(() => view.value[tab.value] || [])
const pages = computed(() => Math.max(1, Math.ceil(rows.value.length / 25)))
const visible = computed(() => rows.value.slice((page.value - 1) * 25, page.value * 25))
watch(tab, () => { page.value = 1 })
watch(pages, count => { page.value = Math.min(page.value, count) })
const fmt = (v, digits = 3) => v == null ? '—' : Number(v).toLocaleString('zh-CN', {maximumFractionDigits: digits})
async function load(manual = false) {
  if (loading.value) return
  loading.value = true
  try {
    const base = 'plugin/MTeamBonusFlow/'
    view.value = manual ? await props.api.post(base + 'refresh', {}) : await props.api.get(base + 'status')
    error.value = ''
  } catch { error.value = '读取插件状态失败，请重试。' }
  finally { loading.value = false }
}
onMounted(() => { load(); timer = setInterval(() => load(), 30000) })
onUnmounted(() => clearInterval(timer))
</script>
<template>
  <VCard title="M-Team 刷魔">
    <VCardText>
      <div class="d-flex flex-wrap align-center ga-5 mb-4">
        <div><small>官方时魔 / 小时</small><div class="text-h5">{{ fmt(view.hourly) }}</div></div>
        <div><small>魔力余额</small><div class="text-h5">{{ fmt(view.balance) }}</div></div>
        <div><small>上次同步</small><div>{{ view.synced ? new Date(view.synced).toLocaleString() : '尚未同步' }}</div></div>
        <VBtn :loading="loading || view.busy" :disabled="!view.enabled" @click="load(true)">立即同步并预览</VBtn>
      </div>
      <VAlert v-if="error || view.error" type="warning" class="mb-3">{{ error || view.error }}</VAlert>
      <p v-if="view.enabled === false">在插件配置中选择 M-Team 站点并启用同步。</p>
      <p v-if="view.enabled">{{ view.auto ? '定时自动下载已开启' : '预览模式' }} · 公式 L {{ fmt(view.scale) }} {{ view.scale_source }}</p>
      <VTabs v-model="tab" show-arrows><VTab v-for="(name, key) in names" :key="key" :value="key">{{ name }}（{{ view[key]?.length ?? 0 }}）</VTab></VTabs>
      <p v-if="tab === 'ranked'" class="my-2">本轮扫描 {{ view.scanned ?? '—' }} 个种子，{{ view.eligible ?? '—' }} 个通过筛选。按每 GB 新增时魔逐个占用预算与名额。</p>
      <p v-if="tab === 'seeds'" class="my-2">贡献表示停止该种预计减少的时魔。估算包含已核实的等级加成 {{ fmt(view.class_rate ?? 0) }}%，完整加成以官方时魔为准。</p>
      <VTable density="compact">
        <thead><tr><th>种子</th><th>体积（GiB）</th><th>种龄（周）</th><th>做种人数</th><th>{{ tab === 'seeds' ? '贡献 / 小时' : '预计新增 / 小时' }}</th><th>每 GB 时魔</th><th v-if="tab === 'pending'">进度</th></tr></thead>
        <tbody><tr v-for="r in visible" :key="r.id">
          <td>{{ r.title }}</td><td>{{ fmt(r.size / 1073741824, 2) }}</td>
          <td>{{ fmt(r.created == null ? null : (Date.parse(view.synced) / 1000 - r.created) / 604800, 1) }}</td>
          <td>{{ r.seeders ?? '—' }}</td><td>{{ fmt(r.gain, 6) }}</td><td>{{ fmt(r.density, 6) }}</td>
          <td v-if="tab === 'pending'">{{ r.progress == null ? '待确认' : fmt(r.progress * 100, 1) + '%' }}</td>
        </tr></tbody>
      </VTable>
      <p v-if="!rows.length" class="my-3">暂无{{ names[tab] }}记录</p>
      <VPagination v-if="pages > 1" v-model="page" :length="pages" />
    </VCardText>
  </VCard>
</template>
