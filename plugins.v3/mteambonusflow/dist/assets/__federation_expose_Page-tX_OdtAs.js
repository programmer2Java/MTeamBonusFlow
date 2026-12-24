import { importShared } from './__federation_fn_import-JrT3xvdd.js';

const collator = new Intl.Collator('zh-CN', { numeric: true, sensitivity: 'base' });

const formatNumber = (value, digits = 3) => value == null ? '—' :
  Number(value).toLocaleString('zh-CN', { maximumFractionDigits: digits });

function formatBytes(value) {
  if (!Number.isFinite(value) || value < 0) return '—'
  const units = ['B', 'KiB', 'MiB', 'GiB', 'TiB', 'PiB', 'EiB'];
  let index = 0;
  let scaled = value;
  while (scaled >= 1024 && index < units.length - 1) {
    scaled /= 1024;
    index++;
  }
  return `${formatNumber(scaled, index ? 2 : 0)} ${units[index]}`
}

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

const {toDisplayString:_toDisplayString$1,createElementVNode:_createElementVNode$1,renderList:_renderList$1,Fragment:_Fragment$1,openBlock:_openBlock$1,createElementBlock:_createElementBlock$1,createTextVNode:_createTextVNode$1,resolveComponent:_resolveComponent$1,withCtx:_withCtx$1,createBlock:_createBlock$1,createCommentVNode:_createCommentVNode$1,unref:_unref$1,createVNode:_createVNode$1} = await importShared('vue');


const _hoisted_1$1 = { class: "mb-2" };
const _hoisted_2$1 = { class: "ps-5 mb-3" };
const _hoisted_3$1 = {
  key: 1,
  class: "text-body-2"
};
const _hoisted_4$1 = { key: 2 };
const _hoisted_5$1 = {
  key: 3,
  class: "text-body-2"
};
const _hoisted_6$1 = {
  key: 4,
  class: "text-body-2 mt-2",
  role: "status"
};

const {ref: ref$1,watch: watch$1} = await importShared('vue');


const _sfc_main$1 = {
  __name: 'RemoveSeedDialog',
  props: { rows: Array, busy: Boolean, disabled: Boolean, progress: Number },
  emits: ['close', 'remove'],
  setup(__props, { emit: __emit }) {

const props = __props;
const emit = __emit;
const files = ref$1(false);
const fileConfirmation = ref$1(false);

watch$1(() => props.rows, () => {
  files.value = false;
  fileConfirmation.value = false;
});

function remove() {
  if (files.value && !fileConfirmation.value) {
    fileConfirmation.value = true;
    return
  }
  emit('remove', { delete_files: files.value, confirm_files: fileConfirmation.value });
}

return (_ctx, _cache) => {
  const _component_VChip = _resolveComponent$1("VChip");
  const _component_VAlert = _resolveComponent$1("VAlert");
  const _component_VCheckbox = _resolveComponent$1("VCheckbox");
  const _component_VCardText = _resolveComponent$1("VCardText");
  const _component_VSpacer = _resolveComponent$1("VSpacer");
  const _component_VBtn = _resolveComponent$1("VBtn");
  const _component_VCardActions = _resolveComponent$1("VCardActions");
  const _component_VCard = _resolveComponent$1("VCard");
  const _component_VDialog = _resolveComponent$1("VDialog");

  return (_openBlock$1(), _createBlock$1(_component_VDialog, {
    "model-value": Boolean(__props.rows?.length),
    persistent: __props.busy,
    "max-width": "520",
    scrollable: "",
    "onUpdate:modelValue": _cache[2] || (_cache[2] = value => { if (!value) emit('close'); })
  }, {
    default: _withCtx$1(() => [
      _createVNode$1(_component_VCard, {
        title: fileConfirmation.value ? '确认删除下载文件' : '移除 qB 任务'
      }, {
        default: _withCtx$1(() => [
          _createVNode$1(_component_VCardText, null, {
            default: _withCtx$1(() => [
              _createElementVNode$1("p", _hoisted_1$1, "将移除 " + _toDisplayString$1(__props.rows?.length ?? 0) + " 条 qB 任务。", 1),
              _createElementVNode$1("ul", _hoisted_2$1, [
                (_openBlock$1(true), _createElementBlock$1(_Fragment$1, null, _renderList$1(__props.rows, (row) => {
                  return (_openBlock$1(), _createElementBlock$1("li", {
                    key: row.id,
                    class: "mb-2 text-break"
                  }, [
                    _createTextVNode$1(_toDisplayString$1(row.title) + " ", 1),
                    (_openBlock$1(true), _createElementBlock$1(_Fragment$1, null, _renderList$1(row.tags, (tag) => {
                      return (_openBlock$1(), _createBlock$1(_component_VChip, {
                        key: tag,
                        class: "ms-1",
                        size: "small",
                        variant: "tonal"
                      }, {
                        default: _withCtx$1(() => [
                          _createTextVNode$1(_toDisplayString$1(tag), 1)
                        ]),
                        _: 2
                      }, 1024))
                    }), 128)),
                    (row.hr)
                      ? (_openBlock$1(), _createBlock$1(_component_VChip, {
                          key: 0,
                          class: "ms-1",
                          size: "small",
                          color: "warning"
                        }, {
                          default: _withCtx$1(() => [...(_cache[3] || (_cache[3] = [
                            _createTextVNode$1("H&R", -1)
                          ]))]),
                          _: 1
                        }))
                      : _createCommentVNode$1("", true),
                    (__props.rows.length === 1 && row.gain != null)
                      ? (_openBlock$1(), _createElementBlock$1("div", _hoisted_3$1, " 预计减少 " + _toDisplayString$1(_unref$1(formatNumber)(row.gain, 6)) + " 时魔/小时 ", 1))
                      : _createCommentVNode$1("", true)
                  ]))
                }), 128))
              ]),
              (__props.rows?.some(row => row.hr))
                ? (_openBlock$1(), _createBlock$1(_component_VAlert, {
                    key: 0,
                    type: "warning",
                    variant: "tonal",
                    class: "my-2"
                  }, {
                    default: _withCtx$1(() => [...(_cache[4] || (_cache[4] = [
                      _createTextVNode$1(" 所选任务含 H&R 种子，请留意站点保种要求。 ", -1)
                    ]))]),
                    _: 1
                  }))
                : _createCommentVNode$1("", true),
              (!fileConfirmation.value)
                ? (_openBlock$1(), _createBlock$1(_component_VCheckbox, {
                    key: 1,
                    modelValue: files.value,
                    "onUpdate:modelValue": _cache[0] || (_cache[0] = $event => ((files).value = $event)),
                    label: "同时删除下载文件",
                    disabled: __props.busy,
                    "hide-details": ""
                  }, null, 8, ["modelValue", "disabled"]))
                : _createCommentVNode$1("", true),
              (fileConfirmation.value)
                ? (_openBlock$1(), _createElementBlock$1("p", _hoisted_4$1, "确认从 qB 下载器移除以上任务并删除下载文件？"))
                : (!files.value)
                  ? (_openBlock$1(), _createElementBlock$1("p", _hoisted_5$1, "保留已下载的文件。"))
                  : _createCommentVNode$1("", true),
              (__props.busy)
                ? (_openBlock$1(), _createElementBlock$1("p", _hoisted_6$1, "已处理 " + _toDisplayString$1(__props.progress) + " / " + _toDisplayString$1(__props.rows?.length ?? 0) + " 条", 1))
                : _createCommentVNode$1("", true)
            ]),
            _: 1
          }),
          _createVNode$1(_component_VCardActions, null, {
            default: _withCtx$1(() => [
              _createVNode$1(_component_VSpacer),
              _createVNode$1(_component_VBtn, {
                disabled: __props.busy,
                onClick: _cache[1] || (_cache[1] = $event => (emit('close')))
              }, {
                default: _withCtx$1(() => [...(_cache[5] || (_cache[5] = [
                  _createTextVNode$1("取消", -1)
                ]))]),
                _: 1
              }, 8, ["disabled"]),
              _createVNode$1(_component_VBtn, {
                color: "error",
                loading: __props.busy,
                disabled: __props.disabled,
                onClick: remove
              }, {
                default: _withCtx$1(() => [
                  _createTextVNode$1(_toDisplayString$1(fileConfirmation.value ? '确认删除任务和文件' : files.value ? '继续' : '仅移除任务'), 1)
                ]),
                _: 1
              }, 8, ["loading", "disabled"])
            ]),
            _: 1
          })
        ]),
        _: 1
      }, 8, ["title"])
    ]),
    _: 1
  }, 8, ["model-value", "persistent"]))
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
const _hoisted_8 = {
  key: 7,
  class: "d-flex flex-wrap align-center ga-3 mb-3"
};
const _hoisted_9 = { key: 3 };
const _hoisted_10 = { key: 4 };
const _hoisted_11 = { key: 5 };
const _hoisted_12 = {
  key: 8,
  class: "text-body-2 mb-3",
  role: "status"
};
const _hoisted_13 = {
  key: 9,
  class: "text-body-2 mb-3"
};
const _hoisted_14 = { class: "d-flex flex-wrap align-center ga-3 mb-3" };
const _hoisted_15 = { key: 0 };
const _hoisted_16 = {
  key: 0,
  class: "mb-2"
};
const _hoisted_17 = {
  key: 1,
  class: "text-body-2 mb-2"
};
const _hoisted_18 = {
  key: 11,
  class: "my-2"
};
const _hoisted_19 = { key: 0 };
const _hoisted_20 = { key: 1 };
const _hoisted_21 = { key: 2 };
const _hoisted_22 = { key: 3 };
const _hoisted_23 = { key: 4 };
const _hoisted_24 = { key: 5 };
const _hoisted_25 = { key: 0 };
const _hoisted_26 = ["colspan"];
const _hoisted_27 = { key: 0 };
const _hoisted_28 = { key: 1 };
const _hoisted_29 = ["title"];
const _hoisted_30 = { key: 2 };
const _hoisted_31 = { key: 3 };
const _hoisted_32 = ["title"];
const _hoisted_33 = {
  key: 1,
  class: "text-caption",
  title: "可通过站点哈希核验 qB 任务"
};
const _hoisted_34 = { key: 2 };
const _hoisted_35 = { key: 4 };
const _hoisted_36 = { key: 5 };
const _hoisted_37 = { key: 6 };
const _hoisted_38 = {
  key: 2,
  class: "text-caption"
};
const _hoisted_39 = {
  key: 12,
  class: "my-3"
};
const _hoisted_40 = { class: "mb-3" };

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
const sort = ref('gain');
const descending = ref(false);
const group = ref(false);
const checked = ref([]);
const tabs = { seeds: '当前做种', candidates: '候选种子', pending: '等待站点确认' };
const qb = ref({ rows: {} });
const qbError = ref('');
const qbNotice = ref('');
const syncingQB = ref(false);
const qbAvailable = ref(false);
const batch = ref({});
const batchLoading = ref(false);
const batchStarting = ref(false);
const batchActive = computed(() => ['queued', 'running'].includes(batch.value.state));
const pendingQB = computed(() => Object.values(qb.value.rows)
  .filter(row => row.can_match && row.verify_state !== 'verify_abandoned').length);
const matching = ref('');
const removing = ref(false);
const removeTarget = ref(null);
const checkedSeeds = ref(new Map());
const removalProgress = ref(0);
const removalIssues = ref([]);
const addTarget = ref(null);
const extraTags = ref('');
const promo = ref('all');
const promotions = [{ title: '全部促销状态', value: 'all' }, { title: '仅免费', value: 'free' },
  { title: '仅非免费', value: 'paid' }];
const tagFilter = ref(null);
const groupTags = ref(false);
const onlyPrune = ref(false);
const tagOptions = computed(() => [...new Set(Object.values(qb.value.rows).flatMap(row => row.tags))].sort());
const sorting = [{ title: '每 GiB 时魔', value: 'density' }, { title: '时魔 / 小时', value: 'gain' },
  { title: '名称', value: 'title' }, { title: '体积', value: 'size' },
  { title: '种龄', value: 'age' }, { title: '做种人数', value: 'seeders' }];
const displayedResults = computed(() => results.value.length ? results.value : view.value.last_results || []);
const resultsText = { added: '已添加', skipped: '已跳过', failed: '待核对或失败' };
let timer;
let batchTimer;
let syncAttemptedRevision;

const seedTab = computed(() => tab.value === 'seeds');
const candidateTab = computed(() => tab.value === 'candidates');
const ready = computed(() => Boolean(view.value.enabled && view.value.revision && view.value.downloader && !view.value.busy));
const seedActionsBusy = computed(() => syncing.value || view.value.busy || batchActive.value ||
  batchStarting.value || Boolean(matching.value) || removing.value);
const waitingForSync = computed(() => (view.value.retry_after || 0) * 1000 > Date.now());
const canSelectSeeds = computed(() => Boolean(view.value.enabled && qb.value.revision &&
  qb.value.downloader === view.value.downloader && !removing.value));
const canRemoveSeeds = computed(() => canSelectSeeds.value && qbAvailable.value && !seedActionsBusy.value && !syncingQB.value);
const ranked = computed(() => new Set((view.value.ranked || []).map(r => r.id)));
const pruneIds = computed(() => new Set(view.value.prune_preview?.ids || []));
const rows = computed(() => {
  const text = (search.value || '').trim().toLocaleLowerCase();
  const at = new Date(view.value.synced || 0).getTime() / 1000;
  const data = (view.value[tab.value] || [])
    .filter(r => r.title.toLocaleLowerCase().includes(text))
    .filter(r => !candidateTab.value || promo.value === 'all' || r.free === (promo.value === 'free'))
    .map(r => ({ ...r, qb: qb.value.rows[r.id], age: r.created == null ? null : Math.max(0, at - r.created) / 604800 }))
    .filter(r => !seedTab.value || !onlyPrune.value || !pruneIds.value.size || pruneIds.value.has(r.id))
    .filter(r => !seedTab.value || !tagFilter.value || r.qb?.tags.includes(tagFilter.value));
  const sorted = sortedRows(data, sort.value, descending.value);
  if (candidateTab.value && group.value) {
    return groupedRows(sorted, r => [r.source === 'older' ? '轮换老种' : '近期种子'])
  }
  if (seedTab.value && groupTags.value) {
    return groupedRows(sorted, r => r.qb?.tags.length ? r.qb.tags : ['无 qB 标签'])
  }
  return sorted
});
const pages = computed(() => Math.max(1, Math.ceil(rows.value.length / 25)));
const visible = computed(() => rows.value.slice((page.value - 1) * 25, page.value * 25));
const allVisibleChecked = computed(() => visible.value.length && visible.value.every(r => checked.value.includes(r.id)));
const eligibleSeeds = computed(() => new Map(rows.value.filter(r => r.qb?.deletable).map(r => [r.id, r])));
const seedChecked = row => Boolean(row.qb?.deletable && checkedSeeds.value.get(row.id) === row.qb.hash);
const selectedSeeds = computed(() => [...eligibleSeeds.value.values()].filter(seedChecked));
const visibleSeedIds = computed(() => [...new Set(visible.value.filter(r => r.qb?.deletable).map(r => r.id))]);
const checkedOnPage = computed(() => visibleSeedIds.value.filter(id => seedChecked(eligibleSeeds.value.get(id))).length);
const columns = computed(() => candidateTab.value || (seedTab.value && qb.value.qb) ? 9 : seedTab.value ? 8 : 7);
const diagnostics = computed(() => Object.entries(view.value.rejected || {}).map(([reason, n]) => `${reason} ${n}`).join(' · '));
const timeText = timestamp => timestamp ? new Date(timestamp).toLocaleString() : '尚未同步';
watch([tab, search, sort, descending, group, promo, tagFilter, groupTags, onlyPrune], () => { page.value = 1; });
watch(tab, () => {
  sort.value = seedTab.value ? 'gain' : 'density';
  descending.value = !seedTab.value;
  if (seedTab.value) { loadQB(); loadBatch(); }
});
watch(promo, () => { checked.value = []; });
watch(pages, count => { page.value = Math.min(page.value, count); });
watch(() => view.value.revision, () => { checked.value = []; });
watch([search, tagFilter, tab, onlyPrune, () => qb.value.revision], () => { checkedSeeds.value.clear(); });
watch(() => pruneIds.value.size, count => { if (!count) onlyPrune.value = false; });
watch(() => view.value.downloader, () => {
  qb.value = { rows: {} };
  qbAvailable.value = false;
});

function checkPage(selected) {
  const ids = new Set(visible.value.map(r => r.id));
  checked.value = selected ? [...new Set([...checked.value, ...ids])] : checked.value.filter(id => !ids.has(id));
}

function checkSeeds(ids, selected) {
  if (!canSelectSeeds.value) return
  for (const id of ids) {
    if (!selected) checkedSeeds.value.delete(id);
    else if (eligibleSeeds.value.has(id)) checkedSeeds.value.set(id, eligibleSeeds.value.get(id).qb.hash);
  }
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

async function loadQB() {
  const downloader = view.value.downloader;
  if (syncingQB.value || !downloader) return
  syncingQB.value = true;
  try {
    const payload = await props.api.get(base + 'seeds/qb');
    if (view.value.downloader !== downloader) return
    qbAvailable.value = !payload.busy && !payload.error;
    if (payload.busy) return
    qbError.value = payload.error || '';
    if (qbAvailable.value) qb.value = payload;
  } catch (err) {
    qbAvailable.value = false;
    qbError.value = apiMessage(err, '读取 qB 标签失败。');
  }
  finally { syncingQB.value = false; }
}

async function loadBatch() {
  if (batchLoading.value) return
  batchLoading.value = true;
  try {
    const wasActive = batchActive.value;
    batch.value = await props.api.get(base + 'seeds/qb/batch');
    if (wasActive && !batchActive.value && seedTab.value) await loadQB();
  } catch (err) { qbError.value = apiMessage(err, '读取 qB 核验进度失败。'); }
  finally { batchLoading.value = false; }
}

async function startBatch() {
  if (batchStarting.value || batchActive.value) return
  batchStarting.value = true;
  qbError.value = '';
  qbNotice.value = '';
  try {
    batch.value = await props.api.post(base + 'seeds/qb/batch', { revision: qb.value.revision });
  } catch (err) { qbError.value = apiMessage(err, '启动批量核验失败。'); }
  finally { batchStarting.value = false; }
}

watch(batchActive, active => {
  clearInterval(batchTimer);
  if (active) batchTimer = setInterval(loadBatch, 2000);
});

async function match(row) {
  matching.value = row.id;
  qbError.value = '';
  qbNotice.value = '';
  try {
    await props.api.post(base + 'seeds/qb/match', { id: row.id, revision: qb.value.revision });
    await loadQB();
  } catch (err) { qbError.value = apiMessage(err, '站点哈希核对失败。'); }
  finally { matching.value = ''; }
}

function openRemoval(seeds) {
  if (!canRemoveSeeds.value || !seeds.length) return
  removeTarget.value = { rows: seeds.map(row => ({ ...row, ...row.qb })), revision: qb.value.revision };
}

async function remove(options) {
  if (!removeTarget.value || !canRemoveSeeds.value) return
  const target = removeTarget.value;
  if (target.revision !== qb.value.revision) {
    qbError.value = '下载器配置已变化，请重新选择要移除的种子。';
    removeTarget.value = null;
    return
  }
  removing.value = true;
  removalProgress.value = 0;
  removalIssues.value = [];
  qbError.value = '';
  qbNotice.value = '';
  const submitted = new Set();
  let removed = 0;
  let pending = 0;
  try {
    for (const row of target.rows) {
      try {
        const result = await props.api.post(base + 'seeds/qb/remove', {
          ...options, id: row.id, revision: target.revision, torrent_hash: row.hash,
        });
        submitted.add(row.id);
        if (result.state === 'removed') {
          removed++;
        } else {
          pending++;
          removalIssues.value.push({ id: row.id, title: row.title, reason: result.message || '等待 qB 确认' });
        }
      } catch (err) {
        removalIssues.value.push({ id: row.id, title: row.title, reason: apiMessage(err, '移除请求失败，请核对 qB 任务。') });
      } finally { removalProgress.value++; }
    }
    for (const id of submitted) checkedSeeds.value.delete(id);
    qbNotice.value = `已移除 ${removed} 条 · 待确认 ${pending} 条 · 失败 ${target.rows.length - removed - pending} 条`;
    await loadQB();
  } finally {
    removeTarget.value = null;
    removing.value = false;
  }
}

function openAdd(ids) {
  if (!ready.value || adding.value || syncing.value || !ids.length) return
  const byId = new Map((view.value.candidates || []).map(row => [row.id, row]));
  const selected = ids.map(id => byId.get(id)).filter(Boolean);
  extraTags.value = view.value.default_qb_tags || '';
  addTarget.value = { ids: selected.map(row => row.id), revision: view.value.revision,
                      paid: selected.filter(row => !row.free).length };
}

async function add() {
  if (!addTarget.value || adding.value) return
  adding.value = true;
  results.value = [];
  const target = addTarget.value;
  try {
    const payload = await props.api.post(base + 'candidates/add', {
      revision: target.revision, ids: target.ids, allow_paid: target.paid > 0,
      qb_tags: view.value.qb ? extraTags.value : null,
    });
    results.value = payload.results;
    checked.value = [];
    await load(false, true);
  } catch (err) {
    const message = apiMessage(err, '提交候选失败。');
    await load(false, true);
    error.value = message;
  } finally {
    addTarget.value = null;
    adding.value = false;
  }
}

async function update(manual = false) {
  await load(manual);
  if (seedTab.value) {
    await loadQB();
    if (qb.value.requires_sync && qbAvailable.value && view.value.enabled && !seedActionsBusy.value &&
        !waitingForSync.value && syncAttemptedRevision !== qb.value.revision) {
      syncAttemptedRevision = qb.value.revision;
      if (!manual) {
        await load(true);
        await loadQB();
      }
    }
    await loadBatch();
  }
}

onMounted(() => { update(); timer = setInterval(() => { if (!adding.value && !removing.value && !matching.value) update(); }, 30000); });
onUnmounted(() => { clearInterval(timer); clearInterval(batchTimer); });

return (_ctx, _cache) => {
  const _component_VBtn = _resolveComponent("VBtn");
  const _component_VAlert = _resolveComponent("VAlert");
  const _component_VTab = _resolveComponent("VTab");
  const _component_VTabs = _resolveComponent("VTabs");
  const _component_VTextField = _resolveComponent("VTextField");
  const _component_VSelect = _resolveComponent("VSelect");
  const _component_VCheckbox = _resolveComponent("VCheckbox");
  const _component_VProgressLinear = _resolveComponent("VProgressLinear");
  const _component_VChip = _resolveComponent("VChip");
  const _component_VTable = _resolveComponent("VTable");
  const _component_VPagination = _resolveComponent("VPagination");
  const _component_VCardText = _resolveComponent("VCardText");
  const _component_VSpacer = _resolveComponent("VSpacer");
  const _component_VCardActions = _resolveComponent("VCardActions");
  const _component_VCard = _resolveComponent("VCard");
  const _component_VDialog = _resolveComponent("VDialog");

  return (_openBlock(), _createBlock(_component_VCard, { title: "M-Team 刷魔" }, {
    default: _withCtx(() => [
      _createVNode(_component_VCardText, null, {
        default: _withCtx(() => [
          _createElementVNode("div", _hoisted_1, [
            _createElementVNode("div", null, [
              _cache[20] || (_cache[20] = _createElementVNode("small", null, "官方时魔 / 小时", -1)),
              _createElementVNode("div", _hoisted_2, _toDisplayString(_unref(formatNumber)(view.value.hourly)), 1)
            ]),
            _createElementVNode("div", null, [
              _cache[21] || (_cache[21] = _createElementVNode("small", null, "魔力余额", -1)),
              _createElementVNode("div", _hoisted_3, _toDisplayString(_unref(formatNumber)(view.value.balance)), 1)
            ]),
            _createElementVNode("div", null, [
              _cache[22] || (_cache[22] = _createElementVNode("small", null, "上次同步", -1)),
              _createElementVNode("div", null, _toDisplayString(timeText(view.value.synced)), 1)
            ]),
            _createVNode(_component_VBtn, {
              color: "primary",
              loading: syncing.value || view.value.busy,
              disabled: !view.value.enabled || adding.value || removing.value,
              onClick: _cache[0] || (_cache[0] = $event => (update(true)))
            }, {
              default: _withCtx(() => [...(_cache[23] || (_cache[23] = [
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
                    _createTextVNode(_toDisplayString(name) + "（" + _toDisplayString(view.value[key]?.length ?? 0) + "）", 1)
                  ]),
                  _: 2
                }, 1032, ["value"])
              }), 64))
            ]),
            _: 1
          }, 8, ["modelValue"]),
          _createElementVNode("div", _hoisted_7, [
            _createVNode(_component_VTextField, {
              modelValue: search.value,
              "onUpdate:modelValue": _cache[2] || (_cache[2] = $event => ((search).value = $event)),
              clearable: "",
              label: "搜索种子",
              density: "comfortable",
              "hide-details": ""
            }, null, 8, ["modelValue"]),
            _createVNode(_component_VSelect, {
              modelValue: sort.value,
              "onUpdate:modelValue": _cache[3] || (_cache[3] = $event => ((sort).value = $event)),
              items: sorting,
              label: "排序",
              density: "comfortable",
              "hide-details": ""
            }, null, 8, ["modelValue"]),
            _createVNode(_component_VBtn, {
              variant: "text",
              onClick: _cache[4] || (_cache[4] = $event => (descending.value = !descending.value))
            }, {
              default: _withCtx(() => [
                _createTextVNode(_toDisplayString(descending.value ? '降序' : '升序'), 1)
              ]),
              _: 1
            }),
            (candidateTab.value)
              ? (_openBlock(), _createBlock(_component_VSelect, {
                  key: 0,
                  modelValue: promo.value,
                  "onUpdate:modelValue": _cache[5] || (_cache[5] = $event => ((promo).value = $event)),
                  items: promotions,
                  label: "促销状态",
                  density: "comfortable",
                  "hide-details": ""
                }, null, 8, ["modelValue"]))
              : _createCommentVNode("", true),
            (candidateTab.value)
              ? (_openBlock(), _createBlock(_component_VCheckbox, {
                  key: 1,
                  modelValue: group.value,
                  "onUpdate:modelValue": _cache[6] || (_cache[6] = $event => ((group).value = $event)),
                  label: "按新种与老种分组",
                  "hide-details": ""
                }, null, 8, ["modelValue"]))
              : _createCommentVNode("", true),
            (seedTab.value && pruneIds.value.size)
              ? (_openBlock(), _createBlock(_component_VCheckbox, {
                  key: 2,
                  modelValue: onlyPrune.value,
                  "onUpdate:modelValue": _cache[7] || (_cache[7] = $event => ((onlyPrune).value = $event)),
                  label: "仅看拟淘汰",
                  "hide-details": ""
                }, null, 8, ["modelValue"]))
              : _createCommentVNode("", true),
            (seedTab.value && qb.value.qb)
              ? (_openBlock(), _createElementBlock(_Fragment, { key: 3 }, [
                  _createVNode(_component_VSelect, {
                    modelValue: tagFilter.value,
                    "onUpdate:modelValue": _cache[8] || (_cache[8] = $event => ((tagFilter).value = $event)),
                    items: tagOptions.value,
                    label: "筛选 qB 标签",
                    clearable: "",
                    density: "comfortable",
                    "hide-details": ""
                  }, null, 8, ["modelValue", "items"]),
                  _createVNode(_component_VCheckbox, {
                    modelValue: groupTags.value,
                    "onUpdate:modelValue": _cache[9] || (_cache[9] = $event => ((groupTags).value = $event)),
                    label: "按 qB 标签分组",
                    "hide-details": ""
                  }, null, 8, ["modelValue"])
                ], 64))
              : _createCommentVNode("", true)
          ]),
          (seedTab.value && view.value.prune_preview)
            ? (_openBlock(), _createBlock(_component_VAlert, {
                key: 3,
                type: "info",
                variant: "tonal",
                class: "mb-3"
              }, {
                default: _withCtx(() => [
                  _createTextVNode(_toDisplayString(view.value.prune_preview.message || `最近同步拟淘汰 ${pruneIds.value.size} 项，仅作预览。`), 1)
                ]),
                _: 1
              }))
            : _createCommentVNode("", true),
          (seedTab.value && qbError.value)
            ? (_openBlock(), _createBlock(_component_VAlert, {
                key: 4,
                type: "warning",
                class: "mb-3"
              }, {
                default: _withCtx(() => [
                  _createTextVNode(_toDisplayString(qbError.value), 1)
                ]),
                _: 1
              }))
            : _createCommentVNode("", true),
          (seedTab.value && qbNotice.value)
            ? (_openBlock(), _createBlock(_component_VAlert, {
                key: 5,
                type: "info",
                class: "mb-3"
              }, {
                default: _withCtx(() => [
                  _createTextVNode(_toDisplayString(qbNotice.value), 1)
                ]),
                _: 1
              }))
            : _createCommentVNode("", true),
          (seedTab.value && removalIssues.value.length)
            ? (_openBlock(), _createBlock(_component_VAlert, {
                key: 6,
                type: "warning",
                class: "mb-3"
              }, {
                default: _withCtx(() => [
                  (_openBlock(true), _createElementBlock(_Fragment, null, _renderList(removalIssues.value, (issue) => {
                    return (_openBlock(), _createElementBlock("div", {
                      key: issue.id
                    }, _toDisplayString(issue.title) + " · " + _toDisplayString(issue.reason), 1))
                  }), 128))
                ]),
                _: 1
              }))
            : _createCommentVNode("", true),
          (seedTab.value && (qb.value.qb || batch.value.state))
            ? (_openBlock(), _createElementBlock("div", _hoisted_8, [
                (qb.value.qb)
                  ? (_openBlock(), _createBlock(_component_VBtn, {
                      key: 0,
                      color: "error",
                      variant: "tonal",
                      disabled: !canRemoveSeeds.value || !selectedSeeds.value.length,
                      onClick: _cache[10] || (_cache[10] = $event => (openRemoval(selectedSeeds.value)))
                    }, {
                      default: _withCtx(() => [
                        _createTextVNode("移除所选（" + _toDisplayString(selectedSeeds.value.length) + "）", 1)
                      ]),
                      _: 1
                    }, 8, ["disabled"]))
                  : _createCommentVNode("", true),
                (selectedSeeds.value.length)
                  ? (_openBlock(), _createBlock(_component_VBtn, {
                      key: 1,
                      variant: "text",
                      disabled: removing.value,
                      onClick: _cache[11] || (_cache[11] = $event => (checkedSeeds.value.clear()))
                    }, {
                      default: _withCtx(() => [...(_cache[24] || (_cache[24] = [
                        _createTextVNode("清除选择", -1)
                      ]))]),
                      _: 1
                    }, 8, ["disabled"]))
                  : _createCommentVNode("", true),
                (qb.value.qb)
                  ? (_openBlock(), _createBlock(_component_VBtn, {
                      key: 2,
                      variant: "outlined",
                      loading: batchStarting.value,
                      disabled: seedActionsBusy.value || !pendingQB.value,
                      onClick: startBatch
                    }, {
                      default: _withCtx(() => [
                        _createTextVNode("批量核验（" + _toDisplayString(pendingQB.value) + "）", 1)
                      ]),
                      _: 1
                    }, 8, ["loading", "disabled"]))
                  : _createCommentVNode("", true),
                (batch.value.state === 'queued')
                  ? (_openBlock(), _createElementBlock("span", _hoisted_9, "核验已排队"))
                  : (batch.value.total)
                    ? (_openBlock(), _createElementBlock("span", _hoisted_10, _toDisplayString(batchActive.value ? '正在核验' : '本次核验') + " " + _toDisplayString(batch.value.matched + batch.value.failed) + " / " + _toDisplayString(batch.value.total) + " · 成功 " + _toDisplayString(batch.value.matched) + " · 未匹配 " + _toDisplayString(batch.value.failed), 1))
                    : _createCommentVNode("", true),
                (batch.value.message)
                  ? (_openBlock(), _createElementBlock("span", _hoisted_11, _toDisplayString(batch.value.message), 1))
                  : _createCommentVNode("", true),
                (batchActive.value)
                  ? (_openBlock(), _createBlock(_component_VProgressLinear, {
                      key: 6,
                      indeterminate: !batch.value.total,
                      color: "primary",
                      "model-value": batch.value.total ? (batch.value.matched + batch.value.failed) / batch.value.total * 100 : 0,
                      "aria-label": "核验进度"
                    }, null, 8, ["indeterminate", "model-value"]))
                  : _createCommentVNode("", true)
              ]))
            : _createCommentVNode("", true),
          (seedTab.value && qb.value.requires_sync)
            ? (_openBlock(), _createElementBlock("p", _hoisted_12, _toDisplayString(syncing.value ? '正在同步当前做种，同步完成后可操作已匹配的任务。' : waitingForSync.value
          ? '站点限制了同步请求，请在退避结束后点击「立即同步并预览」。'
          : '请点击「立即同步并预览」，同步后即可勾选和移除已匹配的任务。'), 1))
            : (seedTab.value && qb.value.qb && rows.value.length && !eligibleSeeds.value.size)
              ? (_openBlock(), _createElementBlock("p", _hoisted_13, " 当前列表没有可移除的 qB 任务。可先核验标为「待核验」的种子。 "))
              : _createCommentVNode("", true),
          (candidateTab.value)
            ? (_openBlock(), _createElementBlock(_Fragment, { key: 10 }, [
                _createElementVNode("div", _hoisted_14, [
                  _createVNode(_component_VBtn, {
                    color: "primary",
                    disabled: !ready.value || syncing.value || !checked.value.length,
                    loading: adding.value,
                    onClick: _cache[12] || (_cache[12] = $event => (openAdd(checked.value)))
                  }, {
                    default: _withCtx(() => [
                      _createTextVNode("添加所选（" + _toDisplayString(checked.value.length) + "）", 1)
                    ]),
                    _: 1
                  }, 8, ["disabled", "loading"]),
                  _createElementVNode("span", null, "扫描 " + _toDisplayString(view.value.scanned ?? '—') + " 个 · 自动入选 " + _toDisplayString(ranked.value.size) + " 个", 1),
                  (view.value.available_slots != null)
                    ? (_openBlock(), _createElementBlock("span", _hoisted_15, "可用名额 " + _toDisplayString(view.value.available_slots) + " · 剩余 " + _toDisplayString(_unref(formatNumber)(view.value.available_bytes / 1073741824, 2)) + " GiB", 1))
                    : _createCommentVNode("", true)
                ]),
                (!view.value.downloader)
                  ? (_openBlock(), _createElementBlock("p", _hoisted_16, "选择下载器后可手动添加。"))
                  : _createCommentVNode("", true),
                (diagnostics.value)
                  ? (_openBlock(), _createElementBlock("p", _hoisted_17, _toDisplayString(diagnostics.value), 1))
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
            ? (_openBlock(), _createElementBlock("p", _hoisted_18, "贡献表示停止该种预计减少的时魔，估算包含已核实的 " + _toDisplayString(_unref(formatNumber)(view.value.class_rate ?? 0)) + "% 等级加成。", 1))
            : _createCommentVNode("", true),
          _createVNode(_component_VTable, { density: "compact" }, {
            default: _withCtx(() => [
              _createElementVNode("thead", null, [
                _createElementVNode("tr", null, [
                  (candidateTab.value)
                    ? (_openBlock(), _createElementBlock("th", _hoisted_19, [
                        _createVNode(_component_VCheckbox, {
                          "model-value": Boolean(allVisibleChecked.value),
                          disabled: !ready.value || adding.value,
                          "aria-label": "选择本页",
                          "hide-details": "",
                          "onUpdate:modelValue": checkPage
                        }, null, 8, ["model-value", "disabled"])
                      ]))
                    : _createCommentVNode("", true),
                  (seedTab.value && qb.value.qb)
                    ? (_openBlock(), _createElementBlock("th", _hoisted_20, [
                        _createVNode(_component_VCheckbox, {
                          "model-value": checkedOnPage.value > 0 && checkedOnPage.value === visibleSeedIds.value.length,
                          indeterminate: checkedOnPage.value > 0 && checkedOnPage.value < visibleSeedIds.value.length,
                          disabled: !canSelectSeeds.value || !visibleSeedIds.value.length,
                          "aria-label": "选择本页已核验的做种任务",
                          "hide-details": "",
                          "onUpdate:modelValue": _cache[13] || (_cache[13] = $event => (checkSeeds(visibleSeedIds.value, $event)))
                        }, null, 8, ["model-value", "indeterminate", "disabled"])
                      ]))
                    : _createCommentVNode("", true),
                  _cache[25] || (_cache[25] = _createElementVNode("th", null, "种子", -1)),
                  _cache[26] || (_cache[26] = _createElementVNode("th", null, "体积", -1)),
                  _cache[27] || (_cache[27] = _createElementVNode("th", null, "种龄（周）", -1)),
                  _cache[28] || (_cache[28] = _createElementVNode("th", null, "做种人数", -1)),
                  (candidateTab.value)
                    ? (_openBlock(), _createElementBlock("th", _hoisted_21, "促销"))
                    : _createCommentVNode("", true),
                  (seedTab.value)
                    ? (_openBlock(), _createElementBlock("th", _hoisted_22, "qB 标签"))
                    : _createCommentVNode("", true),
                  _createElementVNode("th", null, _toDisplayString(tab.value === 'seeds' ? '贡献 / 小时' : '预计新增 / 小时'), 1),
                  _cache[29] || (_cache[29] = _createElementVNode("th", null, "每 GiB 时魔", -1)),
                  (tab.value === 'pending')
                    ? (_openBlock(), _createElementBlock("th", _hoisted_23, "进度"))
                    : _createCommentVNode("", true),
                  (candidateTab.value || seedTab.value)
                    ? (_openBlock(), _createElementBlock("th", _hoisted_24, "操作"))
                    : _createCommentVNode("", true)
                ])
              ]),
              _createElementVNode("tbody", null, [
                (_openBlock(true), _createElementBlock(_Fragment, null, _renderList(visible.value, (r, index) => {
                  return (_openBlock(), _createElementBlock(_Fragment, {
                    key: `${r.id}/${r.group || ''}`
                  }, [
                    (r.group && r.group !== visible.value[index - 1]?.group)
                      ? (_openBlock(), _createElementBlock("tr", _hoisted_25, [
                          _createElementVNode("th", {
                            colspan: columns.value,
                            scope: "rowgroup"
                          }, _toDisplayString(r.group), 9, _hoisted_26)
                        ]))
                      : _createCommentVNode("", true),
                    _createElementVNode("tr", null, [
                      (candidateTab.value)
                        ? (_openBlock(), _createElementBlock("td", _hoisted_27, [
                            _createVNode(_component_VCheckbox, {
                              modelValue: checked.value,
                              "onUpdate:modelValue": _cache[14] || (_cache[14] = $event => ((checked).value = $event)),
                              value: r.id,
                              "aria-label": '选择 ' + r.title,
                              disabled: !ready.value || adding.value,
                              "hide-details": ""
                            }, null, 8, ["modelValue", "value", "aria-label", "disabled"])
                          ]))
                        : _createCommentVNode("", true),
                      (seedTab.value && qb.value.qb)
                        ? (_openBlock(), _createElementBlock("td", _hoisted_28, [
                            _createVNode(_component_VCheckbox, {
                              "model-value": seedChecked(r),
                              "aria-label": '选择 ' + r.title,
                              disabled: !canSelectSeeds.value || !r.qb?.deletable,
                              "hide-details": "",
                              "onUpdate:modelValue": $event => (checkSeeds([r.id], $event))
                            }, null, 8, ["model-value", "aria-label", "disabled", "onUpdate:modelValue"])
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
                              default: _withCtx(() => [...(_cache[30] || (_cache[30] = [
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
                              default: _withCtx(() => [...(_cache[31] || (_cache[31] = [
                                _createTextVNode("曾手动移除", -1)
                              ]))]),
                              _: 1
                            }))
                          : _createCommentVNode("", true),
                        (seedTab.value && pruneIds.value.has(r.id))
                          ? (_openBlock(), _createBlock(_component_VChip, {
                              key: 2,
                              class: "ma-1",
                              size: "small"
                            }, {
                              default: _withCtx(() => [...(_cache[32] || (_cache[32] = [
                                _createTextVNode("拟淘汰", -1)
                              ]))]),
                              _: 1
                            }))
                          : _createCommentVNode("", true)
                      ]),
                      _createElementVNode("td", {
                        class: "text-no-wrap",
                        title: `${_unref(formatNumber)(r.size, 0)} B`
                      }, _toDisplayString(_unref(formatBytes)(r.size)), 9, _hoisted_29),
                      _createElementVNode("td", null, _toDisplayString(_unref(formatNumber)(r.age, 1)), 1),
                      _createElementVNode("td", null, _toDisplayString(r.seeders ?? '—'), 1),
                      (candidateTab.value)
                        ? (_openBlock(), _createElementBlock("td", _hoisted_30, [
                            _createVNode(_component_VChip, {
                              size: "small",
                              color: r.free ? 'success' : undefined
                            }, {
                              default: _withCtx(() => [
                                _createTextVNode(_toDisplayString(r.free ? '免费' : '非免费'), 1)
                              ]),
                              _: 2
                            }, 1032, ["color"])
                          ]))
                        : _createCommentVNode("", true),
                      (seedTab.value)
                        ? (_openBlock(), _createElementBlock("td", _hoisted_31, [
                            (_openBlock(true), _createElementBlock(_Fragment, null, _renderList(r.qb?.tags ?? [], (tag) => {
                              return (_openBlock(), _createBlock(_component_VChip, {
                                key: tag,
                                class: "ma-1",
                                size: "small",
                                variant: r.qb?.matched ? 'tonal' : 'outlined'
                              }, {
                                default: _withCtx(() => [
                                  _createTextVNode(_toDisplayString(tag), 1)
                                ]),
                                _: 2
                              }, 1032, ["variant"]))
                            }), 128)),
                            (r.qb?.verify_state === 'verify_abandoned')
                              ? (_openBlock(), _createElementBlock("span", {
                                  key: 0,
                                  class: "text-caption",
                                  title: r.qb.verify_reason
                                }, " 已放弃核验，请检查下载器 ", 8, _hoisted_32))
                              : (r.qb?.can_match)
                                ? (_openBlock(), _createElementBlock("span", _hoisted_33, _toDisplayString(r.qb.hint && !r.qb.tags.length ? '无标签 · 待核验' : '待核验'), 1))
                                : (!r.qb?.tags?.length)
                                  ? (_openBlock(), _createElementBlock("span", _hoisted_34, _toDisplayString(r.qb?.matched ? '无标签' : '—'), 1))
                                  : _createCommentVNode("", true)
                          ]))
                        : _createCommentVNode("", true),
                      _createElementVNode("td", null, _toDisplayString(_unref(formatNumber)(r.gain, 6)), 1),
                      _createElementVNode("td", null, _toDisplayString(_unref(formatNumber)(r.density, 6)), 1),
                      (tab.value === 'pending')
                        ? (_openBlock(), _createElementBlock("td", _hoisted_35, _toDisplayString(r.progress == null ? '待确认' : _unref(formatNumber)(r.progress * 100, 1) + '%'), 1))
                        : _createCommentVNode("", true),
                      (candidateTab.value)
                        ? (_openBlock(), _createElementBlock("td", _hoisted_36, [
                            _createVNode(_component_VBtn, {
                              size: "small",
                              variant: "text",
                              disabled: !ready.value || adding.value || syncing.value,
                              onClick: $event => (openAdd([r.id]))
                            }, {
                              default: _withCtx(() => [...(_cache[33] || (_cache[33] = [
                                _createTextVNode("添加", -1)
                              ]))]),
                              _: 1
                            }, 8, ["disabled", "onClick"])
                          ]))
                        : _createCommentVNode("", true),
                      (seedTab.value)
                        ? (_openBlock(), _createElementBlock("td", _hoisted_37, [
                            (r.qb?.deletable)
                              ? (_openBlock(), _createBlock(_component_VBtn, {
                                  key: 0,
                                  size: "small",
                                  color: "error",
                                  variant: "text",
                                  disabled: !canRemoveSeeds.value,
                                  onClick: $event => (openRemoval([r]))
                                }, {
                                  default: _withCtx(() => [...(_cache[34] || (_cache[34] = [
                                    _createTextVNode("移除", -1)
                                  ]))]),
                                  _: 1
                                }, 8, ["disabled", "onClick"]))
                              : (r.qb?.can_match)
                                ? (_openBlock(), _createBlock(_component_VBtn, {
                                    key: 1,
                                    size: "small",
                                    variant: "text",
                                    loading: matching.value === r.id,
                                    disabled: seedActionsBusy.value,
                                    onClick: $event => (match(r))
                                  }, {
                                    default: _withCtx(() => [...(_cache[35] || (_cache[35] = [
                                      _createTextVNode("核验 qB", -1)
                                    ]))]),
                                    _: 1
                                  }, 8, ["loading", "disabled", "onClick"]))
                                : (qb.value.requires_sync && r.qb?.matched)
                                  ? (_openBlock(), _createElementBlock("span", _hoisted_38, "待同步"))
                                  : _createCommentVNode("", true)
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
            ? (_openBlock(), _createElementBlock("p", _hoisted_39, "暂无" + _toDisplayString(tabs[tab.value]) + "记录", 1))
            : _createCommentVNode("", true),
          (pages.value > 1)
            ? (_openBlock(), _createBlock(_component_VPagination, {
                key: 13,
                modelValue: page.value,
                "onUpdate:modelValue": _cache[15] || (_cache[15] = $event => ((page).value = $event)),
                length: pages.value
              }, null, 8, ["modelValue", "length"]))
            : _createCommentVNode("", true),
          _createVNode(_sfc_main$1, {
            rows: removeTarget.value?.rows,
            busy: removing.value,
            disabled: !canRemoveSeeds.value,
            progress: removalProgress.value,
            onClose: _cache[16] || (_cache[16] = $event => (removeTarget.value = null)),
            onRemove: remove
          }, null, 8, ["rows", "busy", "disabled", "progress"]),
          _createVNode(_component_VDialog, {
            "model-value": Boolean(addTarget.value),
            persistent: adding.value,
            "max-width": "520",
            "onUpdate:modelValue": _cache[19] || (_cache[19] = value => { if (!value) addTarget.value = null; })
          }, {
            default: _withCtx(() => [
              _createVNode(_component_VCard, { title: "添加候选种子" }, {
                default: _withCtx(() => [
                  _createVNode(_component_VCardText, null, {
                    default: _withCtx(() => [
                      _createElementVNode("p", _hoisted_40, "将 " + _toDisplayString(addTarget.value?.ids.length ?? 0) + " 个种子提交到 " + _toDisplayString(view.value.downloader) + "。", 1),
                      (addTarget.value?.paid)
                        ? (_openBlock(), _createBlock(_component_VAlert, {
                            key: 0,
                            type: "warning",
                            variant: "tonal",
                            class: "mb-3"
                          }, {
                            default: _withCtx(() => [
                              _createTextVNode(" 其中 " + _toDisplayString(addTarget.value.paid) + " 个非免费种子，下载可能计入站点下载量。 ", 1)
                            ]),
                            _: 1
                          }))
                        : _createCommentVNode("", true),
                      (view.value.qb)
                        ? (_openBlock(), _createBlock(_component_VTextField, {
                            key: 1,
                            modelValue: extraTags.value,
                            "onUpdate:modelValue": _cache[17] || (_cache[17] = $event => ((extraTags).value = $event)),
                            label: "qB 标签",
                            variant: "outlined",
                            hint: "用逗号分隔，可留空",
                            "persistent-hint": "",
                            disabled: adding.value
                          }, null, 8, ["modelValue", "disabled"]))
                        : _createCommentVNode("", true)
                    ]),
                    _: 1
                  }),
                  _createVNode(_component_VCardActions, null, {
                    default: _withCtx(() => [
                      _createVNode(_component_VSpacer),
                      _createVNode(_component_VBtn, {
                        disabled: adding.value,
                        onClick: _cache[18] || (_cache[18] = $event => (addTarget.value = null))
                      }, {
                        default: _withCtx(() => [...(_cache[36] || (_cache[36] = [
                          _createTextVNode("取消", -1)
                        ]))]),
                        _: 1
                      }, 8, ["disabled"]),
                      _createVNode(_component_VBtn, {
                        color: "primary",
                        loading: adding.value,
                        onClick: add
                      }, {
                        default: _withCtx(() => [...(_cache[37] || (_cache[37] = [
                          _createTextVNode("确认添加", -1)
                        ]))]),
                        _: 1
                      }, 8, ["loading"])
                    ]),
                    _: 1
                  })
                ]),
                _: 1
              })
            ]),
            _: 1
          }, 8, ["model-value", "persistent"])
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
