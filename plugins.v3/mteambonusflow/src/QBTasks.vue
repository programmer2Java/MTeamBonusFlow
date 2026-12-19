<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { apiMessage, formatNumber as fmt, groupedRows, sortedRows } from './rows'

const props = defineProps({ api: Object })
const emit = defineEmits(['changed'])
const data = ref({ rows: [] })
const error = ref('')
const notice = ref('')
const loading = ref(false)
const deleting = ref(false)
const confirm = ref(null)
const files = ref(false)
const fileConfirmation = ref(false)
const search = ref('')
const label = ref(null)
const group = ref('none')
const sort = ref('title')
const descending = ref(false)
const page = ref(1)
const states = { downloading: '下载中', uploading: '做种中', stalledUP: '做种中',
  stalledDL: '等待下载', pausedUP: '已暂停', pausedDL: '已暂停', stoppedUP: '已停止',
  stoppedDL: '已停止', moving: '移动中', error: '错误' }
const groupOptions = [{ title: '不分组', value: 'none' }, { title: '按标签', value: 'tags' },
  { title: '按分类', value: 'category' }, { title: '按状态', value: 'state' }]
const sortOptions = [{ title: '名称', value: 'title' }, { title: '体积', value: 'size' },
  { title: '进度', value: 'progress' }, { title: '状态', value: 'state' },
  { title: '分类', value: 'category' }, { title: '标签', value: 'tagText' }]
const labels = computed(() => [...new Set(data.value.rows.flatMap(row => row.tags))].sort())
const rows = computed(() => {
  const text = (search.value || '').trim().toLocaleLowerCase()
  const matched = data.value.rows.filter(row => (!label.value || row.tags.includes(label.value)) &&
    row.title.toLocaleLowerCase().includes(text)).map(row => ({ ...row, tagText: row.tags.join(', ') }))
  const sorted = sortedRows(matched, sort.value, descending.value)
  if (group.value === 'none') return sorted
  return groupedRows(sorted, row => {
    if (group.value === 'tags') return row.tags.length ? row.tags : ['无标签']
    if (group.value === 'category') return [row.category || '无分类']
    return [states[row.state] || row.state || '未知状态']
  })
})
const pages = computed(() => Math.max(1, Math.ceil(rows.value.length / 25)))
const displayed = computed(() => rows.value.slice((page.value - 1) * 25, page.value * 25))
watch([search, label, group, sort, descending], () => { page.value = 1 })
watch(pages, value => { page.value = Math.min(page.value, value) })
const apiBase = 'plugin/MTeamBonusFlow/'

async function load() {
  if (loading.value) return
  loading.value = true
  try {
    data.value = await props.api.get(apiBase + 'qb-torrents')
    error.value = data.value.error || ''
  } catch (err) { error.value = apiMessage(err, '读取 qB 任务失败。') }
  finally { loading.value = false }
}
onMounted(load)

function open(row) {
  confirm.value = { ...row, revision: data.value.revision }
  files.value = false
  fileConfirmation.value = false
}

async function remove() {
  if (!confirm.value || deleting.value) return
  if (files.value && !fileConfirmation.value) {
    fileConfirmation.value = true
    return
  }
  deleting.value = true
  error.value = ''
  notice.value = ''
  const target = confirm.value
  try {
    const result = await props.api.post(apiBase + 'qb-torrents/remove', {
      revision: target.revision, torrent_hash: target.hash,
      delete_files: files.value, confirm_files: fileConfirmation.value,
    })
    notice.value = result.message || `已移除「${target.title}」`
    confirm.value = null
    await load()
    emit('changed')
  } catch (err) {
    error.value = apiMessage(err, '移除请求失败，请刷新确认任务状态。')
    confirm.value = null
    await loadAfterError()
  } finally { deleting.value = false }
}

async function loadAfterError() {
  const previous = error.value
  await load()
  error.value = previous
}
</script>

<template>
  <div class="py-4">
    <div class="d-flex flex-wrap align-center ga-3">
      <VTextField v-model="search" label="搜索 qB 任务" density="comfortable" clearable
        @click:clear="search = ''" hide-details />
      <VSelect v-model="label" :items="labels" label="标签" density="comfortable" clearable hide-details />
      <VSelect v-model="group" :items="groupOptions" label="分组" density="comfortable" hide-details />
      <VSelect v-model="sort" :items="sortOptions" label="排序" density="comfortable" hide-details />
      <VBtn variant="text" @click="descending = !descending">{{ descending ? '降序' : '升序' }}</VBtn>
      <VBtn variant="outlined" :loading="loading" @click="load">刷新 qB 任务</VBtn>
    </div>
    <VAlert v-if="error" class="my-3" type="warning">{{ error }}</VAlert>
    <VAlert v-if="notice" class="my-3" type="info">{{ notice }}</VAlert>
    <VTable class="mt-3" density="comfortable">
      <thead><tr><th>种子</th><th>标签</th><th>分类</th><th>状态</th><th>体积</th><th>进度</th><th>操作</th></tr></thead>
      <tbody>
        <template v-for="(row, index) in displayed" :key="row.hash + '/' + (row.group || '')">
          <tr v-if="row.group && row.group !== displayed[index - 1]?.group">
            <th colspan="7" scope="rowgroup">{{ row.group }}</th>
          </tr>
          <tr>
            <td>{{ row.title }}</td>
            <td><VChip v-for="tag in row.tags" :key="tag" class="ma-1" size="small">{{ tag }}</VChip><span v-if="!row.tags.length">—</span></td>
            <td>{{ row.category || '—' }}</td><td>{{ states[row.state] || row.state }}</td>
            <td>{{ fmt(row.size / 1073741824, 2) }} GiB</td><td>{{ fmt(row.progress * 100, 1) }}%</td>
            <td><VBtn v-if="row.deletable" color="error" variant="text" size="small" @click="open(row)">移除</VBtn></td>
          </tr>
        </template>
      </tbody>
    </VTable>
    <p v-if="!loading && !error && !displayed.length" class="py-3">没有符合条件的任务</p>
    <VPagination v-if="pages > 1" v-model="page" :length="pages" />
    <VDialog :model-value="Boolean(confirm)" :persistent="deleting" max-width="520"
      @update:model-value="value => { if (!value) confirm = null }">
      <VCard :title="fileConfirmation ? '确认删除下载文件' : '移除 qB 任务'">
        <VCardText>
          <p>{{ confirm?.title }}</p>
          <VAlert v-if="confirm?.hr" type="warning" variant="tonal" class="my-2">
            此种子带有 H&amp;R，移除后请留意站点保种要求。
          </VAlert>
          <VCheckbox v-if="!fileConfirmation" v-model="files" label="同时删除下载文件" hide-details />
          <p v-if="fileConfirmation">确认从 qB 下载器移除该任务并删除下载文件？</p>
          <p v-else-if="!files" class="text-body-2">保留已下载的文件。</p>
        </VCardText>
        <VCardActions>
          <VSpacer />
          <VBtn :disabled="deleting" @click="confirm = null">取消</VBtn>
          <VBtn color="error" :loading="deleting" @click="remove">
            {{ fileConfirmation ? '确认删除任务和文件' : files ? '继续' : '仅移除任务' }}
          </VBtn>
        </VCardActions>
      </VCard>
    </VDialog>
  </div>
</template>
