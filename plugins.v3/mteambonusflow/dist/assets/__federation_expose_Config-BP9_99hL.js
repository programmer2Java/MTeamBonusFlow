import { importShared } from './__federation_fn_import-JrT3xvdd.js';

const {resolveComponent:_resolveComponent,createVNode:_createVNode,withCtx:_withCtx,openBlock:_openBlock,createBlock:_createBlock,createCommentVNode:_createCommentVNode,toDisplayString:_toDisplayString,createTextVNode:_createTextVNode} = await importShared('vue');


const {ref,onMounted,watch} = await importShared('vue');


const _sfc_main = {
  __name: 'Config',
  props: { api: Object, initialConfig: Object },
  emits: ['save', 'close'],
  setup(__props, { emit: __emit }) {

const props = __props;
const emit = __emit;
const options = ref(null);
const form = ref({});
const error = ref('');
watch(() => [options.value, props.initialConfig], () => {
  form.value = { ...options.value?.defaults, ...props.initialConfig };
}, { immediate: true });
onMounted(async () => {
  try { options.value = await props.api.get('plugin/MTeamBonusFlow/options'); }
  catch { error.value = '读取站点和下载器失败，请重新打开配置。'; }
});
function save() {
  if (!form.value.site || !(form.value.budget > 0) || !Number.isInteger(+form.value.slots) ||
      form.value.slots < 1 || form.value.slots > 100 || (form.value.auto && !form.value.downloader) ||
      (form.value.manual_l && !(form.value.manual_l > 0))) {
    error.value = '请检查站点、预算、并发数和 L；自动下载还需指定下载器。';
    return
  }
  emit('save', { ...form.value });
}

return (_ctx, _cache) => {
  const _component_VSwitch = _resolveComponent("VSwitch");
  const _component_VSelect = _resolveComponent("VSelect");
  const _component_VTextField = _resolveComponent("VTextField");
  const _component_VCardText = _resolveComponent("VCardText");
  const _component_VAlert = _resolveComponent("VAlert");
  const _component_VBtn = _resolveComponent("VBtn");
  const _component_VCardActions = _resolveComponent("VCardActions");
  const _component_VCard = _resolveComponent("VCard");

  return (_openBlock(), _createBlock(_component_VCard, { title: "M-Team 刷魔配置" }, {
    default: _withCtx(() => [
      (options.value)
        ? (_openBlock(), _createBlock(_component_VCardText, { key: 0 }, {
            default: _withCtx(() => [
              _createVNode(_component_VSwitch, {
                modelValue: form.value.enabled,
                "onUpdate:modelValue": _cache[0] || (_cache[0] = $event => ((form.value.enabled) = $event)),
                label: "启用插件"
              }, null, 8, ["modelValue"]),
              _createVNode(_component_VSelect, {
                modelValue: form.value.site,
                "onUpdate:modelValue": _cache[1] || (_cache[1] = $event => ((form.value.site) = $event)),
                items: options.value.sites,
                label: "M-Team 站点"
              }, null, 8, ["modelValue", "items"]),
              _createVNode(_component_VSelect, {
                modelValue: form.value.downloader,
                "onUpdate:modelValue": _cache[2] || (_cache[2] = $event => ((form.value.downloader) = $event)),
                items: options.value.downloaders,
                label: "下载器（使用默认保存目录）",
                clearable: ""
              }, null, 8, ["modelValue", "items"]),
              _createVNode(_component_VTextField, {
                modelValue: form.value.budget,
                "onUpdate:modelValue": _cache[3] || (_cache[3] = $event => ((form.value.budget) = $event)),
                modelModifiers: { number: true },
                type: "number",
                min: "0.01",
                label: "插件做种体积预算（GiB）"
              }, null, 8, ["modelValue"]),
              _createVNode(_component_VTextField, {
                modelValue: form.value.slots,
                "onUpdate:modelValue": _cache[4] || (_cache[4] = $event => ((form.value.slots) = $event)),
                modelModifiers: { number: true },
                type: "number",
                min: "1",
                max: "100",
                label: "下载器并发上限"
              }, null, 8, ["modelValue"]),
              _createVNode(_component_VTextField, {
                modelValue: form.value.manual_l,
                "onUpdate:modelValue": _cache[5] || (_cache[5] = $event => ((form.value.manual_l) = $event)),
                type: "number",
                label: "备用公式参数 L（可留空）"
              }, null, 8, ["modelValue"]),
              _createVNode(_component_VSwitch, {
                modelValue: form.value.free_only,
                "onUpdate:modelValue": _cache[6] || (_cache[6] = $event => ((form.value.free_only) = $event)),
                label: "仅下载免费种"
              }, null, 8, ["modelValue"]),
              _createVNode(_component_VSwitch, {
                modelValue: form.value.allow_hr,
                "onUpdate:modelValue": _cache[7] || (_cache[7] = $event => ((form.value.allow_hr) = $event)),
                label: "允许 H&R 种子"
              }, null, 8, ["modelValue"]),
              _createVNode(_component_VSwitch, {
                modelValue: form.value.auto,
                "onUpdate:modelValue": _cache[8] || (_cache[8] = $event => ((form.value.auto) = $event)),
                label: "自动下载（每 5 分钟运行）"
              }, null, 8, ["modelValue"])
            ]),
            _: 1
          }))
        : _createCommentVNode("", true),
      (error.value)
        ? (_openBlock(), _createBlock(_component_VAlert, {
            key: 1,
            type: "warning"
          }, {
            default: _withCtx(() => [
              _createTextVNode(_toDisplayString(error.value), 1)
            ]),
            _: 1
          }))
        : _createCommentVNode("", true),
      _createVNode(_component_VCardActions, null, {
        default: _withCtx(() => [
          _createVNode(_component_VBtn, {
            onClick: _cache[9] || (_cache[9] = $event => (emit('close')))
          }, {
            default: _withCtx(() => [...(_cache[10] || (_cache[10] = [
              _createTextVNode("关闭", -1)
            ]))]),
            _: 1
          }),
          _createVNode(_component_VBtn, {
            color: "primary",
            disabled: !options.value,
            onClick: save
          }, {
            default: _withCtx(() => [...(_cache[11] || (_cache[11] = [
              _createTextVNode("保存", -1)
            ]))]),
            _: 1
          }, 8, ["disabled"])
        ]),
        _: 1
      })
    ]),
    _: 1
  }))
}
}

};

export { _sfc_main as default };
