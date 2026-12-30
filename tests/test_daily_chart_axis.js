/* Run with: node --test tests/test_daily_chart_axis.js
   The actual browser script is evaluated without starting network requests. */
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");
const { test } = require("node:test");

function createElement(tagName) {
  return {
    tagName, children: [], attributes: {}, textContent: "",
    append(child) { this.children.push(child); child.remove = () => { this.children = this.children.filter(node => node !== child); }; },
    setAttribute(name, value) { this.attributes[name] = value; },
    removeAttribute(name) { delete this.attributes[name]; },
    querySelectorAll(tag) { return this.children.filter(node => node.tagName === tag); },
  };
}

const context = vm.createContext({
  document: {
    querySelector: (selector) => createElement(selector),
    createElementNS: (_, tagName) => createElement(tagName),
  },
});
const source = fs.readFileSync(path.join(__dirname, "../docs/app.js"), "utf8");
assert.match(source, /initializeApplication\(\);\s*$/);
vm.runInContext(source.replace(/initializeApplication\(\);\s*$/, ""), context);
const evaluate = (code) => vm.runInContext(code, context);
const axisFor = (values, key) => JSON.parse(JSON.stringify(evaluate(
  `createNiceValueAxis(${JSON.stringify(values)}, chartElements.${key})`,
)));

test("readable ticks for representative daily observations", () => {
  assert.deepEqual(axisFor([0.3, 13.4], "temperature_c").ticks, [0, 5, 10, 15]);
  assert.deepEqual(axisFor([56, 99], "relative_humidity_percent").ticks, [50, 60, 70, 80, 90, 100]);
  assert.deepEqual(axisFor([0.1, 1.4], "wind_speed_m_s").ticks, [0, 0.5, 1, 1.5]);
  assert.deepEqual(axisFor([0.1, 1.3], "wind_speed_m_s").ticks, [0, 0.25, 0.5, 0.75, 1, 1.25, 1.5]);
  assert.deepEqual(axisFor([1000.1, 1001.1], "station_pressure_hpa").ticks, [1000, 1000.2, 1000.4, 1000.6, 1000.8, 1001, 1001.2]);
});

test("all observations remain inside a non-degenerate axis with evenly spaced ticks", () => {
  const cases = [
    [[-12, -7, -1], "temperature_c"],
    [[-0.2, 0.2], "temperature_c"],
    [[0, 100], "relative_humidity_percent"],
    [[100], "relative_humidity_percent"],
    [[0], "relative_humidity_percent"],
    [[0, 0], "wind_speed_m_s"],
    [[3], "wind_speed_m_s"],
    [[0], "precipitation_mm"],
    [[5, 6], "precipitation_mm"],
    [[1001.2], "station_pressure_hpa"],
    [[-0.3, 0.7], "wind_speed_m_s"],
    [[99, 103], "relative_humidity_percent"],
    [[-1, 98], "relative_humidity_percent"],
    [[0.10000000001, 0.10000000002], "wind_speed_m_s"],
  ];
  for (const [values, key] of cases) {
    const axis = axisFor(values, key);
    assert.ok(axis.minimum <= Math.min(...values));
    assert.ok(axis.maximum >= Math.max(...values));
    assert.ok(axis.maximum > axis.minimum);
    for (let i = 1; i < axis.ticks.length; i++) {
      assert.ok(Math.abs(axis.ticks[i] - axis.ticks[i - 1] - axis.step) < 1e-9);
    }
    if (key === "relative_humidity_percent" && values.every(v => v >= 0 && v <= 100)) {
      assert.ok(axis.minimum >= 0 && axis.maximum <= 100);
    }
    if (["precipitation_mm", "wind_speed_m_s"].includes(key) && values.every(v => v >= 0)) {
      assert.ok(axis.minimum >= 0);
    }
  }
  assert.equal(axisFor([5, 6], "precipitation_mm").minimum, 0);
});

test("labels omit unnecessary zeroes without losing quarter steps", () => {
  assert.equal(evaluate("formatAxisValue(1, 0.25)"), "1");
  assert.equal(evaluate("formatAxisValue(0.25, 0.25)"), "0.25");
  assert.equal(evaluate("formatAxisValue(0.5, 0.25)"), "0.5");
  assert.equal(evaluate("formatAxisValue(-0, 0.1)"), "0");
});

test("SVG uses readable ticks, preserves raw values, and does not bridge missing hours", () => {
  evaluate(`
    state.selectedDate = "2025-01-01";
    state.selectedChartElement = "wind_speed_m_s";
    state.observations = [
      {source_date: state.selectedDate, source_hour: 1, values: {wind_speed_m_s: 0.1}},
      {source_date: state.selectedDate, source_hour: 2, values: {wind_speed_m_s: 0.3}},
      {source_date: state.selectedDate, source_hour: 3, values: {wind_speed_m_s: null}},
      {source_date: state.selectedDate, source_hour: 4, values: {wind_speed_m_s: 1.3}},
    ];
    renderDailyChart();
  `);
  const children = evaluate("elements.dailyChart.children.at(-1).children");
  const axisChildren = evaluate("elements.dailyChartValueAxis.children.at(-1).children");
  const labels = axisChildren.filter(node => node.tagName === "text");
  assert.ok(children.every(node => !node.textContent.endsWith("m/s")));
  const gridLines = children.filter(node => node.tagName === "line");
  assert.equal(labels.length, gridLines.length);
  labels.forEach((label, index) => assert.ok(Math.abs(label.attributes.y - 4 - gridLines[index].attributes.y1) < 1e-9));
  assert.deepEqual(Array.from(labels, node => node.textContent), ["0 m/s", "0.25 m/s", "0.5 m/s", "0.75 m/s", "1 m/s", "1.25 m/s", "1.5 m/s"]);
  for (const label of labels) {
    assert.ok(label.attributes.x >= label.textContent.length * 9 + 12);
  }
  const points = children.filter(node => node.tagName === "circle");
  assert.equal(points.length, 3);
  assert.equal(points[2].children[0].textContent, "4時：1.3 m/s");
  assert.equal(children.filter(node => node.tagName === "polyline").length, 1);
  evaluate("state.observations = []; renderDailyChart();");
  assert.equal(evaluate("elements.chartEmptyMessage.hidden"), false);
  assert.equal(evaluate("elements.dailyChartValueAxis.attributes.hidden"), "");
  assert.equal(evaluate("elements.dailyChartScroll.hidden"), true);
});

test("fixed axis stays outside the scroll viewport and the plot fits wider screens", () => {
  const html = fs.readFileSync(path.join(__dirname, "../docs/index.html"), "utf8");
  assert.match(html, /<svg id="daily-chart-value-axis"[^>]*><\/svg>\s*<div id="daily-chart-scroll"[^>]*>\s*<svg id="daily-chart"/);
  evaluate(`
    state.observations = [
      {source_date: state.selectedDate, source_hour: 1, values: {wind_speed_m_s: 0.1}},
      {source_date: state.selectedDate, source_hour: 24, values: {wind_speed_m_s: 1.3}},
    ];
    elements.dailyChartScroll.clientWidth = 200;
    renderDailyChart();
  `);
  assert.equal(evaluate("elements.dailyChart.attributes.width"), 600);
  const axisWidth = evaluate("elements.dailyChartValueAxis.attributes.width");
  evaluate("elements.dailyChartScroll.clientWidth = 900; renderDailyChart();");
  assert.equal(evaluate("elements.dailyChart.attributes.width"), 900);
  assert.equal(evaluate("elements.dailyChartValueAxis.attributes.width"), axisWidth);
  assert.equal(evaluate("elements.dailyChartValueAxis.children.length"), 1);
  assert.equal(evaluate("elements.dailyChart.children.length"), 1);
});

test("source number formats apply only to verified hourly cells", () => {
  const sourceFormats = JSON.parse(fs.readFileSync(path.join(__dirname,
    "../docs/data/source-display-formats/motoyama/2011.json"), "utf8"));
  evaluate(`state.sourceFormatMonth = ${JSON.stringify(sourceFormats.months["6"])}`);
  assert.equal(evaluate('sourceObservationFormat("temperature_c", "2011-06-01", 1)'), "0.0");
  assert.equal(evaluate('formatValue(7.769999980926514, "0.0")'), "7.8");
  assert.equal(evaluate('formatValue(12, "0.0")'), "12.0");
  assert.equal(evaluate('formatValue(-7.75, "0.0")'), "-7.8");
  assert.equal(evaluate('sourceObservationFormat("temperature_c", "2011-06-02", 18)'), null);
  assert.equal(evaluate('sourceObservationFormat("precipitation_mm", "2011-06-01", 1)'), null);
  assert.equal(evaluate('formatValue(7.769999980926514, "General")'), "7.769999980926514");
  assert.equal(evaluate('formatValue(7.769999980926514, null)'), "7.769999980926514");
  assert.equal(evaluate('formatSourceValue(null, "source_blank", null, "0.0")'), "元データに記載なし");
  evaluate('state.sourceFormatMonth = {}');
});
