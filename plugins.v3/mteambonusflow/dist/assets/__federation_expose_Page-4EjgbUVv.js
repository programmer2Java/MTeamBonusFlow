import { importShared } from './__federation_fn_import-JrT3xvdd.js';

const {createElementVNode:_createElementVNode,toDisplayString:_toDisplayString,createTextVNode:_createTextVNode,resolveComponent:_resolveComponent,withCtx:_withCtx,createVNode:_createVNode,openBlock:_openBlock,createBlock:_createBlock,createCommentVNode:_createCommentVNode,createElementBlock:_createElementBlock,renderList:_renderList,Fragment:_Fragment} = await importShared('vue');


const _hoisted_1 = { class: "d-flex flex-wrap align-center ga-5 mb-4" };
const _hoisted_2 = { class: "text-h5" };
const _hoisted_3 = { class: "text-h5" };
const _hoisted_4 = { key: 1 };
const _hoisted_5 = { key: 2 };
const _hoisted_6 = {
  key: 3,
  class: "my-2"
};
const _hoisted_7 = {
  key: 4,
  class: "my-2"
};
const _hoisted_8 = { key: 0 };
const _hoisted_9 = { key: 0 };
const _hoisted_10 = {
  key: 5,
  class: "my-3"
};

const {ref,computed,onMounted,onUnmounted,watch} = await importShared('vue');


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
let timer;
const names = { seeds: '当前做种', ranked: '本轮入选', pending: '等待站点确认' };
const rows = computed(() => view.value[tab.value] || []);
const pages = computed(() => Math.max(1, Math.ceil(rows.value.length / 25)));
const visible = computed(() => rows.value.slice((page.value - 1) * 25, page.value * 25));
watch(tab, () => { page.value = 1; });
watch(pages, count => { page.value = Math.min(page.value, count); });
const fmt = (v, digits = 3) => v == null ? '—' : Number(v).toLocaleString('zh-CN', {maximumFractionDigits: digits});
async function load(manual = false) {
  if (loading.value) return
  loading.value = true;
  try {
    const base = 'plugin/MTeamBonusFlow/';
    view.value = manual ? await props.api.post(base + 'refresh', {}) : await props.api.get(base + 'status');
    error.value = '';
  } catch { error.value = '读取插件状态失败，请重试。'; }
  finally { loading.value = false; }
}
onMounted(() => { load(); timer = setInterval(() => load(), 30000); });
onUnmounted(() => clearInterval(timer));

return (_ctx, _cache) => {
  const _component_VBtn = _resolveComponent("VBtn");
  const _component_VAlert = _resolveComponent("VAlert");
  const _component_VTab = _resolveComponent("VTab");
  const _component_VTabs = _resolveComponent("VTabs");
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
              _cache[3] || (_cache[3] = _createElementVNode("small", null, "官方时魔 / 小时", -1)),
              _createElementVNode("div", _hoisted_2, _toDisplayString(fmt(view.value.hourly)), 1)
            ]),
            _createElementVNode("div", null, [
              _cache[4] || (_cache[4] = _createElementVNode("small", null, "魔力余额", -1)),
              _createElementVNode("div", _hoisted_3, _toDisplayString(fmt(view.value.balance)), 1)
            ]),
            _createElementVNode("div", null, [
              _cache[5] || (_cache[5] = _createElementVNode("small", null, "上次同步", -1)),
              _createElementVNode("div", null, _toDisplayString(view.value.synced ? new Date(view.value.synced).toLocaleString() : '尚未同步'), 1)
            ]),
            _createVNode(_component_VBtn, {
              loading: loading.value || view.value.busy,
              disabled: !view.value.enabled,
              onClick: _cache[0] || (_cache[0] = $event => (load(true)))
            }, {
              default: _withCtx(() => [...(_cache[6] || (_cache[6] = [
                _createTextVNode("立即同步并预览", -1)
              ]))]),
              _: 1
            }, 8, ["loading", "disabled"])
          ]),
          (error.value || view.value.error)
            ? (_openBlock(), _createBlock(_component_VAlert, {
                key: 0,
                type: "warning",
                class: "mb-3"
              }, {
                default: _withCtx(() => [
                  _createTextVNode(_toDisplayString(error.value || view.value.error), 1)
                ]),
                _: 1
              }))
            : _createCommentVNode("", true),
          (view.value.enabled === false)
            ? (_openBlock(), _createElementBlock("p", _hoisted_4, "在插件配置中选择 M-Team 站点并启用同步。"))
            : _createCommentVNode("", true),
          (view.value.enabled)
            ? (_openBlock(), _createElementBlock("p", _hoisted_5, _toDisplayString(view.value.auto ? '定时自动下载已开启' : '预览模式') + " · 公式 L " + _toDisplayString(fmt(view.value.scale)) + " " + _toDisplayString(view.value.scale_source), 1))
            : _createCommentVNode("", true),
          _createVNode(_component_VTabs, {
            modelValue: tab.value,
            "onUpdate:modelValue": _cache[1] || (_cache[1] = $event => ((tab).value = $event)),
            "show-arrows": ""
          }, {
            default: _withCtx(() => [
              (_openBlock(), _createElementBlock(_Fragment, null, _renderList(names, (name, key) => {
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
          (tab.value === 'ranked')
            ? (_openBlock(), _createElementBlock("p", _hoisted_6, "本轮扫描 " + _toDisplayString(view.value.scanned ?? '—') + " 个种子，" + _toDisplayString(view.value.eligible ?? '—') + " 个通过筛选。按每 GB 新增时魔逐个占用预算与名额。", 1))
            : _createCommentVNode("", true),
          (tab.value === 'seeds')
            ? (_openBlock(), _createElementBlock("p", _hoisted_7, "贡献表示停止该种预计减少的时魔。估算包含已核实的等级加成 " + _toDisplayString(fmt(view.value.class_rate ?? 0)) + "%，完整加成以官方时魔为准。", 1))
            : _createCommentVNode("", true),
          _createVNode(_component_VTable, { density: "compact" }, {
            default: _withCtx(() => [
              _createElementVNode("thead", null, [
                _createElementVNode("tr", null, [
                  _cache[7] || (_cache[7] = _createElementVNode("th", null, "种子", -1)),
                  _cache[8] || (_cache[8] = _createElementVNode("th", null, "体积（GiB）", -1)),
                  _cache[9] || (_cache[9] = _createElementVNode("th", null, "种龄（周）", -1)),
                  _cache[10] || (_cache[10] = _createElementVNode("th", null, "做种人数", -1)),
                  _createElementVNode("th", null, _toDisplayString(tab.value === 'seeds' ? '贡献 / 小时' : '预计新增 / 小时'), 1),
                  _cache[11] || (_cache[11] = _createElementVNode("th", null, "每 GB 时魔", -1)),
                  (tab.value === 'pending')
                    ? (_openBlock(), _createElementBlock("th", _hoisted_8, "进度"))
                    : _createCommentVNode("", true)
                ])
              ]),
              _createElementVNode("tbody", null, [
                (_openBlock(true), _createElementBlock(_Fragment, null, _renderList(visible.value, (r) => {
                  return (_openBlock(), _createElementBlock("tr", {
                    key: r.id
                  }, [
                    _createElementVNode("td", null, _toDisplayString(r.title), 1),
                    _createElementVNode("td", null, _toDisplayString(fmt(r.size / 1073741824, 2)), 1),
                    _createElementVNode("td", null, _toDisplayString(fmt(r.created == null ? null : (Date.parse(view.value.synced) / 1000 - r.created) / 604800, 1)), 1),
                    _createElementVNode("td", null, _toDisplayString(r.seeders ?? '—'), 1),
                    _createElementVNode("td", null, _toDisplayString(fmt(r.gain, 6)), 1),
                    _createElementVNode("td", null, _toDisplayString(fmt(r.density, 6)), 1),
                    (tab.value === 'pending')
                      ? (_openBlock(), _createElementBlock("td", _hoisted_9, _toDisplayString(r.progress == null ? '待确认' : fmt(r.progress * 100, 1) + '%'), 1))
                      : _createCommentVNode("", true)
                  ]))
                }), 128))
              ])
            ]),
            _: 1
          }),
          (!rows.value.length)
            ? (_openBlock(), _createElementBlock("p", _hoisted_10, "暂无" + _toDisplayString(names[tab.value]) + "记录", 1))
            : _createCommentVNode("", true),
          (pages.value > 1)
            ? (_openBlock(), _createBlock(_component_VPagination, {
                key: 6,
                modelValue: page.value,
                "onUpdate:modelValue": _cache[2] || (_cache[2] = $event => ((page).value = $event)),
                length: pages.value
              }, null, 8, ["modelValue", "length"]))
            : _createCommentVNode("", true)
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
