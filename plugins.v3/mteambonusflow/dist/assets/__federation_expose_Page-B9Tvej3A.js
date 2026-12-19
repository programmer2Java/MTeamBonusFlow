import { importShared } from './__federation_fn_import-JrT3xvdd.js';

const collator = new Intl.Collator('zh-CN', { numeric: true, sensitivity: 'base' });

const formatNumber = (value, digits = 3) => value == null ? '—' :
  Number(value).toLocaleString('zh-CN', { maximumFractionDigits: digits });

function sortedRows(rows, key, descending) {
  return [...rows].sort((a, b) => {
    const left = a[key];
    const right = b[key];
    if (left == null || right == null) return Number(left == null) - Number(right == null)
    const order = typeof left === 'number' && typeof right === 'number' ?
      left - right : collator.compare(left, right);
    return (descending ? -order : order) || collator.compare(a.id ?? a.hash, b.id ?? b.hash)
  })
}

function groupedRows(rows, keysOf) {
  const groups = new Map();
  for (const row of rows) {
    for (const group of keysOf(row)) {
      if (!groups.has(group)) groups.set(group, []);
      groups.get(group).push({ ...row, group });
    }
  }
  return [...groups.values()].flat()
}

function apiMessage(error, fallback) {
  const detail = error?.response?.data?.detail;
  return typeof detail === 'string' ? detail : (error?.message || fallback)
}

const {resolveComponent:_resolveComponent$1,createVNode:_createVNode$1,toDisplayString:_toDisplayString$1,createTextVNode:_createTextVNode$1,withCtx:_withCtx$1,createElementVNode:_createElementVNode$1,openBlock:_openBlock$1,createBlock:_createBlock$1,createCommentVNode:_createCommentVNode$1,renderList:_renderList$1,Fragment:_Fragment$1,createElementBlock:_createElementBlock$1,unref:_unref$1} = await importShared('vue');


const _hoisted_1$1 = { class: "py-4" };
const _hoisted_2$1 = { class: "d-flex flex-wrap align-center ga-3" };
const _hoisted_3$1 = { key: 0 };
const _hoisted_4$1 = {
  colspan: "7",
  scope: "rowgroup"
};
const _hoisted_5$1 = { key: 0 };
const _hoisted_6$1 = {
  key: 2,
  class: "py-3"
};
const _hoisted_7$1 = { key: 2 };
const _hoisted_8$1 = {
  key: 3,
  class: "text-body-2"
};

const {computed: computed$1,onMounted: onMounted$1,ref: ref$1,watch: watch$1} = await importShared('vue');

const apiBase = 'plugin/MTeamBonusFlow/';


const _sfc_main$1 = {
  __name: 'QBTasks',
  props: { api: Object },
  emits: ['changed'],
  setup(__props, { emit: __emit }) {

const props = __props;
const emit = __emit;
const data = ref$1({ rows: [] });
const error = ref$1('');
const notice = ref$1('');
const loading = ref$1(false);
const deleting = ref$1(false);
const confirm = ref$1(null);
const files = ref$1(false);
const fileConfirmation = ref$1(false);
const search = ref$1('');
const label = ref$1(null);
const group = ref$1('none');
const sort = ref$1('title');
const descending = ref$1(false);
const page = ref$1(1);
const states = { downloading: '下载中', uploading: '做种中', stalledUP: '做种中',
  stalledDL: '等待下载', pausedUP: '已暂停', pausedDL: '已暂停', stoppedUP: '已停止',
  stoppedDL: '已停止', moving: '移动中', error: '错误' };
const groupOptions = [{ title: '不分组', value: 'none' }, { title: '按标签', value: 'tags' },
  { title: '按分类', value: 'category' }, { title: '按状态', value: 'state' }];
const sortOptions = [{ title: '名称', value: 'title' }, { title: '体积', value: 'size' },
  { title: '进度', value: 'progress' }, { title: '状态', value: 'state' },
  { title: '分类', value: 'category' }, { title: '标签', value: 'tagText' }];
const labels = computed$1(() => [...new Set(data.value.rows.flatMap(row => row.tags))].sort());
const rows = computed$1(() => {
  const text = (search.value || '').trim().toLocaleLowerCase();
  const matched = data.value.rows.filter(row => (!label.value || row.tags.includes(label.value)) &&
    row.title.toLocaleLowerCase().includes(text)).map(row => ({ ...row, tagText: row.tags.join(', ') }));
  const sorted = sortedRows(matched, sort.value, descending.value);
  if (group.value === 'none') return sorted
  return groupedRows(sorted, row => {
    if (group.value === 'tags') return row.tags.length ? row.tags : ['无标签']
    if (group.value === 'category') return [row.category || '无分类']
    return [states[row.state] || row.state || '未知状态']
  })
});
const pages = computed$1(() => Math.max(1, Math.ceil(rows.value.length / 25)));
const displayed = computed$1(() => rows.value.slice((page.value - 1) * 25, page.value * 25));
watch$1([search, label, group, sort, descending], () => { page.value = 1; });
watch$1(pages, value => { page.value = Math.min(page.value, value); });
async function load() {
  if (loading.value) return
  loading.value = true;
  try {
    data.value = await props.api.get(apiBase + 'qb-torrents');
    error.value = data.value.error || '';
  } catch (err) { error.value = apiMessage(err, '读取 qB 任务失败。'); }
  finally { loading.value = false; }
}
onMounted$1(load);

function open(row) {
  confirm.value = { ...row, revision: data.value.revision };
  files.value = false;
  fileConfirmation.value = false;
}

async function remove() {
  if (!confirm.value || deleting.value) return
  if (files.value && !fileConfirmation.value) {
    fileConfirmation.value = true;
    return
  }
  deleting.value = true;
  error.value = '';
  notice.value = '';
  const target = confirm.value;
  try {
    const result = await props.api.post(apiBase + 'qb-torrents/remove', {
      revision: target.revision, torrent_hash: target.hash,
      delete_files: files.value, confirm_files: fileConfirmation.value,
    });
    notice.value = result.message || `已移除「${target.title}」`;
    confirm.value = null;
    await load();
    emit('changed');
  } catch (err) {
    error.value = apiMessage(err, '移除请求失败，请刷新确认任务状态。');
    confirm.value = null;
    await loadAfterError();
  } finally { deleting.value = false; }
}

async function loadAfterError() {
  const previous = error.value;
  await load();
  error.value = previous;
}

return (_ctx, _cache) => {
  const _component_VTextField = _resolveComponent$1("VTextField");
  const _component_VSelect = _resolveComponent$1("VSelect");
  const _component_VBtn = _resolveComponent$1("VBtn");
  const _component_VAlert = _resolveComponent$1("VAlert");
  const _component_VChip = _resolveComponent$1("VChip");
  const _component_VTable = _resolveComponent$1("VTable");
  const _component_VPagination = _resolveComponent$1("VPagination");
  const _component_VCheckbox = _resolveComponent$1("VCheckbox");
  const _component_VCardText = _resolveComponent$1("VCardText");
  const _component_VSpacer = _resolveComponent$1("VSpacer");
  const _component_VCardActions = _resolveComponent$1("VCardActions");
  const _component_VCard = _resolveComponent$1("VCard");
  const _component_VDialog = _resolveComponent$1("VDialog");

  return (_openBlock$1(), _createElementBlock$1("div", _hoisted_1$1, [
    _createElementVNode$1("div", _hoisted_2$1, [
      _createVNode$1(_component_VTextField, {
        modelValue: search.value,
        "onUpdate:modelValue": _cache[0] || (_cache[0] = $event => ((search).value = $event)),
        label: "搜索 qB 任务",
        density: "comfortable",
        clearable: "",
        "onClick:clear": _cache[1] || (_cache[1] = $event => (search.value = '')),
        "hide-details": ""
      }, null, 8, ["modelValue"]),
      _createVNode$1(_component_VSelect, {
        modelValue: label.value,
        "onUpdate:modelValue": _cache[2] || (_cache[2] = $event => ((label).value = $event)),
        items: labels.value,
        label: "标签",
        density: "comfortable",
        clearable: "",
        "hide-details": ""
      }, null, 8, ["modelValue", "items"]),
      _createVNode$1(_component_VSelect, {
        modelValue: group.value,
        "onUpdate:modelValue": _cache[3] || (_cache[3] = $event => ((group).value = $event)),
        items: groupOptions,
        label: "分组",
        density: "comfortable",
        "hide-details": ""
      }, null, 8, ["modelValue"]),
      _createVNode$1(_component_VSelect, {
        modelValue: sort.value,
        "onUpdate:modelValue": _cache[4] || (_cache[4] = $event => ((sort).value = $event)),
        items: sortOptions,
        label: "排序",
        density: "comfortable",
        "hide-details": ""
      }, null, 8, ["modelValue"]),
      _createVNode$1(_component_VBtn, {
        variant: "text",
        onClick: _cache[5] || (_cache[5] = $event => (descending.value = !descending.value))
      }, {
        default: _withCtx$1(() => [
          _createTextVNode$1(_toDisplayString$1(descending.value ? '降序' : '升序'), 1)
        ]),
        _: 1
      }),
      _createVNode$1(_component_VBtn, {
        variant: "outlined",
        loading: loading.value,
        onClick: load
      }, {
        default: _withCtx$1(() => [...(_cache[10] || (_cache[10] = [
          _createTextVNode$1("刷新 qB 任务", -1)
        ]))]),
        _: 1
      }, 8, ["loading"])
    ]),
    (error.value)
      ? (_openBlock$1(), _createBlock$1(_component_VAlert, {
          key: 0,
          class: "my-3",
          type: "warning"
        }, {
          default: _withCtx$1(() => [
            _createTextVNode$1(_toDisplayString$1(error.value), 1)
          ]),
          _: 1
        }))
      : _createCommentVNode$1("", true),
    (notice.value)
      ? (_openBlock$1(), _createBlock$1(_component_VAlert, {
          key: 1,
          class: "my-3",
          type: "info"
        }, {
          default: _withCtx$1(() => [
            _createTextVNode$1(_toDisplayString$1(notice.value), 1)
          ]),
          _: 1
        }))
      : _createCommentVNode$1("", true),
    _createVNode$1(_component_VTable, {
      class: "mt-3",
      density: "comfortable"
    }, {
      default: _withCtx$1(() => [
        _cache[12] || (_cache[12] = _createElementVNode$1("thead", null, [
          _createElementVNode$1("tr", null, [
            _createElementVNode$1("th", null, "种子"),
            _createElementVNode$1("th", null, "标签"),
            _createElementVNode$1("th", null, "分类"),
            _createElementVNode$1("th", null, "状态"),
            _createElementVNode$1("th", null, "体积"),
            _createElementVNode$1("th", null, "进度"),
            _createElementVNode$1("th", null, "操作")
          ])
        ], -1)),
        _createElementVNode$1("tbody", null, [
          (_openBlock$1(true), _createElementBlock$1(_Fragment$1, null, _renderList$1(displayed.value, (row, index) => {
            return (_openBlock$1(), _createElementBlock$1(_Fragment$1, {
              key: row.hash + '/' + (row.group || '')
            }, [
              (row.group && row.group !== displayed.value[index - 1]?.group)
                ? (_openBlock$1(), _createElementBlock$1("tr", _hoisted_3$1, [
                    _createElementVNode$1("th", _hoisted_4$1, _toDisplayString$1(row.group), 1)
                  ]))
                : _createCommentVNode$1("", true),
              _createElementVNode$1("tr", null, [
                _createElementVNode$1("td", null, _toDisplayString$1(row.title), 1),
                _createElementVNode$1("td", null, [
                  (_openBlock$1(true), _createElementBlock$1(_Fragment$1, null, _renderList$1(row.tags, (tag) => {
                    return (_openBlock$1(), _createBlock$1(_component_VChip, {
                      key: tag,
                      class: "ma-1",
                      size: "small"
                    }, {
                      default: _withCtx$1(() => [
                        _createTextVNode$1(_toDisplayString$1(tag), 1)
                      ]),
                      _: 2
                    }, 1024))
                  }), 128)),
                  (!row.tags.length)
                    ? (_openBlock$1(), _createElementBlock$1("span", _hoisted_5$1, "—"))
                    : _createCommentVNode$1("", true)
                ]),
                _createElementVNode$1("td", null, _toDisplayString$1(row.category || '—'), 1),
                _createElementVNode$1("td", null, _toDisplayString$1(states[row.state] || row.state), 1),
                _createElementVNode$1("td", null, _toDisplayString$1(_unref$1(formatNumber)(row.size / 1073741824, 2)) + " GiB", 1),
                _createElementVNode$1("td", null, _toDisplayString$1(_unref$1(formatNumber)(row.progress * 100, 1)) + "%", 1),
                _createElementVNode$1("td", null, [
                  (row.deletable)
                    ? (_openBlock$1(), _createBlock$1(_component_VBtn, {
                        key: 0,
                        color: "error",
                        variant: "text",
                        size: "small",
                        onClick: $event => (open(row))
                      }, {
                        default: _withCtx$1(() => [...(_cache[11] || (_cache[11] = [
                          _createTextVNode$1("移除", -1)
                        ]))]),
                        _: 1
                      }, 8, ["onClick"]))
                    : _createCommentVNode$1("", true)
                ])
              ])
            ], 64))
          }), 128))
        ])
      ]),
      _: 1
    }),
    (!loading.value && !error.value && !displayed.value.length)
      ? (_openBlock$1(), _createElementBlock$1("p", _hoisted_6$1, "没有符合条件的任务"))
      : _createCommentVNode$1("", true),
    (pages.value > 1)
      ? (_openBlock$1(), _createBlock$1(_component_VPagination, {
          key: 3,
          modelValue: page.value,
          "onUpdate:modelValue": _cache[6] || (_cache[6] = $event => ((page).value = $event)),
          length: pages.value
        }, null, 8, ["modelValue", "length"]))
      : _createCommentVNode$1("", true),
    _createVNode$1(_component_VDialog, {
      "model-value": Boolean(confirm.value),
      persistent: deleting.value,
      "max-width": "520",
      "onUpdate:modelValue": _cache[9] || (_cache[9] = value => { if (!value) confirm.value = null; })
    }, {
      default: _withCtx$1(() => [
        _createVNode$1(_component_VCard, {
          title: fileConfirmation.value ? '确认删除下载文件' : '移除 qB 任务'
        }, {
          default: _withCtx$1(() => [
            _createVNode$1(_component_VCardText, null, {
              default: _withCtx$1(() => [
                _createElementVNode$1("p", null, _toDisplayString$1(confirm.value?.title), 1),
                (confirm.value?.hr)
                  ? (_openBlock$1(), _createBlock$1(_component_VAlert, {
                      key: 0,
                      type: "warning",
                      variant: "tonal",
                      class: "my-2"
                    }, {
                      default: _withCtx$1(() => [...(_cache[13] || (_cache[13] = [
                        _createTextVNode$1(" 此种子带有 H&R，移除后请留意站点保种要求。 ", -1)
                      ]))]),
                      _: 1
                    }))
                  : _createCommentVNode$1("", true),
                (!fileConfirmation.value)
                  ? (_openBlock$1(), _createBlock$1(_component_VCheckbox, {
                      key: 1,
                      modelValue: files.value,
                      "onUpdate:modelValue": _cache[7] || (_cache[7] = $event => ((files).value = $event)),
                      label: "同时删除下载文件",
                      "hide-details": ""
                    }, null, 8, ["modelValue"]))
                  : _createCommentVNode$1("", true),
                (fileConfirmation.value)
                  ? (_openBlock$1(), _createElementBlock$1("p", _hoisted_7$1, "确认从 qB 下载器移除该任务并删除下载文件？"))
                  : (!files.value)
                    ? (_openBlock$1(), _createElementBlock$1("p", _hoisted_8$1, "保留已下载的文件。"))
                    : _createCommentVNode$1("", true)
              ]),
              _: 1
            }),
            _createVNode$1(_component_VCardActions, null, {
              default: _withCtx$1(() => [
                _createVNode$1(_component_VSpacer),
                _createVNode$1(_component_VBtn, {
                  disabled: deleting.value,
                  onClick: _cache[8] || (_cache[8] = $event => (confirm.value = null))
                }, {
                  default: _withCtx$1(() => [...(_cache[14] || (_cache[14] = [
                    _createTextVNode$1("取消", -1)
                  ]))]),
                  _: 1
                }, 8, ["disabled"]),
                _createVNode$1(_component_VBtn, {
                  color: "error",
                  loading: deleting.value,
                  onClick: remove
                }, {
                  default: _withCtx$1(() => [
                    _createTextVNode$1(_toDisplayString$1(fileConfirmation.value ? '确认删除任务和文件' : files.value ? '继续' : '仅移除任务'), 1)
                  ]),
                  _: 1
                }, 8, ["loading"])
              ]),
              _: 1
            })
          ]),
          _: 1
        }, 8, ["title"])
      ]),
      _: 1
    }, 8, ["model-value", "persistent"])
  ]))
}
}

};

const {createElementVNode:_createElementVNode,unref:_unref,toDisplayString:_toDisplayString,createTextVNode:_createTextVNode,resolveComponent:_resolveComponent,withCtx:_withCtx,createVNode:_createVNode,openBlock:_openBlock,createBlock:_createBlock,createCommentVNode:_createCommentVNode,createElementBlock:_createElementBlock,renderList:_renderList,Fragment:_Fragment} = await importShared('vue');


const _hoisted_1 = { class: "d-flex flex-wrap align-center ga-5 mb-4" };
const _hoisted_2 = { class: "text-h5" };
const _hoisted_3 = { class: "text-h5" };
const _hoisted_4 = {
  key: 1,
  class: "mb-3"
};
const _hoisted_5 = {
  key: 2,
  class: "mb-3"
};
const _hoisted_6 = { key: 0 };
const _hoisted_7 = { class: "d-flex flex-wrap align-center ga-3 my-4" };
const _hoisted_8 = { class: "d-flex flex-wrap align-center ga-3 mb-3" };
const _hoisted_9 = { key: 0 };
const _hoisted_10 = {
  key: 0,
  class: "mb-2"
};
const _hoisted_11 = {
  key: 1,
  class: "text-body-2 mb-2"
};
const _hoisted_12 = {
  key: 1,
  class: "my-2"
};
const _hoisted_13 = { key: 0 };
const _hoisted_14 = { key: 1 };
const _hoisted_15 = { key: 2 };
const _hoisted_16 = { key: 0 };
const _hoisted_17 = ["colspan"];
const _hoisted_18 = { key: 0 };
const _hoisted_19 = { key: 1 };
const _hoisted_20 = { key: 2 };
const _hoisted_21 = {
  key: 2,
  class: "my-3"
};

const {ref,computed,onMounted,onUnmounted,watch} = await importShared('vue');

const base = 'plugin/MTeamBonusFlow/';

const _sfc_main = {
  __name: 'Page',
  props: { api: Object },
  setup(__props) {

const props = __props;
const view = ref({});
const error = ref('');
const tab = ref('seeds');
const page = ref(1);
const loading = ref(false);
const syncing = ref(false);
const adding = ref(false);
const results = ref([]);
const search = ref('');
const sort = ref('density');
const descending = ref(true);
const group = ref(false);
const checked = ref([]);
const tabs = { seeds: '当前做种', candidates: '候选种子', pending: '等待站点确认', qb: 'qB 任务' };
const sorting = [{ title: '每 GiB 时魔', value: 'density' }, { title: '时魔 / 小时', value: 'gain' },
  { title: '名称', value: 'title' }, { title: '体积', value: 'size' },
  { title: '种龄', value: 'age' }, { title: '做种人数', value: 'seeders' }];
const displayedResults = computed(() => results.value.length ? results.value : view.value.last_results || []);
const resultsText = { added: '已添加', skipped: '已跳过', failed: '待核对或失败' };
let timer;

const candidateTab = computed(() => tab.value === 'candidates');
const ready = computed(() => Boolean(view.value.enabled && view.value.revision && view.value.downloader && !view.value.busy));
const ranked = computed(() => new Set((view.value.ranked || []).map(r => r.id)));
const rows = computed(() => {
  const text = (search.value || '').trim().toLocaleLowerCase();
  const at = new Date(view.value.synced || 0).getTime() / 1000;
  const data = (view.value[tab.value] || []).filter(r => r.title.toLocaleLowerCase().includes(text))
    .map(r => ({ ...r, age: r.created == null ? null : Math.max(0, at - r.created) / 604800 }));
  const sorted = sortedRows(data, sort.value, descending.value);
  if (!candidateTab.value || !group.value) return sorted
  return groupedRows(sorted, r => [r.source === 'older' ? '轮换老种' : '近期种子'])
});
const pages = computed(() => Math.max(1, Math.ceil(rows.value.length / 25)));
const visible = computed(() => rows.value.slice((page.value - 1) * 25, page.value * 25));
const allVisibleChecked = computed(() => visible.value.length && visible.value.every(r => checked.value.includes(r.id)));
const columns = computed(() => candidateTab.value ? 8 : tab.value === 'pending' ? 7 : 6);
const diagnostics = computed(() => Object.entries(view.value.rejected || {}).map(([reason, n]) => `${reason} ${n}`).join(' · '));
const timeText = timestamp => timestamp ? new Date(timestamp).toLocaleString() : '尚未同步';
watch([tab, search, sort, descending, group], () => { page.value = 1; });
watch(pages, count => { page.value = Math.min(page.value, count); });
watch(() => view.value.revision, () => { checked.value = []; });

function checkPage(selected) {
  const ids = new Set(visible.value.map(r => r.id));
  checked.value = selected ? [...new Set([...checked.value, ...ids])] : checked.value.filter(id => !ids.has(id));
}

async function load(manual = false, refreshResult = false) {
  if (syncing.value || (!manual && loading.value && !refreshResult)) return
  syncing.value = manual;
  loading.value = true;
  try {
    view.value = manual ? await props.api.post(base + 'refresh', {}) : await props.api.get(base + 'status');
    error.value = '';
  } catch (err) { error.value = apiMessage(err, '读取插件状态失败，请重试。'); }
  finally {
    loading.value = false;
    syncing.value = false;
  }
}

async function add(ids) {
  if (!ready.value || adding.value || syncing.value || !ids.length) return
  adding.value = true;
  results.value = [];
  try {
    const payload = await props.api.post(base + 'candidates/add', { revision: view.value.revision, ids });
    results.value = payload.results;
    checked.value = [];
    await load(false, true);
  } catch (err) {
    const message = apiMessage(err, '提交候选失败。');
    await load(false, true);
    error.value = message;
  } finally { adding.value = false; }
}

onMounted(() => { load(); timer = setInterval(() => { if (!adding.value) load(); }, 30000); });
onUnmounted(() => clearInterval(timer));

return (_ctx, _cache) => {
  const _component_VBtn = _resolveComponent("VBtn");
  const _component_VAlert = _resolveComponent("VAlert");
  const _component_VTab = _resolveComponent("VTab");
  const _component_VTabs = _resolveComponent("VTabs");
  const _component_VTextField = _resolveComponent("VTextField");
  const _component_VSelect = _resolveComponent("VSelect");
  const _component_VCheckbox = _resolveComponent("VCheckbox");
  const _component_VChip = _resolveComponent("VChip");
  const _component_VTable = _resolveComponent("VTable");
  const _component_VPagination = _resolveComponent("VPagination");
  const _component_VCardText = _resolveComponent("VCardText");
  const _component_VCard = _resolveComponent("VCard");

  return (_openBlock(), _createBlock(_component_VCard, { title: "M-Team 刷魔" }, {
    default: _withCtx(() => [
      _createVNode(_component_VCardText, null, {
        default: _withCtx(() => [
          _createElementVNode("div", _hoisted_1, [
            _createElementVNode("div", null, [
              _cache[10] || (_cache[10] = _createElementVNode("small", null, "官方时魔 / 小时", -1)),
              _createElementVNode("div", _hoisted_2, _toDisplayString(_unref(formatNumber)(view.value.hourly)), 1)
            ]),
            _createElementVNode("div", null, [
              _cache[11] || (_cache[11] = _createElementVNode("small", null, "魔力余额", -1)),
              _createElementVNode("div", _hoisted_3, _toDisplayString(_unref(formatNumber)(view.value.balance)), 1)
            ]),
            _createElementVNode("div", null, [
              _cache[12] || (_cache[12] = _createElementVNode("small", null, "上次同步", -1)),
              _createElementVNode("div", null, _toDisplayString(timeText(view.value.synced)), 1)
            ]),
            _createVNode(_component_VBtn, {
              color: "primary",
              loading: syncing.value || view.value.busy,
              disabled: !view.value.enabled || adding.value,
              onClick: _cache[0] || (_cache[0] = $event => (load(true)))
            }, {
              default: _withCtx(() => [...(_cache[13] || (_cache[13] = [
                _createTextVNode("立即同步并预览", -1)
              ]))]),
              _: 1
            }, 8, ["loading", "disabled"])
          ]),
          (error.value || view.value.error || view.value.schedule_error)
            ? (_openBlock(), _createBlock(_component_VAlert, {
                key: 0,
                type: "warning",
                class: "mb-3"
              }, {
                default: _withCtx(() => [
                  _createTextVNode(_toDisplayString(error.value || view.value.error || view.value.schedule_error), 1)
                ]),
                _: 1
              }))
            : _createCommentVNode("", true),
          (view.value.enabled === false)
            ? (_openBlock(), _createElementBlock("p", _hoisted_4, "在插件配置中选择 M-Team 站点并启用同步。"))
            : _createCommentVNode("", true),
          (view.value.enabled)
            ? (_openBlock(), _createElementBlock("p", _hoisted_5, [
                _createTextVNode(_toDisplayString(view.value.auto ? '定时自动下载已开启' : '手动添加模式') + " · 公式 L " + _toDisplayString(_unref(formatNumber)(view.value.scale)) + " " + _toDisplayString(view.value.scale_source) + " ", 1),
                (view.value.next_run)
                  ? (_openBlock(), _createElementBlock("span", _hoisted_6, " · 下次运行 " + _toDisplayString(view.value.next_run.replace('T', ' ').slice(0, 19)) + "（" + _toDisplayString(view.value.timezone) + "）", 1))
                  : _createCommentVNode("", true)
              ]))
            : _createCommentVNode("", true),
          _createVNode(_component_VTabs, {
            modelValue: tab.value,
            "onUpdate:modelValue": _cache[1] || (_cache[1] = $event => ((tab).value = $event)),
            "show-arrows": ""
          }, {
            default: _withCtx(() => [
              (_openBlock(), _createElementBlock(_Fragment, null, _renderList(tabs, (name, key) => {
                return _createVNode(_component_VTab, {
                  key: key,
                  value: key
                }, {
                  default: _withCtx(() => [
                    _createTextVNode(_toDisplayString(name) + _toDisplayString(key === 'qb' ? '' : `（${view.value[key]?.length ?? 0}）`), 1)
                  ]),
                  _: 2
                }, 1032, ["value"])
              }), 64))
            ]),
            _: 1
          }, 8, ["modelValue"]),
          (tab.value === 'qb')
            ? (_openBlock(), _createBlock(_sfc_main$1, {
                key: 3,
                api: __props.api,
                onChanged: _cache[2] || (_cache[2] = $event => (load(false, true)))
              }, null, 8, ["api"]))
            : (_openBlock(), _createElementBlock(_Fragment, { key: 4 }, [
                _createElementVNode("div", _hoisted_7, [
                  _createVNode(_component_VTextField, {
                    modelValue: search.value,
                    "onUpdate:modelValue": _cache[3] || (_cache[3] = $event => ((search).value = $event)),
                    clearable: "",
                    label: "搜索种子",
                    density: "comfortable",
                    "hide-details": ""
                  }, null, 8, ["modelValue"]),
                  _createVNode(_component_VSelect, {
                    modelValue: sort.value,
                    "onUpdate:modelValue": _cache[4] || (_cache[4] = $event => ((sort).value = $event)),
                    items: sorting,
                    label: "排序",
                    density: "comfortable",
                    "hide-details": ""
                  }, null, 8, ["modelValue"]),
                  _createVNode(_component_VBtn, {
                    variant: "text",
                    onClick: _cache[5] || (_cache[5] = $event => (descending.value = !descending.value))
                  }, {
                    default: _withCtx(() => [
                      _createTextVNode(_toDisplayString(descending.value ? '降序' : '升序'), 1)
                    ]),
                    _: 1
                  }),
                  (candidateTab.value)
                    ? (_openBlock(), _createBlock(_component_VCheckbox, {
                        key: 0,
                        modelValue: group.value,
                        "onUpdate:modelValue": _cache[6] || (_cache[6] = $event => ((group).value = $event)),
                        label: "按新种与老种分组",
                        "hide-details": ""
                      }, null, 8, ["modelValue"]))
                    : _createCommentVNode("", true)
                ]),
                (candidateTab.value)
                  ? (_openBlock(), _createElementBlock(_Fragment, { key: 0 }, [
                      _createElementVNode("div", _hoisted_8, [
                        _createVNode(_component_VBtn, {
                          color: "primary",
                          disabled: !ready.value || syncing.value || !checked.value.length,
                          loading: adding.value,
                          onClick: _cache[7] || (_cache[7] = $event => (add(checked.value)))
                        }, {
                          default: _withCtx(() => [
                            _createTextVNode("添加所选（" + _toDisplayString(checked.value.length) + "）", 1)
                          ]),
                          _: 1
                        }, 8, ["disabled", "loading"]),
                        _createElementVNode("span", null, "扫描 " + _toDisplayString(view.value.scanned ?? '—') + " 个 · 自动入选 " + _toDisplayString(ranked.value.size) + " 个", 1),
                        (view.value.available_slots != null)
                          ? (_openBlock(), _createElementBlock("span", _hoisted_9, "可用名额 " + _toDisplayString(view.value.available_slots) + " · 剩余 " + _toDisplayString(_unref(formatNumber)(view.value.available_bytes / 1073741824, 2)) + " GiB", 1))
                          : _createCommentVNode("", true)
                      ]),
                      (!view.value.downloader)
                        ? (_openBlock(), _createElementBlock("p", _hoisted_10, "选择下载器后可手动添加。"))
                        : _createCommentVNode("", true),
                      (diagnostics.value)
                        ? (_openBlock(), _createElementBlock("p", _hoisted_11, _toDisplayString(diagnostics.value), 1))
                        : _createCommentVNode("", true),
                      (displayedResults.value.length)
                        ? (_openBlock(), _createBlock(_component_VAlert, {
                            key: 2,
                            type: "info",
                            variant: "tonal",
                            class: "mb-3"
                          }, {
                            default: _withCtx(() => [
                              (_openBlock(true), _createElementBlock(_Fragment, null, _renderList(displayedResults.value, (result) => {
                                return (_openBlock(), _createElementBlock("div", {
                                  key: result.id
                                }, _toDisplayString(resultsText[result.state]) + " · " + _toDisplayString(result.title) + _toDisplayString(result.reason ? `（${result.reason}）` : ''), 1))
                              }), 128))
                            ]),
                            _: 1
                          }))
                        : _createCommentVNode("", true)
                    ], 64))
                  : _createCommentVNode("", true),
                (tab.value === 'seeds')
                  ? (_openBlock(), _createElementBlock("p", _hoisted_12, "贡献表示停止该种预计减少的时魔，估算包含已核实的 " + _toDisplayString(_unref(formatNumber)(view.value.class_rate ?? 0)) + "% 等级加成。", 1))
                  : _createCommentVNode("", true),
                _createVNode(_component_VTable, { density: "compact" }, {
                  default: _withCtx(() => [
                    _createElementVNode("thead", null, [
                      _createElementVNode("tr", null, [
                        (candidateTab.value)
                          ? (_openBlock(), _createElementBlock("th", _hoisted_13, [
                              _createVNode(_component_VCheckbox, {
                                "model-value": Boolean(allVisibleChecked.value),
                                disabled: !ready.value || adding.value,
                                "aria-label": "选择本页",
                                "hide-details": "",
                                "onUpdate:modelValue": checkPage
                              }, null, 8, ["model-value", "disabled"])
                            ]))
                          : _createCommentVNode("", true),
                        _cache[14] || (_cache[14] = _createElementVNode("th", null, "种子", -1)),
                        _cache[15] || (_cache[15] = _createElementVNode("th", null, "体积（GiB）", -1)),
                        _cache[16] || (_cache[16] = _createElementVNode("th", null, "种龄（周）", -1)),
                        _cache[17] || (_cache[17] = _createElementVNode("th", null, "做种人数", -1)),
                        _createElementVNode("th", null, _toDisplayString(tab.value === 'seeds' ? '贡献 / 小时' : '预计新增 / 小时'), 1),
                        _cache[18] || (_cache[18] = _createElementVNode("th", null, "每 GiB 时魔", -1)),
                        (tab.value === 'pending')
                          ? (_openBlock(), _createElementBlock("th", _hoisted_14, "进度"))
                          : _createCommentVNode("", true),
                        (candidateTab.value)
                          ? (_openBlock(), _createElementBlock("th", _hoisted_15, "操作"))
                          : _createCommentVNode("", true)
                      ])
                    ]),
                    _createElementVNode("tbody", null, [
                      (_openBlock(true), _createElementBlock(_Fragment, null, _renderList(visible.value, (r, index) => {
                        return (_openBlock(), _createElementBlock(_Fragment, {
                          key: r.id
                        }, [
                          (r.group && r.group !== visible.value[index - 1]?.group)
                            ? (_openBlock(), _createElementBlock("tr", _hoisted_16, [
                                _createElementVNode("th", {
                                  colspan: columns.value,
                                  scope: "rowgroup"
                                }, _toDisplayString(r.group), 9, _hoisted_17)
                              ]))
                            : _createCommentVNode("", true),
                          _createElementVNode("tr", null, [
                            (candidateTab.value)
                              ? (_openBlock(), _createElementBlock("td", _hoisted_18, [
                                  _createVNode(_component_VCheckbox, {
                                    modelValue: checked.value,
                                    "onUpdate:modelValue": _cache[8] || (_cache[8] = $event => ((checked).value = $event)),
                                    value: r.id,
                                    "aria-label": '选择 ' + r.title,
                                    disabled: !ready.value || adding.value,
                                    "hide-details": ""
                                  }, null, 8, ["modelValue", "value", "aria-label", "disabled"])
                                ]))
                              : _createCommentVNode("", true),
                            _createElementVNode("td", null, [
                              _createTextVNode(_toDisplayString(r.title) + " ", 1),
                              (candidateTab.value && ranked.value.has(r.id))
                                ? (_openBlock(), _createBlock(_component_VChip, {
                                    key: 0,
                                    class: "ma-1",
                                    size: "small",
                                    color: "primary"
                                  }, {
                                    default: _withCtx(() => [...(_cache[19] || (_cache[19] = [
                                      _createTextVNode("自动入选", -1)
                                    ]))]),
                                    _: 1
                                  }))
                                : _createCommentVNode("", true),
                              (candidateTab.value && r.manually_removed)
                                ? (_openBlock(), _createBlock(_component_VChip, {
                                    key: 1,
                                    class: "ma-1",
                                    size: "small"
                                  }, {
                                    default: _withCtx(() => [...(_cache[20] || (_cache[20] = [
                                      _createTextVNode("曾手动移除", -1)
                                    ]))]),
                                    _: 1
                                  }))
                                : _createCommentVNode("", true)
                            ]),
                            _createElementVNode("td", null, _toDisplayString(_unref(formatNumber)(r.size / 1073741824, 2)), 1),
                            _createElementVNode("td", null, _toDisplayString(_unref(formatNumber)(r.age, 1)), 1),
                            _createElementVNode("td", null, _toDisplayString(r.seeders ?? '—'), 1),
                            _createElementVNode("td", null, _toDisplayString(_unref(formatNumber)(r.gain, 6)), 1),
                            _createElementVNode("td", null, _toDisplayString(_unref(formatNumber)(r.density, 6)), 1),
                            (tab.value === 'pending')
                              ? (_openBlock(), _createElementBlock("td", _hoisted_19, _toDisplayString(r.progress == null ? '待确认' : _unref(formatNumber)(r.progress * 100, 1) + '%'), 1))
                              : _createCommentVNode("", true),
                            (candidateTab.value)
                              ? (_openBlock(), _createElementBlock("td", _hoisted_20, [
                                  _createVNode(_component_VBtn, {
                                    size: "small",
                                    variant: "text",
                                    disabled: !ready.value || adding.value || syncing.value,
                                    onClick: $event => (add([r.id]))
                                  }, {
                                    default: _withCtx(() => [...(_cache[21] || (_cache[21] = [
                                      _createTextVNode("添加", -1)
                                    ]))]),
                                    _: 1
                                  }, 8, ["disabled", "onClick"])
                                ]))
                              : _createCommentVNode("", true)
                          ])
                        ], 64))
                      }), 128))
                    ])
                  ]),
                  _: 1
                }),
                (!rows.value.length)
                  ? (_openBlock(), _createElementBlock("p", _hoisted_21, "暂无" + _toDisplayString(tabs[tab.value]) + "记录", 1))
                  : _createCommentVNode("", true),
                (pages.value > 1)
                  ? (_openBlock(), _createBlock(_component_VPagination, {
                      key: 3,
                      modelValue: page.value,
                      "onUpdate:modelValue": _cache[9] || (_cache[9] = $event => ((page).value = $event)),
                      length: pages.value
                    }, null, 8, ["modelValue", "length"]))
                  : _createCommentVNode("", true)
              ], 64))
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
