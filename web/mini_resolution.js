import { app } from "../../scripts/app.js";

const NODE_CLASS = "mini_resolution";
const RATIO_WIDGET = "长宽比";
const CUSTOM_RATIO = "自定义宽高";
const LEVEL_WIDGET = "分辨率级别";
const STEP_WIDGET = "边长步进";
const WIDTH_WIDGET = "自定义宽度";
const HEIGHT_WIDGET = "自定义高度";

const STEP_HINTS = {
  "8": "宽高取整到 8 的倍数；Krea 2 常用（官方模板默认）",
  "16": "宽高取整到 16 的倍数；MOSS Image 必须为 16 的倍数",
  "32": "宽高取整到 32 的倍数；Qwen Image 2.1 建议使用，MiniMax H3 必须为 32 的倍数",
};

function setWidgetVisible(widget, visible) {
  if (!widget) return;
  if (!widget._miniOrig) {
    widget._miniOrig = {
      computeSize: widget.computeSize,
      draw: widget.draw,
      mouse: widget.mouse,
    };
  }
  widget.hidden = !visible;
  if (visible) {
    widget.computeSize = widget._miniOrig.computeSize;
    widget.draw = widget._miniOrig.draw;
    widget.mouse = widget._miniOrig.mouse;
  } else {
    widget.computeSize = () => [0, 0];
    widget.draw = () => {};
    widget.mouse = () => false;
  }
}

function updateResolutionWidgets(node) {
  const ratioWidget = node.widgets?.find((w) => w.name === RATIO_WIDGET);
  const isCustom = ratioWidget?.value === CUSTOM_RATIO;

  const stepWidget = node.widgets?.find((w) => w.name === STEP_WIDGET);
  setWidgetVisible(node.widgets?.find((w) => w.name === LEVEL_WIDGET), !isCustom);
  setWidgetVisible(stepWidget, !isCustom);
  setWidgetVisible(node.widgets?.find((w) => w.name === WIDTH_WIDGET), isCustom);
  setWidgetVisible(node.widgets?.find((w) => w.name === HEIGHT_WIDGET), isCustom);

  if (stepWidget) {
    stepWidget.tooltip = STEP_HINTS[String(stepWidget.value)] || "宽高各自取整到所选步进的整数倍。";
  }

  if (typeof node.computeSize === "function" && Array.isArray(node.size)) {
    const nextSize = node.computeSize();
    if (Array.isArray(nextSize) && nextSize.length >= 2) {
      node.size[1] = nextSize[1];
    }
  }
  node.setDirtyCanvas?.(true, true);
}

function addStepMenuHints(stepWidget) {
  const originalOnClick = stepWidget.onClick;
  if (typeof originalOnClick !== "function") return;
  stepWidget.onClick = function () {
    const before = new Set(document.querySelectorAll(".litecontextmenu"));
    const result = originalOnClick.apply(this, arguments);
    for (const menu of document.querySelectorAll(".litecontextmenu")) {
      if (before.has(menu)) continue;
      for (const entry of menu.querySelectorAll(".litemenu-entry")) {
        const value = entry.dataset?.value ?? entry.textContent?.trim();
        const hint = STEP_HINTS[String(value)];
        if (hint) entry.title = hint;
      }
    }
    return result;
  };
}

function hookResolutionNode(node) {
  if (node._miniResolutionHooked) return;
  node._miniResolutionHooked = true;

  for (const name of [RATIO_WIDGET, STEP_WIDGET]) {
    const widget = node.widgets?.find((w) => w.name === name);
    if (!widget) continue;
    const originalCallback = widget.callback;
    widget.callback = function () {
      const result = originalCallback?.apply(this, arguments);
      updateResolutionWidgets(node);
      return result;
    };
  }

  const stepWidget = node.widgets?.find((w) => w.name === STEP_WIDGET);
  if (stepWidget) addStepMenuHints(stepWidget);

  const originalWidgetChanged = node.onWidgetChanged;
  node.onWidgetChanged = function () {
    const result = originalWidgetChanged?.apply(this, arguments);
    updateResolutionWidgets(this);
    return result;
  };

  updateResolutionWidgets(node);
}

app.registerExtension({
  name: "mini_nodes.resolutionWidgets",
  async beforeRegisterNodeDef(nodeType, nodeData) {
    if (nodeData.name !== NODE_CLASS) return;

    const onNodeCreated = nodeType.prototype.onNodeCreated;
    nodeType.prototype.onNodeCreated = function () {
      const result = onNodeCreated?.apply(this, arguments);
      hookResolutionNode(this);
      requestAnimationFrame(() => updateResolutionWidgets(this));
      return result;
    };

    const onConfigure = nodeType.prototype.onConfigure;
    nodeType.prototype.onConfigure = function () {
      const result = onConfigure?.apply(this, arguments);
      hookResolutionNode(this);
      requestAnimationFrame(() => updateResolutionWidgets(this));
      return result;
    };
  },
});
