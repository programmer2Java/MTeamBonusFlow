<script setup>
import { ref, computed, onMounted, onUnmounted, watch } from 'vue'
import QBTasks from './QBTasks.vue'
import { apiMessage, formatNumber as fmt, groupedRows, sortedRows } from './rows'

const props = defineProps({ api: Object })
const view = ref({})
const error = ref('')
const tab = ref('seeds')
const page = ref(1)
const loading = ref(false)
const syncing = ref(false)
const adding = ref(false)
const results = ref([])
const search = ref('')
const sort = ref('density')
const descending = ref(true)
const group = ref(false)
const checked = ref([])
const tabs = { seeds: '当前做种', candidates: '候选种子', pending: '等待站点确认', qb: 'qB 任务' }
const sorting = [{ title: '每 GiB 时魔', value: 'density' }, { title: '时魔 / 小时', value: 'gain' },
  { title: '名称', value: 'title' }, { title: '体积', value: 'size' },
  { title: '种龄', value: 'age' }, { title: '做种人数', value: 'seeders' }]
const displayedResults = computed(() => results.value.length ? results.value : view.value.last_results || [])
const resultsText = { added: '已添加', skipped: '已跳过', failed: '待核对或失败' }
const base = 'plugin/MTeamBonusFlow/'
let timer

const candidateTab = computed(() => tab.value === 'candidates')
const ready = computed(() => Boolean(view.value.enabled && view.value.revision && view.value.downloader && !view.value.busy))
const ranked = computed(() => new Set((view.value.ranked || []).map(r => r.id)))
const rows = computed(() => {
  const text = (search.value || '').trim().toLocaleLowerCase()
  const at = new Date(view.value.synced || 0).getTime() / 1000
  const data = (view.value[tab.value] || []).filter(r => r.title.toLocaleLowerCase().includes(text))
    .map(r => ({ ...r, age: r.created == null ? null : Math.max(0, at - r.created) / 604800 }))
  const sorted = sortedRows(data, sort.value, descending.value)
  if (!candidateTab.value || !group.value) return sorted
  return groupedRows(sorted, r => [r.source === 'older' ? '轮换老种' : '近期种子'])
})
const pages = computed(() => Math.max(1, Math.ceil(rows.value.length / 25)))
const visible = computed(() => rows.value.slice((page.value - 1) * 25, page.value * 25))
const allVisibleChecked = computed(() => visible.value.length && visible.value.every(r => checked.value.includes(r.id)))
const columns = computed(() => candidateTab.value ? 8 : tab.value === 'pending' ? 7 : 6)
const diagnostics = computed(() => Object.entries(view.value.rejected || {}).map(([reason, n]) => `${reason} ${n}`).join(' · '))
const timeText = timestamp => timestamp ? new Date(timestamp).toLocaleString() : '尚未同步'
watch([tab, search, sort, descending, group], () => { page.value = 1 })
watch(pages, count => { page.value = Math.min(page.value, count) })
watch(() => view.value.revision, () => { checked.value = [] })

function checkPage(selected) {
  const ids = new Set(visible.value.map(r => r.id))
  checked.value = selected ? [...new Set([...checked.value, ...ids])] : checked.value.filter(id => !ids.has(id))
}

async function load(manual = false, refreshResult = false) {
  if (syncing.value || (!manual && loading.value && !refreshResult)) return
  syncing.value = manual
  loading.value = true
  try {
    view.value = manual ? await props.api.post(base + 'refresh', {}) : await props.api.get(base + 'status')
    error.value = ''
  } catch (err) { error.value = apiMessage(err, '读取插件状态失败，请重试。') }
  finally {
    loading.value = false
    syncing.value = false
  }
}

async function add(ids) {
  if (!ready.value || adding.value || syncing.value || !ids.length) return
  adding.value = true
  results.value = []
  try {
    const payload = await props.api.post(base + 'candidates/add', { revision: view.value.revision, ids })
    results.value = payload.results
    checked.value = []
    await load(false, true)
  } catch (err) {
    const message = apiMessage(err, '提交候选失败。')
    await load(false, true)
    error.value = message
  } finally { adding.value = false }
}

onMounted(() => { load(); timer = setInterval(() => { if (!adding.value) load() }, 30000) })
onUnmounted(() => clearInterval(timer))
</script>

<template>
  <VCard title="M-Team 刷魔">
    <VCardText>
      <div class="d-flex flex-wrap align-center ga-5 mb-4">
        <div><small>官方时魔 / 小时</small><div class="text-h5">{{ fmt(view.hourly) }}</div></div>
        <div><small>魔力余额</small><div class="text-h5">{{ fmt(view.balance) }}</div></div>
        <div><small>上次同步</small><div>{{ timeText(view.synced) }}</div></div>
        <VBtn color="primary" :loading="syncing || view.busy" :disabled="!view.enabled || adding"
          @click="load(true)">立即同步并预览</VBtn>
      </div>
      <VAlert v-if="error || view.error || view.schedule_error" type="warning" class="mb-3">
        {{ error || view.error || view.schedule_error }}
      </VAlert>
      <p v-if="view.enabled === false" class="mb-3">在插件配置中选择 M-Team 站点并启用同步。</p>
      <p v-if="view.enabled" class="mb-3">
        {{ view.auto ? '定时自动下载已开启' : '手动添加模式' }} · 公式 L {{ fmt(view.scale) }} {{ view.scale_source }}
        <span v-if="view.next_run"> · 下次运行 {{ view.next_run.replace('T', ' ').slice(0, 19) }}（{{ view.timezone }}）</span>
      </p>
      <VTabs v-model="tab" show-arrows>
        <VTab v-for="(name, key) in tabs" :key="key" :value="key">{{ name }}{{ key === 'qb' ? '' : `（${view[key]?.length ?? 0}）` }}</VTab>
      </VTabs>
      <QBTasks v-if="tab === 'qb'" :api="api" @changed="load(false, true)" />
      <template v-else>
        <div class="d-flex flex-wrap align-center ga-3 my-4">
          <VTextField v-model="search" clearable label="搜索种子" density="comfortable" hide-details />
          <VSelect v-model="sort" :items="sorting" label="排序" density="comfortable" hide-details />
          <VBtn variant="text" @click="descending = !descending">{{ descending ? '降序' : '升序' }}</VBtn>
          <VCheckbox v-if="candidateTab" v-model="group" label="按新种与老种分组" hide-details />
        </div>
        <template v-if="candidateTab">
          <div class="d-flex flex-wrap align-center ga-3 mb-3">
            <VBtn color="primary" :disabled="!ready || syncing || !checked.length" :loading="adding"
              @click="add(checked)">添加所选（{{ checked.length }}）</VBtn>
            <span>扫描 {{ view.scanned ?? '—' }} 个 · 自动入选 {{ ranked.size }} 个</span>
            <span v-if="view.available_slots != null">可用名额 {{ view.available_slots }} · 剩余 {{ fmt(view.available_bytes / 1073741824, 2) }} GiB</span>
          </div>
          <p v-if="!view.downloader" class="mb-2">选择下载器后可手动添加。</p>
          <p v-if="diagnostics" class="text-body-2 mb-2">{{ diagnostics }}</p>
          <VAlert v-if="displayedResults.length" type="info" variant="tonal" class="mb-3">
            <div v-for="result in displayedResults" :key="result.id">
              {{ resultsText[result.state] }} · {{ result.title }}{{ result.reason ? `（${result.reason}）` : '' }}
            </div>
          </VAlert>
        </template>
        <p v-if="tab === 'seeds'" class="my-2">贡献表示停止该种预计减少的时魔，估算包含已核实的 {{ fmt(view.class_rate ?? 0) }}% 等级加成。</p>
        <VTable density="compact">
          <thead>
            <tr>
              <th v-if="candidateTab">
                <VCheckbox :model-value="Boolean(allVisibleChecked)" :disabled="!ready || adding"
                  aria-label="选择本页" hide-details @update:model-value="checkPage" />
              </th>
              <th>种子</th><th>体积（GiB）</th><th>种龄（周）</th><th>做种人数</th>
              <th>{{ tab === 'seeds' ? '贡献 / 小时' : '预计新增 / 小时' }}</th><th>每 GiB 时魔</th>
              <th v-if="tab === 'pending'">进度</th><th v-if="candidateTab">操作</th>
            </tr>
          </thead>
          <tbody>
            <template v-for="(r, index) in visible" :key="r.id">
              <tr v-if="r.group && r.group !== visible[index - 1]?.group"><th :colspan="columns" scope="rowgroup">{{ r.group }}</th></tr>
              <tr>
                <td v-if="candidateTab">
                  <VCheckbox v-model="checked" :value="r.id" :aria-label="'选择 ' + r.title" :disabled="!ready || adding" hide-details />
                </td>
                <td>{{ r.title }}
                  <VChip v-if="candidateTab && ranked.has(r.id)" class="ma-1" size="small" color="primary">自动入选</VChip>
                  <VChip v-if="candidateTab && r.manually_removed" class="ma-1" size="small">曾手动移除</VChip>
                </td>
                <td>{{ fmt(r.size / 1073741824, 2) }}</td><td>{{ fmt(r.age, 1) }}</td>
                <td>{{ r.seeders ?? '—' }}</td><td>{{ fmt(r.gain, 6) }}</td><td>{{ fmt(r.density, 6) }}</td>
                <td v-if="tab === 'pending'">{{ r.progress == null ? '待确认' : fmt(r.progress * 100, 1) + '%' }}</td>
                <td v-if="candidateTab"><VBtn size="small" variant="text" :disabled="!ready || adding || syncing" @click="add([r.id])">添加</VBtn></td>
              </tr>
            </template>
          </tbody>
        </VTable>
        <p v-if="!rows.length" class="my-3">暂无{{ tabs[tab] }}记录</p>
        <VPagination v-if="pages > 1" v-model="page" :length="pages" />
      </template>
    </VCardText>
  </VCard>
</template>
