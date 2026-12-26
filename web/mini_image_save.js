import { app } from "../../scripts/app.js";

const NODE_CLASS = "mini_image_save";
const WIDGET_NAME = "文件名头";

app.registerExtension({
  name: "mini_nodes.imageSaveFilenamePrefix",
  async beforeRegisterNodeDef(nodeType, nodeData) {
    if (nodeData.name !== NODE_CLASS) return;

    const onNodeCreated = nodeType.prototype.onNodeCreated;
    nodeType.prototype.onNodeCreated = function () {
      const result = onNodeCreated?.apply(this, arguments);
      const widget = this.widgets?.find((w) => w.name === WIDGET_NAME);
      if (widget) {
        widget.serializeValue = () => {
          const graph = this.graph?.rootGraph ?? app.rootGraph;
          return graph && typeof widget.value === "string"
            ? window.comfyAPI.utils.applyTextReplacements(graph, widget.value)
            : widget.value;
        };
      }
      return result;
    };
  },
});
