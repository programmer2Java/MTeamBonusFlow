import { importShared } from './__federation_fn_import-JrT3xvdd.js';

const _export_sfc = (sfc, props) => {
  const target = sfc.__vccOpts || sfc;
  for (const [key, val] of props) {
    target[key] = val;
  }
  return target;
};

const {createTextVNode:_createTextVNode,resolveComponent:_resolveComponent,withCtx:_withCtx,createVNode:_createVNode,openBlock:_openBlock,createBlock:_createBlock,createCommentVNode:_createCommentVNode,toDisplayString:_toDisplayString,createElementVNode:_createElementVNode,createElementBlock:_createElementBlock,withModifiers:_withModifiers} = await importShared('vue');


const _hoisted_1 = { class: "mtb-config__section" };
const _hoisted_2 = { class: "mtb-config__grid" };
const _hoisted_3 = { class: "mtb-config__section" };
const _hoisted_4 = { class: "mtb-config__grid" };
const _hoisted_5 = { class: "mtb-config__size" };
const _hoisted_6 = { class: "mtb-config__size" };
const _hoisted_7 = ["open"];
const _hoisted_8 = { class: "mtb-config__section" };
const _hoisted_9 = {
  key: 0,
  class: "mtb-config__grid"
};
const _hoisted_10 = { class: "mtb-config__grid" };
const _hoisted_11 = {
  key: 1,
  class: "mtb-config__schedule"
};

const {computed,onMounted,ref,watch} = await importShared('vue');


const apiBase = 'plugin/MTeamBonusFlow/';

const _sfc_main = {
  __name: 'Config',
  props: { api: Object, initialConfig: Object },
  emits: ['save', 'close', 'layout'],
  setup(__props, { emit: __emit }) {

const props = __props;
const emit = __emit;
const options = ref(null);
const form = ref({});
const errors = ref({});
const error = ref('');
const schedule = ref({});
const saving = ref(false);
const advanced = ref(false);
const loading = ref(false);
const sizeUnits = ['MiB', 'GiB', 'TiB'];
const unitBytes = { MiB: 1024 ** 2, GiB: 1024 ** 3, TiB: 1024 ** 4 };
const modes = [{ title: '每隔 N 分钟', value: 'interval' }, { title: 'Cron', value: 'cron' }];
const scheduleField = computed(() => form.value.schedule_mode === 'cron' ? 'cron' : 'interval_minutes');

let previewRequest = 0;

function message(err, fallback) {
  const detail = err?.response?.data?.detail;
  return typeof detail === 'string' ? detail : fallback
}

const nonNegative = value => value != null && value !== '' && Number.isFinite(Number(value)) && Number(value) >= 0;

watch(() => [options.value, props.initialConfig], () => {
  form.value = { ...options.value?.defaults, ...props.initialConfig };
  errors.value = {};
  advanced.value = Boolean(form.value.manual_l);
}, { immediate: true });

async function load() {
  loading.value = true;
  error.value = '';
  try { options.value = await props.api.get(apiBase + 'options'); }
  catch (err) { error.value = message(err, '读取站点和下载器失败。'); }
  finally { loading.value = false; }
}

function scheduleInput() {
  return {
    schedule_mode: form.value.schedule_mode,
    interval_minutes: form.value.schedule_mode === 'interval' ? form.value.interval_minutes || null : null,
    cron: form.value.cron || '',
  }
}

async function preview(payload = scheduleInput()) {
  const id = ++previewRequest;
  try {
    const next = await props.api.post(apiBase + 'schedule-preview', payload);
    if (id === previewRequest) schedule.value = next;
    return next
  } catch (err) {
    const next = { error: message(err, '暂时无法验证调度，请重试。') };
    if (id === previewRequest) schedule.value = next;
    return next
  }
}

watch(() => [form.value.schedule_mode, form.value.interval_minutes, form.value.cron], (_, __, onCleanup) => {
  if (!options.value) return
  schedule.value = {};
  previewRequest++;
  const timer = setTimeout(() => preview(), 350);
  onCleanup(() => clearTimeout(timer));
});

onMounted(() => {
  emit('layout', { maxWidth: '800px' });
  load();
});

async function save() {
  const draft = { ...form.value };
  const invalid = {};
  if (!draft.site) invalid.site = '请选择 M-Team 站点。';
  if (!(Number(draft.budget) > 0)) invalid.budget = '请输入大于 0 的体积预算。';
  if (!Number.isInteger(+draft.slots) || draft.slots < 1 || draft.slots > 100) invalid.slots = '请输入 1–100 的整数。';
  if (draft.auto && !draft.downloader) invalid.downloader = '开启自动下载需要选择下载器。';
  if (draft.auto_min_gain != null && draft.auto_min_gain !== '' && !nonNegative(draft.auto_min_gain)) {
    invalid.auto_min_gain = '请输入非负数，或留空。';
  }
  if (draft.prune_preview_enabled) {
    if (!nonNegative(draft.prune_min_gain)) invalid.prune_min_gain = '请输入非负数。';
    if (!nonNegative(draft.prune_after_days)) invalid.prune_after_days = '请输入非负数。';
  }
  if (draft.manual_l && !(Number(draft.manual_l) > 0)) invalid.manual_l = '请输入大于 0 的数值，或留空。';
  const { min_torrent_size: min, max_torrent_size: max, min_torrent_unit: minUnit, max_torrent_unit: maxUnit } = draft;
  const lower = min == null || min === '' ? null : Number(min) * unitBytes[minUnit];
  const upper = max == null || max === '' ? null : Number(max) * unitBytes[maxUnit];
  if (lower !== null && !(lower >= 1 && lower <= Number.MAX_SAFE_INTEGER)) invalid.min_torrent_size = '请输入有效的正数，或留空。';
  if (upper !== null && !(upper >= 1 && upper <= Number.MAX_SAFE_INTEGER)) invalid.max_torrent_size = '请输入有效的正数，或留空。';
  if (lower !== null && upper !== null && lower > upper) invalid.max_torrent_size = '最大体积须大于或等于最小体积。';
  const tags = (draft.qb_tags || '').split(/[,，]/).map(tag => tag.trim()).filter(Boolean);
  if (tags.length > 20 || tags.some(tag => tag.length > 64 || /^MTeamBonusFlow-/i.test(tag))) {
    invalid.qb_tags = '最多 20 个标签，每个最多 64 字符。MTeamBonusFlow- 为保留前缀。';
  }
  errors.value = invalid;
  if (invalid.manual_l) advanced.value = true;
  if (Object.keys(invalid).length) return
  saving.value = true;
  try {
    const next = await preview();
    if (!next.error) emit('save', draft);
  } finally { saving.value = false; }
}

const nextTime = computed(() => schedule.value.next_run?.replace('T', ' ').slice(0, 19));

return (_ctx, _cache) => {
  const _component_VCardTitle = _resolveComponent("VCardTitle");
  const _component_VProgressLinear = _resolveComponent("VProgressLinear");
  const _component_VBtn = _resolveComponent("VBtn");
  const _component_VAlert = _resolveComponent("VAlert");
  const _component_VSwitch = _resolveComponent("VSwitch");
  const _component_VSelect = _resolveComponent("VSelect");
  const _component_VTextField = _resolveComponent("VTextField");
  const _component_VForm = _resolveComponent("VForm");
  const _component_VCardText = _resolveComponent("VCardText");
  const _component_VCardActions = _resolveComponent("VCardActions");
  const _component_VCard = _resolveComponent("VCard");

  return (_openBlock(), _createBlock(_component_VCard, { class: "mtb-config" }, {
    default: _withCtx(() => [
      _createVNode(_component_VCardTitle, { class: "mtb-config__title" }, {
        default: _withCtx(() => [...(_cache[24] || (_cache[24] = [
          _createTextVNode("M-Team 刷魔配置", -1)
        ]))]),
        _: 1
      }),
      _createVNode(_component_VCardText, { class: "mtb-config__body" }, {
        default: _withCtx(() => [
          (loading.value)
            ? (_openBlock(), _createBlock(_component_VProgressLinear, {
                key: 0,
                indeterminate: ""
              }))
            : _createCommentVNode("", true),
          (error.value)
            ? (_openBlock(), _createBlock(_component_VAlert, {
                key: 1,
                type: "warning"
              }, {
                default: _withCtx(() => [
                  _createTextVNode(_toDisplayString(error.value) + " ", 1),
                  _createVNode(_component_VBtn, {
                    size: "small",
                    variant: "text",
                    onClick: load
                  }, {
                    default: _withCtx(() => [...(_cache[25] || (_cache[25] = [
                      _createTextVNode("重试", -1)
                    ]))]),
                    _: 1
                  })
                ]),
                _: 1
              }))
            : _createCommentVNode("", true),
          (options.value)
            ? (_openBlock(), _createBlock(_component_VForm, {
                key: 2,
                id: "mteam-bonus-config",
                disabled: saving.value,
                onSubmit: _withModifiers(save, ["prevent"])
              }, {
                default: _withCtx(() => [
                  _createElementVNode("section", _hoisted_1, [
                    _cache[26] || (_cache[26] = _createElementVNode("h3", null, "站点与下载器", -1)),
                    _createVNode(_component_VSwitch, {
                      modelValue: form.value.enabled,
                      "onUpdate:modelValue": _cache[0] || (_cache[0] = $event => ((form.value.enabled) = $event)),
                      color: "primary",
                      label: "启用插件",
                      "hide-details": ""
                    }, null, 8, ["modelValue"]),
                    _createElementVNode("div", _hoisted_2, [
                      _createVNode(_component_VSelect, {
                        modelValue: form.value.site,
                        "onUpdate:modelValue": _cache[1] || (_cache[1] = $event => ((form.value.site) = $event)),
                        items: options.value.sites,
                        label: "M-Team 站点",
                        variant: "outlined",
                        "error-messages": errors.value.site,
                        "hide-details": "auto"
                      }, null, 8, ["modelValue", "items", "error-messages"]),
                      _createVNode(_component_VSelect, {
                        modelValue: form.value.downloader,
                        "onUpdate:modelValue": _cache[2] || (_cache[2] = $event => ((form.value.downloader) = $event)),
                        items: options.value.downloaders,
                        label: "下载器",
                        variant: "outlined",
                        hint: "使用下载器的默认保存目录",
                        "persistent-hint": "",
                        "error-messages": errors.value.downloader,
                        clearable: ""
                      }, null, 8, ["modelValue", "items", "error-messages"])
                    ]),
                    _createVNode(_component_VTextField, {
                      modelValue: form.value.qb_tags,
                      "onUpdate:modelValue": _cache[3] || (_cache[3] = $event => ((form.value.qb_tags) = $event)),
                      label: "默认 qB 标签",
                      variant: "outlined",
                      hint: "多个标签用逗号分隔，手动添加时可以修改",
                      "persistent-hint": "",
                      "error-messages": errors.value.qb_tags
                    }, null, 8, ["modelValue", "error-messages"])
                  ]),
                  _createElementVNode("section", _hoisted_3, [
                    _cache[28] || (_cache[28] = _createElementVNode("h3", null, "筛选与资源限制", -1)),
                    _createElementVNode("div", _hoisted_4, [
                      _createVNode(_component_VTextField, {
                        modelValue: form.value.budget,
                        "onUpdate:modelValue": _cache[4] || (_cache[4] = $event => ((form.value.budget) = $event)),
                        modelModifiers: { number: true },
                        type: "number",
                        label: "插件做种体积预算（GiB）",
                        variant: "outlined",
                        "error-messages": errors.value.budget,
                        "hide-details": "auto"
                      }, null, 8, ["modelValue", "error-messages"]),
                      _createVNode(_component_VTextField, {
                        modelValue: form.value.slots,
                        "onUpdate:modelValue": _cache[5] || (_cache[5] = $event => ((form.value.slots) = $event)),
                        modelModifiers: { number: true },
                        type: "number",
                        label: "下载器并发上限",
                        variant: "outlined",
                        "error-messages": errors.value.slots,
                        "hide-details": "auto"
                      }, null, 8, ["modelValue", "error-messages"]),
                      _createElementVNode("div", _hoisted_5, [
                        _createVNode(_component_VTextField, {
                          modelValue: form.value.min_torrent_size,
                          "onUpdate:modelValue": _cache[6] || (_cache[6] = $event => ((form.value.min_torrent_size) = $event)),
                          type: "number",
                          label: "单种最小体积",
                          variant: "outlined",
                          placeholder: "不限",
                          "error-messages": errors.value.min_torrent_size,
                          "hide-details": "auto"
                        }, null, 8, ["modelValue", "error-messages"]),
                        _createVNode(_component_VSelect, {
                          modelValue: form.value.min_torrent_unit,
                          "onUpdate:modelValue": _cache[7] || (_cache[7] = $event => ((form.value.min_torrent_unit) = $event)),
                          items: sizeUnits,
                          "aria-label": "最小体积单位",
                          variant: "outlined",
                          "hide-details": ""
                        }, null, 8, ["modelValue"])
                      ]),
                      _createElementVNode("div", _hoisted_6, [
                        _createVNode(_component_VTextField, {
                          modelValue: form.value.max_torrent_size,
                          "onUpdate:modelValue": _cache[8] || (_cache[8] = $event => ((form.value.max_torrent_size) = $event)),
                          type: "number",
                          label: "单种最大体积",
                          variant: "outlined",
                          placeholder: "不限",
                          "error-messages": errors.value.max_torrent_size,
                          "hide-details": "auto"
                        }, null, 8, ["modelValue", "error-messages"]),
                        _createVNode(_component_VSelect, {
                          modelValue: form.value.max_torrent_unit,
                          "onUpdate:modelValue": _cache[9] || (_cache[9] = $event => ((form.value.max_torrent_unit) = $event)),
                          items: sizeUnits,
                          "aria-label": "最大体积单位",
                          variant: "outlined",
                          "hide-details": ""
                        }, null, 8, ["modelValue"])
                      ]),
                      _createVNode(_component_VSwitch, {
                        modelValue: form.value.free_only,
                        "onUpdate:modelValue": _cache[10] || (_cache[10] = $event => ((form.value.free_only) = $event)),
                        color: "primary",
                        label: "自动下载仅选免费种",
                        "hide-details": ""
                      }, null, 8, ["modelValue"]),
                      _createVNode(_component_VSwitch, {
                        modelValue: form.value.allow_hr,
                        "onUpdate:modelValue": _cache[11] || (_cache[11] = $event => ((form.value.allow_hr) = $event)),
                        color: "primary",
                        label: "允许 H&R 种子",
                        "hide-details": ""
                      }, null, 8, ["modelValue"])
                    ]),
                    _createElementVNode("details", {
                      open: advanced.value,
                      class: "mtb-config__advanced",
                      onToggle: _cache[13] || (_cache[13] = $event => (advanced.value = $event.target.open))
                    }, [
                      _cache[27] || (_cache[27] = _createElementVNode("summary", null, "高级设置", -1)),
                      _createVNode(_component_VTextField, {
                        modelValue: form.value.manual_l,
                        "onUpdate:modelValue": _cache[12] || (_cache[12] = $event => ((form.value.manual_l) = $event)),
                        type: "number",
                        label: "备用公式参数 L",
                        variant: "outlined",
                        hint: "留空时优先使用站点提供或可核实的参数",
                        "persistent-hint": "",
                        "error-messages": errors.value.manual_l
                      }, null, 8, ["modelValue", "error-messages"])
                    ], 40, _hoisted_7)
                  ]),
                  _createElementVNode("section", _hoisted_8, [
                    _cache[29] || (_cache[29] = _createElementVNode("h3", null, "自动化与调度", -1)),
                    _createVNode(_component_VSwitch, {
                      modelValue: form.value.auto,
                      "onUpdate:modelValue": _cache[14] || (_cache[14] = $event => ((form.value.auto) = $event)),
                      color: "primary",
                      label: "自动下载",
                      hint: "关闭时，定时任务仍同步时魔和候选",
                      "persistent-hint": ""
                    }, null, 8, ["modelValue"]),
                    _createVNode(_component_VTextField, {
                      modelValue: form.value.auto_min_gain,
                      "onUpdate:modelValue": _cache[15] || (_cache[15] = $event => ((form.value.auto_min_gain) = $event)),
                      modelModifiers: { number: true },
                      type: "number",
                      min: "0",
                      step: "any",
                      label: "自动入选最低新增时魔",
                      variant: "outlined",
                      "error-messages": errors.value.auto_min_gain,
                      hint: "单位为时魔/小时。留空或填 0 时不设门槛，手动添加不受影响。",
                      "persistent-hint": ""
                    }, null, 8, ["modelValue", "error-messages"]),
                    _createVNode(_component_VSwitch, {
                      modelValue: form.value.auto_verify,
                      "onUpdate:modelValue": _cache[16] || (_cache[16] = $event => ((form.value.auto_verify) = $event)),
                      color: "primary",
                      label: "自动核验 qB",
                      hint: "同步后分批匹配哈希，每个种子最多尝试 3 次",
                      "persistent-hint": ""
                    }, null, 8, ["modelValue"]),
                    _createVNode(_component_VSwitch, {
                      modelValue: form.value.prune_preview_enabled,
                      "onUpdate:modelValue": _cache[17] || (_cache[17] = $event => ((form.value.prune_preview_enabled) = $event)),
                      color: "primary",
                      label: "淘汰预览",
                      hint: "在当前做种标记符合条件的 qB 托管任务，仅预览并保留文件。默认关闭。",
                      "persistent-hint": ""
                    }, null, 8, ["modelValue"]),
                    (form.value.prune_preview_enabled)
                      ? (_openBlock(), _createElementBlock("div", _hoisted_9, [
                          _createVNode(_component_VTextField, {
                            modelValue: form.value.prune_min_gain,
                            "onUpdate:modelValue": _cache[18] || (_cache[18] = $event => ((form.value.prune_min_gain) = $event)),
                            modelModifiers: { number: true },
                            type: "number",
                            min: "0",
                            step: "any",
                            label: "低收益阈值（时魔/小时）",
                            variant: "outlined",
                            "error-messages": errors.value.prune_min_gain,
                            hint: "低于此值才标记，默认 0.01",
                            "persistent-hint": ""
                          }, null, 8, ["modelValue", "error-messages"]),
                          _createVNode(_component_VTextField, {
                            modelValue: form.value.prune_after_days,
                            "onUpdate:modelValue": _cache[19] || (_cache[19] = $event => ((form.value.prune_after_days) = $event)),
                            modelModifiers: { number: true },
                            type: "number",
                            min: "0",
                            step: "any",
                            label: "最短托管天数",
                            variant: "outlined",
                            "error-messages": errors.value.prune_after_days,
                            hint: "超过此天数才标记，默认 3 天",
                            "persistent-hint": ""
                          }, null, 8, ["modelValue", "error-messages"])
                        ]))
                      : _createCommentVNode("", true),
                    _createElementVNode("div", _hoisted_10, [
                      _createVNode(_component_VSelect, {
                        modelValue: form.value.schedule_mode,
                        "onUpdate:modelValue": _cache[20] || (_cache[20] = $event => ((form.value.schedule_mode) = $event)),
                        items: modes,
                        label: "运行方式",
                        variant: "outlined",
                        "hide-details": ""
                      }, null, 8, ["modelValue"]),
                      (scheduleField.value === 'cron')
                        ? (_openBlock(), _createBlock(_component_VTextField, {
                            key: 0,
                            modelValue: form.value.cron,
                            "onUpdate:modelValue": _cache[21] || (_cache[21] = $event => ((form.value.cron) = $event)),
                            label: "Cron 表达式",
                            variant: "outlined",
                            placeholder: "0 9 * * mon-fri",
                            hint: "分钟 小时 日 月 星期，星期可用 mon–sun",
                            "persistent-hint": "",
                            "error-messages": schedule.value.error
                          }, null, 8, ["modelValue", "error-messages"]))
                        : (_openBlock(), _createBlock(_component_VTextField, {
                            key: 1,
                            modelValue: form.value.interval_minutes,
                            "onUpdate:modelValue": _cache[22] || (_cache[22] = $event => ((form.value.interval_minutes) = $event)),
                            type: "number",
                            label: "运行间隔（分钟）",
                            variant: "outlined",
                            "error-messages": schedule.value.error,
                            "hide-details": "auto"
                          }, null, 8, ["modelValue", "error-messages"]))
                    ]),
                    (nextTime.value)
                      ? (_openBlock(), _createElementBlock("p", _hoisted_11, _toDisplayString(form.value.enabled ? '预计下次运行' : '启用后的运行预览') + " " + _toDisplayString(nextTime.value) + " · " + _toDisplayString(schedule.value.timezone), 1))
                      : _createCommentVNode("", true)
                  ])
                ]),
                _: 1
              }, 8, ["disabled"]))
            : _createCommentVNode("", true)
        ]),
        _: 1
      }),
      _createVNode(_component_VCardActions, { class: "mtb-config__actions" }, {
        default: _withCtx(() => [
          _createVNode(_component_VBtn, {
            disabled: saving.value,
            onClick: _cache[23] || (_cache[23] = $event => (emit('close')))
          }, {
            default: _withCtx(() => [...(_cache[30] || (_cache[30] = [
              _createTextVNode("取消", -1)
            ]))]),
            _: 1
          }, 8, ["disabled"]),
          _createVNode(_component_VBtn, {
            variant: "flat",
            color: "primary",
            type: "submit",
            form: "mteam-bonus-config",
            disabled: !options.value,
            loading: saving.value
          }, {
            default: _withCtx(() => [...(_cache[31] || (_cache[31] = [
              _createTextVNode("保存", -1)
            ]))]),
            _: 1
          }, 8, ["disabled", "loading"])
        ]),
        _: 1
      })
    ]),
    _: 1
  }))
}
}

};
const Config = /*#__PURE__*/_export_sfc(_sfc_main, [['__scopeId',"data-v-3065dfb4"]]);

export { Config as default };
