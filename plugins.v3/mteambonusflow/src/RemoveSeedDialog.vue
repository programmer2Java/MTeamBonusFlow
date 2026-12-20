<script setup>
import { ref, watch } from 'vue'
import { formatNumber as fmt } from './rows'

const props = defineProps({ target: Object, busy: Boolean })
const emit = defineEmits(['close', 'remove'])
const files = ref(false)
const fileConfirmation = ref(false)

watch(() => props.target, () => {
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
    <VDialog :model-value="Boolean(target)" :persistent="busy" max-width="520"
      @update:model-value="value => { if (!value) emit('close') }">
      <VCard :title="fileConfirmation ? '确认删除下载文件' : '移除 qB 任务'">
        <VCardText>
          <p>{{ target?.title }}</p>
          <p v-if="target?.gain != null" class="text-body-2 mt-1">预计减少 {{ fmt(target.gain, 6) }} 时魔/小时</p>
          <VAlert v-if="target?.hr" type="warning" variant="tonal" class="my-2">
            此种子带有 H&amp;R，移除后请留意站点保种要求。
          </VAlert>
          <VCheckbox v-if="!fileConfirmation" v-model="files" label="同时删除下载文件" hide-details />
          <p v-if="fileConfirmation">确认从 qB 下载器移除该任务并删除下载文件？</p>
          <p v-else-if="!files" class="text-body-2">保留已下载的文件。</p>
        </VCardText>
        <VCardActions>
          <VSpacer />
          <VBtn :disabled="busy" @click="emit('close')">取消</VBtn>
          <VBtn color="error" :loading="busy" @click="remove">
            {{ fileConfirmation ? '确认删除任务和文件' : files ? '继续' : '仅移除任务' }}
          </VBtn>
        </VCardActions>
      </VCard>
    </VDialog>
</template>
