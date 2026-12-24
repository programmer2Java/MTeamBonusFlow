<script setup>
import { ref, computed, onMounted, onUnmounted, watch } from 'vue'
import RemoveSeedDialog from './RemoveSeedDialog.vue'
import { apiMessage, formatBytes, formatNumber as fmt, groupedRows, sortedRows } from './rows'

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
const sort = ref('gain')
const descending = ref(false)
const group = ref(false)
const checked = ref([])
const tabs = { seeds: '当前做种', candidates: '候选种子', pending: '等待站点确认' }
const qb = ref({ rows: {} })
const qbError = ref('')
const qbNotice = ref('')
const syncingQB = ref(false)
const qbAvailable = ref(false)
const batch = ref({})
const batchLoading = ref(false)
const batchStarting = ref(false)
const batchActive = computed(() => ['queued', 'running'].includes(batch.value.state))
const pendingQB = computed(() => Object.values(qb.value.rows)
  .filter(row => row.can_match && row.verify_state !== 'verify_abandoned').length)
const matching = ref('')
const removing = ref(false)
const removeTarget = ref(null)
const checkedSeeds = ref(new Map())
const removalProgress = ref(0)
const removalIssues = ref([])
const addTarget = ref(null)
const extraTags = ref('')
const promo = ref('all')
const promotions = [{ title: '全部促销状态', value: 'all' }, { title: '仅免费', value: 'free' },
  { title: '仅非免费', value: 'paid' }]
const tagFilter = ref(null)
const groupTags = ref(false)
const onlyPrune = ref(false)
const tagOptions = computed(() => [...new Set(Object.values(qb.value.rows).flatMap(row => row.tags))].sort())
const sorting = [{ title: '每 GiB 时魔', value: 'density' }, { title: '时魔 / 小时', value: 'gain' },
  { title: '名称', value: 'title' }, { title: '体积', value: 'size' },
  { title: '种龄', value: 'age' }, { title: '做种人数', value: 'seeders' }]
const displayedResults = computed(() => results.value.length ? results.value : view.value.last_results || [])
const resultsText = { added: '已添加', skipped: '已跳过', failed: '待核对或失败' }
const base = 'plugin/MTeamBonusFlow/'
let timer
let batchTimer
let syncAttemptedRevision

const seedTab = computed(() => tab.value === 'seeds')
const candidateTab = computed(() => tab.value === 'candidates')
const ready = computed(() => Boolean(view.value.enabled && view.value.revision && view.value.downloader && !view.value.busy))
const seedActionsBusy = computed(() => syncing.value || view.value.busy || batchActive.value ||
  batchStarting.value || Boolean(matching.value) || removing.value)
const waitingForSync = computed(() => (view.value.retry_after || 0) * 1000 > Date.now())
const canSelectSeeds = computed(() => Boolean(view.value.enabled && qb.value.revision &&
  qb.value.downloader === view.value.downloader && !removing.value))
const canRemoveSeeds = computed(() => canSelectSeeds.value && qbAvailable.value && !seedActionsBusy.value && !syncingQB.value)
const ranked = computed(() => new Set((view.value.ranked || []).map(r => r.id)))
const pruneIds = computed(() => new Set(view.value.prune_preview?.ids || []))
const rows = computed(() => {
  const text = (search.value || '').trim().toLocaleLowerCase()
  const at = new Date(view.value.synced || 0).getTime() / 1000
  const data = (view.value[tab.value] || [])
    .filter(r => r.title.toLocaleLowerCase().includes(text))
    .filter(r => !candidateTab.value || promo.value === 'all' || r.free === (promo.value === 'free'))
    .map(r => ({ ...r, qb: qb.value.rows[r.id], age: r.created == null ? null : Math.max(0, at - r.created) / 604800 }))
    .filter(r => !seedTab.value || !onlyPrune.value || !pruneIds.value.size || pruneIds.value.has(r.id))
    .filter(r => !seedTab.value || !tagFilter.value || r.qb?.tags.includes(tagFilter.value))
  const sorted = sortedRows(data, sort.value, descending.value)
  if (candidateTab.value && group.value) {
    return groupedRows(sorted, r => [r.source === 'older' ? '轮换老种' : '近期种子'])
  }
  if (seedTab.value && groupTags.value) {
    return groupedRows(sorted, r => r.qb?.tags.length ? r.qb.tags : ['无 qB 标签'])
  }
  return sorted
})
const pages = computed(() => Math.max(1, Math.ceil(rows.value.length / 25)))
const visible = computed(() => rows.value.slice((page.value - 1) * 25, page.value * 25))
const allVisibleChecked = computed(() => visible.value.length && visible.value.every(r => checked.value.includes(r.id)))
const eligibleSeeds = computed(() => new Map(rows.value.filter(r => r.qb?.deletable).map(r => [r.id, r])))
const seedChecked = row => Boolean(row.qb?.deletable && checkedSeeds.value.get(row.id) === row.qb.hash)
const selectedSeeds = computed(() => [...eligibleSeeds.value.values()].filter(seedChecked))
const visibleSeedIds = computed(() => [...new Set(visible.value.filter(r => r.qb?.deletable).map(r => r.id))])
const checkedOnPage = computed(() => visibleSeedIds.value.filter(id => seedChecked(eligibleSeeds.value.get(id))).length)
const columns = computed(() => candidateTab.value || (seedTab.value && qb.value.qb) ? 9 : seedTab.value ? 8 : 7)
const diagnostics = computed(() => Object.entries(view.value.rejected || {}).map(([reason, n]) => `${reason} ${n}`).join(' · '))
const timeText = timestamp => timestamp ? new Date(timestamp).toLocaleString() : '尚未同步'
watch([tab, search, sort, descending, group, promo, tagFilter, groupTags, onlyPrune], () => { page.value = 1 })
watch(tab, () => {
  sort.value = seedTab.value ? 'gain' : 'density'
  descending.value = !seedTab.value
  if (seedTab.value) { loadQB(); loadBatch() }
})
watch(promo, () => { checked.value = [] })
watch(pages, count => { page.value = Math.min(page.value, count) })
watch(() => view.value.revision, () => { checked.value = [] })
watch([search, tagFilter, tab, onlyPrune, () => qb.value.revision], () => { checkedSeeds.value.clear() })
watch(() => pruneIds.value.size, count => { if (!count) onlyPrune.value = false })
watch(() => view.value.downloader, () => {
  qb.value = { rows: {} }
  qbAvailable.value = false
})

function checkPage(selected) {
  const ids = new Set(visible.value.map(r => r.id))
  checked.value = selected ? [...new Set([...checked.value, ...ids])] : checked.value.filter(id => !ids.has(id))
}

function checkSeeds(ids, selected) {
  if (!canSelectSeeds.value) return
  for (const id of ids) {
    if (!selected) checkedSeeds.value.delete(id)
    else if (eligibleSeeds.value.has(id)) checkedSeeds.value.set(id, eligibleSeeds.value.get(id).qb.hash)
  }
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

async function loadQB() {
  const downloader = view.value.downloader
  if (syncingQB.value || !downloader) return
  syncingQB.value = true
  try {
    const payload = await props.api.get(base + 'seeds/qb')
    if (view.value.downloader !== downloader) return
    qbAvailable.value = !payload.busy && !payload.error
    if (payload.busy) return
    qbError.value = payload.error || ''
    if (qbAvailable.value) qb.value = payload
  } catch (err) {
    qbAvailable.value = false
    qbError.value = apiMessage(err, '读取 qB 标签失败。')
  }
  finally { syncingQB.value = false }
}

async function loadBatch() {
  if (batchLoading.value) return
  batchLoading.value = true
  try {
    const wasActive = batchActive.value
    batch.value = await props.api.get(base + 'seeds/qb/batch')
    if (wasActive && !batchActive.value && seedTab.value) await loadQB()
  } catch (err) { qbError.value = apiMessage(err, '读取 qB 核验进度失败。') }
  finally { batchLoading.value = false }
}

async function startBatch() {
  if (batchStarting.value || batchActive.value) return
  batchStarting.value = true
  qbError.value = ''
  qbNotice.value = ''
  try {
    batch.value = await props.api.post(base + 'seeds/qb/batch', { revision: qb.value.revision })
  } catch (err) { qbError.value = apiMessage(err, '启动批量核验失败。') }
  finally { batchStarting.value = false }
}

watch(batchActive, active => {
  clearInterval(batchTimer)
  if (active) batchTimer = setInterval(loadBatch, 2000)
})

async function match(row) {
  matching.value = row.id
  qbError.value = ''
  qbNotice.value = ''
  try {
    await props.api.post(base + 'seeds/qb/match', { id: row.id, revision: qb.value.revision })
    await loadQB()
  } catch (err) { qbError.value = apiMessage(err, '站点哈希核对失败。') }
  finally { matching.value = '' }
}

function openRemoval(seeds) {
  if (!canRemoveSeeds.value || !seeds.length) return
  removeTarget.value = { rows: seeds.map(row => ({ ...row, ...row.qb })), revision: qb.value.revision }
}

async function remove(options) {
  if (!removeTarget.value || !canRemoveSeeds.value) return
  const target = removeTarget.value
  if (target.revision !== qb.value.revision) {
    qbError.value = '下载器配置已变化，请重新选择要移除的种子。'
    removeTarget.value = null
    return
  }
  removing.value = true
  removalProgress.value = 0
  removalIssues.value = []
  qbError.value = ''
  qbNotice.value = ''
  const submitted = new Set()
  let removed = 0
  let pending = 0
  try {
    for (const row of target.rows) {
      try {
        const result = await props.api.post(base + 'seeds/qb/remove', {
          ...options, id: row.id, revision: target.revision, torrent_hash: row.hash,
        })
        submitted.add(row.id)
        if (result.state === 'removed') {
          removed++
        } else {
          pending++
          removalIssues.value.push({ id: row.id, title: row.title, reason: result.message || '等待 qB 确认' })
        }
      } catch (err) {
        removalIssues.value.push({ id: row.id, title: row.title, reason: apiMessage(err, '移除请求失败，请核对 qB 任务。') })
      } finally { removalProgress.value++ }
    }
    for (const id of submitted) checkedSeeds.value.delete(id)
    qbNotice.value = `已移除 ${removed} 条 · 待确认 ${pending} 条 · 失败 ${target.rows.length - removed - pending} 条`
    await loadQB()
  } finally {
    removeTarget.value = null
    removing.value = false
  }
}

function openAdd(ids) {
  if (!ready.value || adding.value || syncing.value || !ids.length) return
  const byId = new Map((view.value.candidates || []).map(row => [row.id, row]))
  const selected = ids.map(id => byId.get(id)).filter(Boolean)
  extraTags.value = view.value.default_qb_tags || ''
  addTarget.value = { ids: selected.map(row => row.id), revision: view.value.revision,
                      paid: selected.filter(row => !row.free).length }
}

async function add() {
  if (!addTarget.value || adding.value) return
  adding.value = true
  results.value = []
  const target = addTarget.value
  try {
    const payload = await props.api.post(base + 'candidates/add', {
      revision: target.revision, ids: target.ids, allow_paid: target.paid > 0,
      qb_tags: view.value.qb ? extraTags.value : null,
    })
    results.value = payload.results
    checked.value = []
    await load(false, true)
  } catch (err) {
    const message = apiMessage(err, '提交候选失败。')
    await load(false, true)
    error.value = message
  } finally {
    addTarget.value = null
    adding.value = false
  }
}

async function update(manual = false) {
  await load(manual)
  if (seedTab.value) {
    await loadQB()
    if (qb.value.requires_sync && qbAvailable.value && view.value.enabled && !seedActionsBusy.value &&
        !waitingForSync.value && syncAttemptedRevision !== qb.value.revision) {
      syncAttemptedRevision = qb.value.revision
      if (!manual) {
        await load(true)
        await loadQB()
      }
    }
    await loadBatch()
  }
}

onMounted(() => { update(); timer = setInterval(() => { if (!adding.value && !removing.value && !matching.value) update() }, 30000) })
onUnmounted(() => { clearInterval(timer); clearInterval(batchTimer) })
</script>

<template>
  <VCard title="M-Team 刷魔">
    <VCardText>
      <div class="d-flex flex-wrap align-center ga-5 mb-4">
        <div><small>官方时魔 / 小时</small><div class="text-h5">{{ fmt(view.hourly) }}</div></div>
        <div><small>魔力余额</small><div class="text-h5">{{ fmt(view.balance) }}</div></div>
        <div><small>上次同步</small><div>{{ timeText(view.synced) }}</div></div>
        <VBtn color="primary" :loading="syncing || view.busy" :disabled="!view.enabled || adding || removing"
          @click="update(true)">立即同步并预览</VBtn>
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
        <VTab v-for="(name, key) in tabs" :key="key" :value="key">{{ name }}（{{ view[key]?.length ?? 0 }}）</VTab>
      </VTabs>
      <div class="d-flex flex-wrap align-center ga-3 my-4">
        <VTextField v-model="search" clearable label="搜索种子" density="comfortable" hide-details />
        <VSelect v-model="sort" :items="sorting" label="排序" density="comfortable" hide-details />
        <VBtn variant="text" @click="descending = !descending">{{ descending ? '降序' : '升序' }}</VBtn>
        <VSelect v-if="candidateTab" v-model="promo" :items="promotions" label="促销状态" density="comfortable" hide-details />
        <VCheckbox v-if="candidateTab" v-model="group" label="按新种与老种分组" hide-details />
        <VCheckbox v-if="seedTab && pruneIds.size" v-model="onlyPrune" label="仅看拟淘汰" hide-details />
        <template v-if="seedTab && qb.qb">
          <VSelect v-model="tagFilter" :items="tagOptions" label="筛选 qB 标签" clearable density="comfortable" hide-details />
          <VCheckbox v-model="groupTags" label="按 qB 标签分组" hide-details />
        </template>
      </div>
      <VAlert v-if="seedTab && view.prune_preview" type="info" variant="tonal" class="mb-3">
        {{ view.prune_preview.message || `最近同步拟淘汰 ${pruneIds.size} 项，仅作预览。` }}
      </VAlert>
      <VAlert v-if="seedTab && qbError" type="warning" class="mb-3">{{ qbError }}</VAlert>
      <VAlert v-if="seedTab && qbNotice" type="info" class="mb-3">{{ qbNotice }}</VAlert>
      <VAlert v-if="seedTab && removalIssues.length" type="warning" class="mb-3">
        <div v-for="issue in removalIssues" :key="issue.id">{{ issue.title }} · {{ issue.reason }}</div>
      </VAlert>
      <div v-if="seedTab && (qb.qb || batch.state)" class="d-flex flex-wrap align-center ga-3 mb-3">
        <VBtn v-if="qb.qb" color="error" variant="tonal" :disabled="!canRemoveSeeds || !selectedSeeds.length"
          @click="openRemoval(selectedSeeds)">移除所选（{{ selectedSeeds.length }}）</VBtn>
        <VBtn v-if="selectedSeeds.length" variant="text" :disabled="removing" @click="checkedSeeds.clear()">清除选择</VBtn>
        <VBtn v-if="qb.qb" variant="outlined" :loading="batchStarting"
          :disabled="seedActionsBusy || !pendingQB"
          @click="startBatch">批量核验（{{ pendingQB }}）</VBtn>
        <span v-if="batch.state === 'queued'">核验已排队</span>
        <span v-else-if="batch.total">
          {{ batchActive ? '正在核验' : '本次核验' }} {{ batch.matched + batch.failed }} / {{ batch.total }} ·
          成功 {{ batch.matched }} · 未匹配 {{ batch.failed }}
        </span>
        <span v-if="batch.message">{{ batch.message }}</span>
        <VProgressLinear v-if="batchActive" :indeterminate="!batch.total" color="primary"
          :model-value="batch.total ? (batch.matched + batch.failed) / batch.total * 100 : 0" aria-label="核验进度" />
      </div>
      <p v-if="seedTab && qb.requires_sync" class="text-body-2 mb-3" role="status">
        {{ syncing ? '正在同步当前做种，同步完成后可操作已匹配的任务。' : waitingForSync
          ? '站点限制了同步请求，请在退避结束后点击「立即同步并预览」。'
          : '请点击「立即同步并预览」，同步后即可勾选和移除已匹配的任务。' }}
      </p>
      <p v-else-if="seedTab && qb.qb && rows.length && !eligibleSeeds.size" class="text-body-2 mb-3">
        当前列表没有可移除的 qB 任务。可先核验标为「待核验」的种子。
      </p>
      <template v-if="candidateTab">
        <div class="d-flex flex-wrap align-center ga-3 mb-3">
          <VBtn color="primary" :disabled="!ready || syncing || !checked.length" :loading="adding"
            @click="openAdd(checked)">添加所选（{{ checked.length }}）</VBtn>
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
            <th v-if="seedTab && qb.qb">
              <VCheckbox :model-value="checkedOnPage > 0 && checkedOnPage === visibleSeedIds.length"
                :indeterminate="checkedOnPage > 0 && checkedOnPage < visibleSeedIds.length"
                :disabled="!canSelectSeeds || !visibleSeedIds.length" aria-label="选择本页已核验的做种任务"
                hide-details @update:model-value="checkSeeds(visibleSeedIds, $event)" />
            </th>
            <th>种子</th><th>体积</th><th>种龄（周）</th><th>做种人数</th>
            <th v-if="candidateTab">促销</th><th v-if="seedTab">qB 标签</th>
            <th>{{ tab === 'seeds' ? '贡献 / 小时' : '预计新增 / 小时' }}</th><th>每 GiB 时魔</th>
            <th v-if="tab === 'pending'">进度</th><th v-if="candidateTab || seedTab">操作</th>
          </tr>
        </thead>
        <tbody>
          <template v-for="(r, index) in visible" :key="`${r.id}/${r.group || ''}`">
            <tr v-if="r.group && r.group !== visible[index - 1]?.group"><th :colspan="columns" scope="rowgroup">{{ r.group }}</th></tr>
            <tr>
              <td v-if="candidateTab">
                <VCheckbox v-model="checked" :value="r.id" :aria-label="'选择 ' + r.title" :disabled="!ready || adding" hide-details />
              </td>
              <td v-if="seedTab && qb.qb">
                <VCheckbox :model-value="seedChecked(r)" :aria-label="'选择 ' + r.title"
                  :disabled="!canSelectSeeds || !r.qb?.deletable" hide-details
                  @update:model-value="checkSeeds([r.id], $event)" />
              </td>
              <td>{{ r.title }}
                <VChip v-if="candidateTab && ranked.has(r.id)" class="ma-1" size="small" color="primary">自动入选</VChip>
                <VChip v-if="candidateTab && r.manually_removed" class="ma-1" size="small">曾手动移除</VChip>
                <VChip v-if="seedTab && pruneIds.has(r.id)" class="ma-1" size="small">拟淘汰</VChip>
              </td>
              <td class="text-no-wrap" :title="`${fmt(r.size, 0)} B`">{{ formatBytes(r.size) }}</td><td>{{ fmt(r.age, 1) }}</td>
              <td>{{ r.seeders ?? '—' }}</td>
              <td v-if="candidateTab"><VChip size="small" :color="r.free ? 'success' : undefined">{{ r.free ? '免费' : '非免费' }}</VChip></td>
              <td v-if="seedTab">
                <VChip v-for="tag in r.qb?.tags ?? []" :key="tag" class="ma-1" size="small" :variant="r.qb?.matched ? 'tonal' : 'outlined'">{{ tag }}</VChip>
                <span v-if="r.qb?.verify_state === 'verify_abandoned'" class="text-caption" :title="r.qb.verify_reason">
                  已放弃核验，请检查下载器
                </span>
                <span v-else-if="r.qb?.can_match" class="text-caption" title="可通过站点哈希核验 qB 任务">
                  {{ r.qb.hint && !r.qb.tags.length ? '无标签 · 待核验' : '待核验' }}
                </span>
                <span v-else-if="!r.qb?.tags?.length">{{ r.qb?.matched ? '无标签' : '—' }}</span>
              </td>
              <td>{{ fmt(r.gain, 6) }}</td><td>{{ fmt(r.density, 6) }}</td>
              <td v-if="tab === 'pending'">{{ r.progress == null ? '待确认' : fmt(r.progress * 100, 1) + '%' }}</td>
              <td v-if="candidateTab"><VBtn size="small" variant="text" :disabled="!ready || adding || syncing" @click="openAdd([r.id])">添加</VBtn></td>
              <td v-if="seedTab">
                <VBtn v-if="r.qb?.deletable" size="small" color="error" variant="text" :disabled="!canRemoveSeeds"
                  @click="openRemoval([r])">移除</VBtn>
                <VBtn v-else-if="r.qb?.can_match" size="small" variant="text" :loading="matching === r.id"
                  :disabled="seedActionsBusy" @click="match(r)">核验 qB</VBtn>
                <span v-else-if="qb.requires_sync && r.qb?.matched" class="text-caption">待同步</span>
              </td>
            </tr>
          </template>
        </tbody>
      </VTable>
      <p v-if="!rows.length" class="my-3">暂无{{ tabs[tab] }}记录</p>
      <VPagination v-if="pages > 1" v-model="page" :length="pages" />
      <RemoveSeedDialog :rows="removeTarget?.rows" :busy="removing" :disabled="!canRemoveSeeds"
        :progress="removalProgress" @close="removeTarget = null" @remove="remove" />
      <VDialog :model-value="Boolean(addTarget)" :persistent="adding" max-width="520"
        @update:model-value="value => { if (!value) addTarget = null }">
        <VCard title="添加候选种子">
          <VCardText>
            <p class="mb-3">将 {{ addTarget?.ids.length ?? 0 }} 个种子提交到 {{ view.downloader }}。</p>
            <VAlert v-if="addTarget?.paid" type="warning" variant="tonal" class="mb-3">
              其中 {{ addTarget.paid }} 个非免费种子，下载可能计入站点下载量。
            </VAlert>
            <VTextField v-if="view.qb" v-model="extraTags" label="qB 标签" variant="outlined"
              hint="用逗号分隔，可留空" persistent-hint :disabled="adding" />
          </VCardText>
          <VCardActions>
            <VSpacer />
            <VBtn :disabled="adding" @click="addTarget = null">取消</VBtn>
            <VBtn color="primary" :loading="adding" @click="add">确认添加</VBtn>
          </VCardActions>
        </VCard>
      </VDialog>
    </VCardText>
  </VCard>
</template>
