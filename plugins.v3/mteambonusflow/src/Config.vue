<script setup>
import { ref, onMounted, watch } from 'vue'
const props = defineProps({ api: Object, initialConfig: Object })
const emit = defineEmits(['save', 'close'])
const options = ref(null)
const form = ref({})
const error = ref('')
watch(() => [options.value, props.initialConfig], () => {
  form.value = { ...options.value?.defaults, ...props.initialConfig }
}, { immediate: true })
onMounted(async () => {
  try { options.value = await props.api.get('plugin/MTeamBonusFlow/options') }
  catch { error.value = '读取站点和下载器失败，请重新打开配置。' }
})
function save() {
  if (!form.value.site || !(form.value.budget > 0) || !Number.isInteger(+form.value.slots) ||
      form.value.slots < 1 || form.value.slots > 100 || (form.value.auto && !form.value.downloader) ||
      (form.value.manual_l && !(form.value.manual_l > 0))) {
    error.value = '请检查站点、预算、并发数和 L；自动下载还需指定下载器。'
    return
  }
  emit('save', { ...form.value })
}
</script>
<template>
  <VCard title="M-Team 刷魔配置">
    <VCardText v-if="options">
      <VSwitch v-model="form.enabled" label="启用插件" />
      <VSelect v-model="form.site" :items="options.sites" label="M-Team 站点" />
      <VSelect v-model="form.downloader" :items="options.downloaders" label="下载器（使用默认保存目录）" clearable />
      <VTextField v-model.number="form.budget" type="number" min="0.01" label="插件做种体积预算（GiB）" />
      <VTextField v-model.number="form.slots" type="number" min="1" max="100" label="下载器并发上限" />
      <VTextField v-model="form.manual_l" type="number" label="备用公式参数 L（可留空）" />
      <VSwitch v-model="form.free_only" label="仅下载免费种" />
      <VSwitch v-model="form.allow_hr" label="允许 H&amp;R 种子" />
      <VSwitch v-model="form.auto" label="自动下载（每 5 分钟运行）" />
    </VCardText>
    <VAlert v-if="error" type="warning">{{ error }}</VAlert>
    <VCardActions><VBtn @click="emit('close')">关闭</VBtn><VBtn color="primary" :disabled="!options" @click="save">保存</VBtn></VCardActions>
  </VCard>
</template>
