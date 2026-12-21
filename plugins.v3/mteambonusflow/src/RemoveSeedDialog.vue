<script setup>
import { ref, watch } from 'vue'
import { formatNumber as fmt } from './rows'

const props = defineProps({ rows: Array, busy: Boolean, disabled: Boolean, progress: Number })
const emit = defineEmits(['close', 'remove'])
const files = ref(false)
const fileConfirmation = ref(false)

watch(() => props.rows, () => {
  files.value = false
  fileConfirmation.value = false
})

function remove() {
  if (files.value && !fileConfirmation.value) {
    fileConfirmation.value = true
    return
  }
  emit('remove', { delete_files: files.value, confirm_files: fileConfirmation.value })
}
</script>

<template>
    <VDialog :model-value="Boolean(rows?.length)" :persistent="busy" max-width="520" scrollable
      @update:model-value="value => { if (!value) emit('close') }">
      <VCard :title="fileConfirmation ? '确认删除下载文件' : '移除 qB 任务'">
        <VCardText>
          <p class="mb-2">将移除 {{ rows?.length ?? 0 }} 条 qB 任务。</p>
          <ul class="ps-5 mb-3">
            <li v-for="row in rows" :key="row.id" class="mb-2 text-break">
              {{ row.title }}
              <VChip v-for="tag in row.tags" :key="tag" class="ms-1" size="small" variant="tonal">{{ tag }}</VChip>
              <VChip v-if="row.hr" class="ms-1" size="small" color="warning">H&amp;R</VChip>
              <div v-if="rows.length === 1 && row.gain != null" class="text-body-2">
                预计减少 {{ fmt(row.gain, 6) }} 时魔/小时
              </div>
            </li>
          </ul>
          <VAlert v-if="rows?.some(row => row.hr)" type="warning" variant="tonal" class="my-2">
            所选任务含 H&amp;R 种子，请留意站点保种要求。
          </VAlert>
          <VCheckbox v-if="!fileConfirmation" v-model="files" label="同时删除下载文件" :disabled="busy" hide-details />
          <p v-if="fileConfirmation">确认从 qB 下载器移除以上任务并删除下载文件？</p>
          <p v-else-if="!files" class="text-body-2">保留已下载的文件。</p>
          <p v-if="busy" class="text-body-2 mt-2" role="status">已处理 {{ progress }} / {{ rows?.length ?? 0 }} 条</p>
        </VCardText>
        <VCardActions>
          <VSpacer />
          <VBtn :disabled="busy" @click="emit('close')">取消</VBtn>
          <VBtn color="error" :loading="busy" :disabled="disabled" @click="remove">
            {{ fileConfirmation ? '确认删除任务和文件' : files ? '继续' : '仅移除任务' }}
          </VBtn>
        </VCardActions>
      </VCard>
    </VDialog>
</template>
