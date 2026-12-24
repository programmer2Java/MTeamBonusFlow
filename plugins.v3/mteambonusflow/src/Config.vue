<script setup>
import { computed, onMounted, ref, watch } from 'vue'

const props = defineProps({ api: Object, initialConfig: Object })
const emit = defineEmits(['save', 'close', 'layout'])
const options = ref(null)
const form = ref({})
const errors = ref({})
const error = ref('')
const schedule = ref({})
const saving = ref(false)
const advanced = ref(false)
const loading = ref(false)
const sizeUnits = ['MiB', 'GiB', 'TiB']
const unitBytes = { MiB: 1024 ** 2, GiB: 1024 ** 3, TiB: 1024 ** 4 }
const modes = [{ title: '每隔 N 分钟', value: 'interval' }, { title: 'Cron', value: 'cron' }]
const scheduleField = computed(() => form.value.schedule_mode === 'cron' ? 'cron' : 'interval_minutes')

const apiBase = 'plugin/MTeamBonusFlow/'
let previewRequest = 0

function message(err, fallback) {
  const detail = err?.response?.data?.detail
  return typeof detail === 'string' ? detail : fallback
}

const nonNegative = value => value != null && value !== '' && Number.isFinite(Number(value)) && Number(value) >= 0

watch(() => [options.value, props.initialConfig], () => {
  form.value = { ...options.value?.defaults, ...props.initialConfig }
  errors.value = {}
  advanced.value = Boolean(form.value.manual_l)
}, { immediate: true })

async function load() {
  loading.value = true
  error.value = ''
  try { options.value = await props.api.get(apiBase + 'options') }
  catch (err) { error.value = message(err, '读取站点和下载器失败。') }
  finally { loading.value = false }
}

function scheduleInput() {
  return {
    schedule_mode: form.value.schedule_mode,
    interval_minutes: form.value.schedule_mode === 'interval' ? form.value.interval_minutes || null : null,
    cron: form.value.cron || '',
  }
}

async function preview(payload = scheduleInput()) {
  const id = ++previewRequest
  try {
    const next = await props.api.post(apiBase + 'schedule-preview', payload)
    if (id === previewRequest) schedule.value = next
    return next
  } catch (err) {
    const next = { error: message(err, '暂时无法验证调度，请重试。') }
    if (id === previewRequest) schedule.value = next
    return next
  }
}

watch(() => [form.value.schedule_mode, form.value.interval_minutes, form.value.cron], (_, __, onCleanup) => {
  if (!options.value) return
  schedule.value = {}
  previewRequest++
  const timer = setTimeout(() => preview(), 350)
  onCleanup(() => clearTimeout(timer))
})

onMounted(() => {
  emit('layout', { maxWidth: '800px' })
  load()
})

async function save() {
  const draft = { ...form.value }
  const invalid = {}
  if (!draft.site) invalid.site = '请选择 M-Team 站点。'
  if (!(Number(draft.budget) > 0)) invalid.budget = '请输入大于 0 的体积预算。'
  if (!Number.isInteger(+draft.slots) || draft.slots < 1 || draft.slots > 100) invalid.slots = '请输入 1–100 的整数。'
  if (draft.auto && !draft.downloader) invalid.downloader = '开启自动下载需要选择下载器。'
  if (draft.auto_min_gain != null && draft.auto_min_gain !== '' && !nonNegative(draft.auto_min_gain)) {
    invalid.auto_min_gain = '请输入非负数，或留空。'
  }
  if (draft.prune_preview_enabled) {
    if (!nonNegative(draft.prune_min_gain)) invalid.prune_min_gain = '请输入非负数。'
    if (!nonNegative(draft.prune_after_days)) invalid.prune_after_days = '请输入非负数。'
  }
  if (draft.manual_l && !(Number(draft.manual_l) > 0)) invalid.manual_l = '请输入大于 0 的数值，或留空。'
  const { min_torrent_size: min, max_torrent_size: max, min_torrent_unit: minUnit, max_torrent_unit: maxUnit } = draft
  const lower = min == null || min === '' ? null : Number(min) * unitBytes[minUnit]
  const upper = max == null || max === '' ? null : Number(max) * unitBytes[maxUnit]
  if (lower !== null && !(lower >= 1 && lower <= Number.MAX_SAFE_INTEGER)) invalid.min_torrent_size = '请输入有效的正数，或留空。'
  if (upper !== null && !(upper >= 1 && upper <= Number.MAX_SAFE_INTEGER)) invalid.max_torrent_size = '请输入有效的正数，或留空。'
  if (lower !== null && upper !== null && lower > upper) invalid.max_torrent_size = '最大体积须大于或等于最小体积。'
  const tags = (draft.qb_tags || '').split(/[,，]/).map(tag => tag.trim()).filter(Boolean)
  if (tags.length > 20 || tags.some(tag => tag.length > 64 || /^MTeamBonusFlow-/i.test(tag))) {
    invalid.qb_tags = '最多 20 个标签，每个最多 64 字符。MTeamBonusFlow- 为保留前缀。'
  }
  errors.value = invalid
  if (invalid.manual_l) advanced.value = true
  if (Object.keys(invalid).length) return
  saving.value = true
  try {
    const next = await preview()
    if (!next.error) emit('save', draft)
  } finally { saving.value = false }
}

const nextTime = computed(() => schedule.value.next_run?.replace('T', ' ').slice(0, 19))
</script>

<template>
  <VCard class="mtb-config">
    <VCardTitle class="mtb-config__title">M-Team 刷魔配置</VCardTitle>
    <VCardText class="mtb-config__body">
      <VProgressLinear v-if="loading" indeterminate />
      <VAlert v-if="error" type="warning">
        {{ error }}
        <VBtn size="small" variant="text" @click="load">重试</VBtn>
      </VAlert>

      <VForm v-if="options" id="mteam-bonus-config" :disabled="saving" @submit.prevent="save">
        <section class="mtb-config__section">
          <h3>站点与下载器</h3>
          <VSwitch v-model="form.enabled" color="primary" label="启用插件" hide-details />
          <div class="mtb-config__grid">
            <VSelect v-model="form.site" :items="options.sites" label="M-Team 站点" variant="outlined"
              :error-messages="errors.site" hide-details="auto" />
            <VSelect v-model="form.downloader" :items="options.downloaders" label="下载器" variant="outlined"
              hint="使用下载器的默认保存目录" persistent-hint :error-messages="errors.downloader" clearable />
          </div>
          <VTextField v-model="form.qb_tags" label="默认 qB 标签" variant="outlined"
            hint="多个标签用逗号分隔，手动添加时可以修改" persistent-hint :error-messages="errors.qb_tags" />
        </section>

        <section class="mtb-config__section">
          <h3>筛选与资源限制</h3>
          <div class="mtb-config__grid">
            <VTextField v-model.number="form.budget" type="number" label="插件做种体积预算（GiB）"
              variant="outlined" :error-messages="errors.budget" hide-details="auto" />
            <VTextField v-model.number="form.slots" type="number" label="下载器并发上限"
              variant="outlined" :error-messages="errors.slots" hide-details="auto" />
            <div class="mtb-config__size">
              <VTextField v-model="form.min_torrent_size" type="number" label="单种最小体积"
                variant="outlined" placeholder="不限" :error-messages="errors.min_torrent_size" hide-details="auto" />
              <VSelect v-model="form.min_torrent_unit" :items="sizeUnits" aria-label="最小体积单位"
                variant="outlined" hide-details />
            </div>
            <div class="mtb-config__size">
              <VTextField v-model="form.max_torrent_size" type="number" label="单种最大体积"
                variant="outlined" placeholder="不限" :error-messages="errors.max_torrent_size" hide-details="auto" />
              <VSelect v-model="form.max_torrent_unit" :items="sizeUnits" aria-label="最大体积单位"
                variant="outlined" hide-details />
            </div>
            <VSwitch v-model="form.free_only" color="primary" label="自动下载仅选免费种" hide-details />
            <VSwitch v-model="form.allow_hr" color="primary" label="允许 H&amp;R 种子" hide-details />
          </div>
          <details :open="advanced" class="mtb-config__advanced" @toggle="advanced = $event.target.open">
            <summary>高级设置</summary>
            <VTextField v-model="form.manual_l" type="number" label="备用公式参数 L" variant="outlined"
              hint="留空时优先使用站点提供或可核实的参数" persistent-hint :error-messages="errors.manual_l" />
          </details>
        </section>

        <section class="mtb-config__section">
          <h3>自动化与调度</h3>
          <VSwitch v-model="form.auto" color="primary" label="自动下载"
            hint="关闭时，定时任务仍同步时魔和候选" persistent-hint />
          <VTextField v-model.number="form.auto_min_gain" type="number" min="0" step="any"
            label="自动入选最低新增时魔" variant="outlined" :error-messages="errors.auto_min_gain"
            hint="单位为时魔/小时。留空或填 0 时不设门槛，手动添加不受影响。" persistent-hint />
          <VSwitch v-model="form.auto_verify" color="primary" label="自动核验 qB"
            hint="同步后分批匹配哈希，每个种子最多尝试 3 次" persistent-hint />
          <VSwitch v-model="form.prune_preview_enabled" color="primary" label="淘汰预览"
            hint="在当前做种标记符合条件的 qB 托管任务，仅预览并保留文件。默认关闭。" persistent-hint />
          <div v-if="form.prune_preview_enabled" class="mtb-config__grid">
            <VTextField v-model.number="form.prune_min_gain" type="number" min="0" step="any"
              label="低收益阈值（时魔/小时）" variant="outlined" :error-messages="errors.prune_min_gain"
              hint="低于此值才标记，默认 0.01" persistent-hint />
            <VTextField v-model.number="form.prune_after_days" type="number" min="0" step="any"
              label="最短托管天数" variant="outlined" :error-messages="errors.prune_after_days"
              hint="超过此天数才标记，默认 3 天" persistent-hint />
          </div>
          <div class="mtb-config__grid">
            <VSelect v-model="form.schedule_mode" :items="modes" label="运行方式" variant="outlined" hide-details />
            <VTextField v-if="scheduleField === 'cron'" v-model="form.cron" label="Cron 表达式"
              variant="outlined" placeholder="0 9 * * mon-fri" hint="分钟 小时 日 月 星期，星期可用 mon–sun"
              persistent-hint :error-messages="schedule.error" />
            <VTextField v-else v-model="form.interval_minutes" type="number" label="运行间隔（分钟）"
              variant="outlined" :error-messages="schedule.error" hide-details="auto" />
          </div>
          <p v-if="nextTime" class="mtb-config__schedule">
            {{ form.enabled ? '预计下次运行' : '启用后的运行预览' }} {{ nextTime }} · {{ schedule.timezone }}
          </p>
        </section>
      </VForm>
    </VCardText>
    <VCardActions class="mtb-config__actions">
      <VBtn :disabled="saving" @click="emit('close')">取消</VBtn>
      <VBtn variant="flat" color="primary" type="submit" form="mteam-bonus-config"
        :disabled="!options" :loading="saving">保存</VBtn>
    </VCardActions>
  </VCard>
</template>

<style scoped>
.mtb-config { display: flex; flex-direction: column; max-height: 86dvh; }
.mtb-config__title { padding: 22px 28px 16px; }
.mtb-config__body { padding: 8px 28px 26px; overflow-y: auto; min-height: 0; }
.mtb-config__section { display: grid; gap: 12px; }
.mtb-config__section + .mtb-config__section {
  border-top: 1px solid rgba(var(--v-theme-on-surface), .12);
  margin-top: 24px; padding-top: 22px;
}
.mtb-config__section h3 { font-size: 1rem; font-weight: 650; margin: 0; }
.mtb-config__grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 14px 20px; align-items: start; }
.mtb-config__size { display: grid; grid-template-columns: minmax(0, 1fr) 92px; gap: 8px; }
.mtb-config__advanced { padding: 4px 0; }
.mtb-config__advanced summary { cursor: pointer; width: fit-content; }
.mtb-config__advanced[open] summary { margin-bottom: 16px; }
.mtb-config__schedule { font-size: .875rem; opacity: .78; margin: 0; }
.mtb-config__actions {
  justify-content: flex-end; gap: 8px; padding: 14px 28px;
  border-top: 1px solid rgba(var(--v-theme-on-surface), .12);
}
@media (max-width: 600px) {
  .mtb-config__title, .mtb-config__body, .mtb-config__actions { padding-inline: 18px; }
  .mtb-config__grid { grid-template-columns: minmax(0, 1fr); }
}
</style>
