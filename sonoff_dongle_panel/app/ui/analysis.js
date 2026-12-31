// The box of the radio analysis: when the last one ended and its result, as saved. It starts nothing.
// window.panelAnalysis: the new values, from list.js.
(() => {
  const line = document.querySelector("#analysis [data-last]");
  window.panelAnalysis = ({ finished, level }) => {
    if (!finished) return line.replaceChildren(ANALYSIS.none);
    const when = new Date(finished * 1000).toLocaleString(ANALYSIS.lang, { dateStyle: "short", timeStyle: "short" });
    line.replaceChildren(ANALYSIS.finished.replace("{0}", when));
    if (!level) return; // done by a version that did not save the result
    const result = document.createElement("span");
    result.className = `light ${level}`;
    result.textContent = ANALYSIS.levels[level];
    line.append(" · ", result);
  };
  panelAnalysis(ANALYSIS.last);
})();
