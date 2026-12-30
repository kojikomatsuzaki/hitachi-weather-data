/* ==========================================
   Data vocabularies
========================================== */

const windDirectionNames = {
  N: "北", NNE: "北北東", NE: "北東", ENE: "東北東",
  E: "東", ESE: "東南東", SE: "南東", SSE: "南南東",
  S: "南", SSW: "南南西", SW: "南西", WSW: "西南西",
  W: "西", WNW: "西北西", NW: "北西", NNW: "北北西", CALM: "静穏",
};

const weatherNames = {
  0: "快晴", 1: "晴れ", 2: "薄曇り", 3: "曇り",
  10: "煙霧", 40: "霧", 50: "霧雨", 60: "雨",
  70: "にわか雨", 80: "雪", 85: "にわか雪", 88: "みぞれ", 90: "不明",
};

const chartElements = {
  temperature_c: { label: "気温", unit: "℃", minimumStep: 0.1 },
  relative_humidity_percent: { label: "相対湿度", unit: "%", minimumStep: 1, lowerLimit: 0, upperLimit: 100 },
  wind_speed_m_s: { label: "風速", unit: "m/s", minimumStep: 0.1, lowerLimit: 0 },
  station_pressure_hpa: { label: "現地気圧", unit: "hPa", minimumStep: 0.1 },
  precipitation_mm: { label: "降水量", unit: "mm", minimumStep: 0.1, lowerLimit: 0, includeZero: true },
};

const elementNames = {
  temperature_c: "気温",
  relative_humidity_percent: "相対湿度",
  precipitation_mm: "降水量",
  wind_speed_m_s: "風速",
  wind_direction: "風向",
  station_pressure_hpa: "現地気圧",
  sea_level_pressure_hpa: "海面気圧",
  weather_code: "天気",
  global_solar_radiation_mj_m2: "全天日射量",
  dew_point_temperature_c: "露点温度",
  sunshine_duration_h: "日照時間",
};


/* ==========================================
   Application state
========================================== */

const state = {
  stations: [],
  selectedStation: null,
  annualDatasets: [],
  availableDatasets: [],
  selectedDataset: null,
  datasetMetadata: {},
  sourceFormatIndex: {},
  sourceFormatMonth: {},
  observations: [],
  observationsByDateAndHour: new Map(),
  dailySummariesByDate: new Map(),
  availableDates: [],
  selectedDate: null,
  selectedHour: 12,
  selectedChartElement: "temperature_c",
};

const elements = {
  stationSelect: document.querySelector("#station-select"),
  yearSelect: document.querySelector("#year-select"),
  monthSelect: document.querySelector("#month-select"),
  dateSelect: document.querySelector("#date-select"),
  hourRange: document.querySelector("#hour-range"),
  hourOutput: document.querySelector("#hour-output"),
  selectedMoment: document.querySelector("#selected-moment"),
  loadingMessage: document.querySelector("#loading-message"),
  errorMessage: document.querySelector("#error-message"),
  observationGrid: document.querySelector("#observation-grid"),
  chartElementSelect: document.querySelector("#chart-element-select"),
  dailyChart: document.querySelector("#daily-chart"),
  dailyChartValueAxis: document.querySelector("#daily-chart-value-axis"),
  dailyChartScroll: document.querySelector("#daily-chart-scroll"),
  chartFrame: document.querySelector(".chart-frame"),
  chartTitle: document.querySelector("#chart-title"),
  chartDescription: document.querySelector("#chart-description"),
  chartEmptyMessage: document.querySelector("#chart-empty-message"),
  canonicalDataLink: document.querySelector("#canonical-data-link"),
  validationReportLink: document.querySelector("#validation-report-link"),
  availabilityMessage: document.querySelector("#availability-message"),
  availabilityMessageText: document.querySelector("#availability-message-text"),
  locationPeriodNote: document.querySelector("#location-period-note"),
  weatherLabel: document.querySelector("#weather-label"),
  sourceTitle: document.querySelector("#source-title"),
  officialSourceLink: document.querySelector("#official-source-link"),
  annualSummaryLinks: document.querySelector("#annual-summary-links"),
  annualYamlLink: document.querySelector("#annual-yaml-link"),
  annualJsonLink: document.querySelector("#annual-json-link"),
  annualLocationPeriodsNote: document.querySelector("#annual-location-periods-note"),
  detailPanel: document.querySelector(".detail-panel"),
  chartSection: document.querySelector(".daily-chart-section"),
  provenanceSection: document.querySelector(".provenance-section"),
};


/* ==========================================
   Data loading
========================================== */

async function fetchJson(path) {
  const response = await fetch(path, { cache: "no-cache" });
  if (!response.ok) throw new Error(`HTTP ${response.status}: ${path}`);
  return response.json();
}

// A station's annual summaries are deliberately separate from the month selector.
async function initializeApplication() {
  try {
    state.stations = await fetchJson("data/stations.json");
    // Format metadata is optional; a missing audit must never hide observations.
    try {
      state.sourceFormatIndex = await fetchJson("data/source-display-formats/index.json");
    } catch {
      state.sourceFormatIndex = {};
    }
    if (!state.stations.length) throw new Error("No stations are available");
    elements.stationSelect.replaceChildren();
    for (const station of state.stations) {
      elements.stationSelect.append(new Option(station.name_ja, station.id));
    }
    elements.stationSelect.addEventListener("change", selectStationFromControls);
    elements.yearSelect.addEventListener("change", async () => {
      populateMonthOptions(state.selectedDataset.month);
      await selectDatasetFromControls();
    });
    elements.monthSelect.addEventListener("change", selectDatasetFromControls);
    initializeControls();
    await selectStationFromControls();
  } catch (error) {
    showLoadError(error);
  }
}

function beginLoading() {
  for (const control of [elements.stationSelect, elements.yearSelect,
    elements.monthSelect, elements.dateSelect, elements.hourRange, elements.chartElementSelect]) {
    control.disabled = true;
  }
  elements.loadingMessage.hidden = false;
  elements.errorMessage.hidden = true;
  elements.observationGrid.hidden = true;
  elements.detailPanel.hidden = true;
  elements.chartSection.hidden = true;
  elements.provenanceSection.hidden = true;
  elements.availabilityMessage.hidden = true;
  elements.selectedMoment.textContent = "読み込み中です";
}

async function selectStationFromControls() {
  const station = state.stations.find((item) => item.id === elements.stationSelect.value);
  const previousDataset = state.selectedDataset;
  beginLoading();
  try {
    const datasets = await fetchJson(`data/${station.index_path}`);
    const months = datasets.filter((dataset) => Number.isInteger(dataset.month)
      && dataset.month >= 1 && dataset.month <= 12)
      .sort((first, second) => first.year - second.year || first.month - second.month);
    if (!months.length) throw new Error("No monthly datasets are available");
    state.selectedStation = station;
    state.availableDatasets = months;
    state.annualDatasets = datasets.filter((dataset) => dataset.document_type === "annual-workbook-summaries");
    state.selectedDataset = months.find((dataset) => dataset.year === previousDataset?.year
      && dataset.month === previousDataset?.month) ?? months.at(-1);
    const years = [...new Set(months.map((dataset) => dataset.year))];
    elements.yearSelect.replaceChildren(...years.map((year) => new Option(`${year}年`, String(year))));
    elements.yearSelect.value = String(state.selectedDataset.year);
    populateMonthOptions(state.selectedDataset.month);
    await loadSelectedDataset();
  } catch (error) {
    showLoadError(error);
  } finally {
    elements.stationSelect.disabled = false;
  }
}

async function loadSelectedDataset() {
  beginLoading();

  try {
    const documentData = await fetchJson(`data/${state.selectedStation.data_path_prefix}${state.selectedDataset.data_path}`);
    if (documentData.dataset.station_id !== state.selectedStation.id
      || documentData.dataset.year !== state.selectedDataset.year
      || documentData.dataset.month !== state.selectedDataset.month) {
      throw new Error("Dataset identity does not match selection");
    }
    state.datasetMetadata = documentData.dataset;
    state.sourceFormatMonth = await loadSourceFormatMonth(state.selectedStation.id, state.selectedDataset.year, state.selectedDataset.month);
    state.observations = documentData.observations;
    state.availableDates = [...new Set(state.observations.map((item) => item.source_date))];
    state.selectedDate = state.availableDates[0];
    state.observationsByDateAndHour.clear();
    state.dailySummariesByDate.clear();

    for (const observation of state.observations) {
      state.observationsByDateAndHour.set(
        `${observation.source_date}#${observation.source_hour}`,
        observation,
      );
    }
    for (const summary of documentData.daily_summaries ?? []) {
      state.dailySummariesByDate.set(summary.date, summary);
    }

    state.selectedHour = null;

    populateDateOptions();
    populateObservedHourOptions();
    updateProvenanceLinks();
    renderAvailabilityMessage();
    configureAvailableElements();
    elements.loadingMessage.hidden = true;
    elements.observationGrid.hidden = false;
    elements.chartSection.hidden = false;
    elements.provenanceSection.hidden = false;
    elements.dateSelect.disabled = false;
    elements.chartElementSelect.disabled = false;
    renderSelectedObservation();
  } catch (error) {
    showLoadError(error);
  } finally {
    elements.stationSelect.disabled = false;
    elements.yearSelect.disabled = false;
    elements.monthSelect.disabled = false;
  }
}

function populateMonthOptions(preferredMonth) {
  const selectedYear = Number(elements.yearSelect.value);
  const datasetsForYear = state.availableDatasets
    .filter((dataset) => dataset.year === selectedYear)
    .sort((first, second) => first.month - second.month);

  elements.monthSelect.replaceChildren();
  for (const dataset of datasetsForYear) {
    const option = document.createElement("option");
    option.value = String(dataset.month);
    option.textContent = `${dataset.month}月`;
    elements.monthSelect.append(option);
  }
  const selectedMonth = datasetsForYear.find((dataset) => dataset.month === preferredMonth)
    ?? datasetsForYear[0];
  elements.monthSelect.value = String(selectedMonth.month);
}

async function selectDatasetFromControls() {
  state.selectedDataset = state.availableDatasets.find(
    (dataset) => dataset.year === Number(elements.yearSelect.value)
      && dataset.month === Number(elements.monthSelect.value),
  );
  await loadSelectedDataset();
}

function showLoadError(error) {
  elements.loadingMessage.hidden = true;
  elements.errorMessage.hidden = false;
  elements.errorMessage.textContent = "観測データを読み込めませんでした。時間をおいて再度お試しください。";
  elements.selectedMoment.textContent = "読み込みに失敗しました";
  console.error(error);
}


/* ==========================================
   Controls
========================================== */

function initializeControls() {
  elements.dateSelect.addEventListener("change", (event) => {
    state.selectedDate = event.target.value;
    populateObservedHourOptions();
    renderSelectedObservation();
  });

  elements.hourRange.addEventListener("change", (event) => {
    state.selectedHour = Number(event.target.value);
    renderSelectedObservation();
  });

  elements.chartElementSelect.addEventListener("change", (event) => {
    state.selectedChartElement = event.target.value;
    renderDailyChart();
  });

  // A shared pixel-coordinate system keeps the fixed axis and scrolling
  // plot aligned when the device rotates or the viewport changes.
  const chartResizeObserver = new ResizeObserver(() => {
    if (state.selectedDate && !elements.chartSection.hidden) renderDailyChart();
  });
  chartResizeObserver.observe(elements.chartFrame);
}

/* ==========================================
   Observed times: never invent hourly slots
========================================== */
function populateObservedHourOptions() {
  const hours = [...new Set(state.observations
    .filter(item => item.source_date === state.selectedDate)
    .filter(item => Object.values(item.values ?? {}).some(value => value !== null && value !== undefined)
      || Object.values(item.flags ?? {}).some(flag => flag !== 'not_scheduled'))
    .map(item => Number(item.source_hour)))]
    .filter(Number.isFinite).sort((a, b) => a - b);
  elements.hourRange.replaceChildren();
  for (const hour of hours) {
    const option = document.createElement('option');
    option.value = String(hour);
    option.textContent = `${hour}時`;
    elements.hourRange.append(option);
  }
  if (hours.length) {
    state.selectedHour = hours.includes(state.selectedHour) ? state.selectedHour : hours[0];
    elements.hourRange.value = String(state.selectedHour);
    elements.hourRange.disabled = false;
  } else {
    const option = document.createElement('option');
    option.textContent = '時刻別の記録なし';
    elements.hourRange.append(option);
    elements.hourRange.disabled = true;
    state.selectedHour = null;
  }
}

function populateDateOptions() {
  elements.dateSelect.replaceChildren();
  for (const sourceDate of state.availableDates) {
    const option = document.createElement("option");
    option.value = sourceDate;
    option.textContent = formatJapaneseDate(sourceDate);
    elements.dateSelect.append(option);
  }
  elements.dateSelect.value = state.selectedDate;
}

function formatMonthRangeJa(months) {
  if (!Array.isArray(months) || !months.length) return "";
  const sorted = [...months].map(Number).filter(Number.isFinite).sort((a, b) => a - b);
  if (!sorted.length) return "";
  if (sorted.length === 1) return `${sorted[0]}月`;
  const contiguous = sorted.every((month, index) => index === 0 || month === sorted[index - 1] + 1);
  return contiguous
    ? `${sorted[0]}〜${sorted.at(-1)}月`
    : sorted.map((month) => `${month}月`).join("・");
}

function getSelectedLocationLabel() {
  const nameJa = state.selectedDataset?.location_period_name_ja;
  if (typeof nameJa === "string" && nameJa.trim()) return nameJa.trim();
  const periodId = state.selectedDataset?.location_period_id;
  if (typeof periodId === "string" && periodId.trim()) return periodId.trim();
  return null;
}

function updateProvenanceLinks() {
  const repositoryBaseUrl = "https://github.com/kojikomatsuzaki/hitachi-weather-data/blob/main/";
  elements.canonicalDataLink.href = repositoryBaseUrl + state.selectedDataset.yaml_path;
  elements.validationReportLink.href = repositoryBaseUrl + state.selectedDataset.report_path;
  elements.sourceTitle.textContent = `日立市天気相談所「${state.selectedStation.source_title_ja}」`;
  elements.officialSourceLink.href = state.selectedStation.source_url;

  const locationLabel = getSelectedLocationLabel();
  if (elements.locationPeriodNote) {
    if (locationLabel) {
      elements.locationPeriodNote.textContent = `観測地点：${locationLabel}`;
      elements.locationPeriodNote.hidden = false;
    } else {
      elements.locationPeriodNote.textContent = "";
      elements.locationPeriodNote.hidden = true;
    }
  }

  const annual = state.annualDatasets.find((dataset) => dataset.year === state.selectedDataset.year);
  elements.annualSummaryLinks.hidden = !annual;
  if (annual) {
    elements.annualYamlLink.href = repositoryBaseUrl + annual.yaml_path;
    elements.annualJsonLink.href = `data/${state.selectedStation.data_path_prefix}${annual.data_path}`;
  }
  if (elements.annualLocationPeriodsNote) {
    if (
      annual?.spans_multiple_location_periods === true
      && Array.isArray(annual.location_periods)
      && annual.location_periods.length > 1
    ) {
      const periodText = annual.location_periods
        .map((period) => {
          const range = formatMonthRangeJa(period.months);
          const name = period.name_ja || period.id;
          return range ? `${range}：${name}` : String(name);
        })
        .join("、");
      elements.annualLocationPeriodsNote.textContent =
        `※ この年の年次集計は複数の観測地点にまたがります（${periodText}）。`;
      elements.annualLocationPeriodsNote.hidden = false;
    } else {
      elements.annualLocationPeriodsNote.textContent = "";
      elements.annualLocationPeriodsNote.hidden = true;
    }
  }
}


/* ==========================================
   Observation rendering
========================================== */

function renderSelectedObservation() {
  const observation = state.observationsByDateAndHour.get(
    `${state.selectedDate}#${state.selectedHour}`,
  ) ?? { values: {}, flags: {} };

  const hourLabel = state.selectedHour === null ? "時刻別記録なし" : `${state.selectedHour}時`;
  elements.hourOutput.textContent = hourLabel;
  const locationLabel = getSelectedLocationLabel();
  const stationHeading = locationLabel
    ? `${state.selectedStation.name_ja}（${locationLabel}）`
    : state.selectedStation.name_ja;
  elements.selectedMoment.textContent = `${stationHeading} · ${formatJapaneseDate(state.selectedDate)} ${hourLabel}`;

  const displayValues = {
    ...observation.values,
    wind_direction: formatWindDirection(observation.values.wind_direction),
    weather_code: formatWeather(observation.values.weather_code),
  };
  const precipitationLayout = state.datasetMetadata.source_table_layouts?.precipitation_mm;
  if (precipitationLayout?.available_as === "daily_summary") {
    displayValues.precipitation_mm =
      state.dailySummariesByDate.get(state.selectedDate)?.precipitation?.total_mm;
  }

  for (const target of document.querySelectorAll("[data-value]")) {
    const elementId = target.dataset.value;
    const unavailable = isUnavailableForPeriod(elementId);
    const flag = observation.flags?.[elementId];
    const rawValue = observation.raw_values?.[elementId];
    // The daily-total precipitation fallback is not an hourly cell.
    const numberFormat = elementId === "precipitation_mm" && precipitationLayout?.available_as === "daily_summary"
      ? null : sourceObservationFormat(elementId, state.selectedDate, state.selectedHour);
    target.textContent = unavailable
      ? "原データに項目なし"
      : formatSourceValue(displayValues[elementId], flag, rawValue, numberFormat);
    if (numberFormat && Number.isFinite(displayValues[elementId])) {
      target.title = `原資料の表示書式：${numberFormat} ／ 保存値：${displayValues[elementId]}`;
    } else {
      target.removeAttribute("title");
    }
    const unit = target.parentElement?.querySelector(".unit");
    if (unit) unit.hidden = unavailable || displayValues[elementId] === null
      || displayValues[elementId] === undefined;
  }

  const precipitationNote = document.querySelector('[data-note="precipitation_mm"]');
  precipitationNote.textContent = precipitationLayout?.available_as === "daily_summary"
    ? "時刻別値はなく、この日の日合計を表示"
    : formatSourceFlag(observation.flags?.precipitation_mm);

  const weatherNote = document.querySelector('[data-note="weather_code"]');
  const weatherHour = state.datasetMetadata.observation_schedules?.weather_code?.[0];
  elements.weatherLabel.textContent = weatherHour ? `${weatherHour}時の天気` : "天気";
  weatherNote.textContent = state.selectedHour === weatherHour
    ? "原資料の天気表記から表示"
    : weatherHour ? `${weatherHour}時のみ記録` : "記録時刻を確認できません";

  renderDailyChart();
}

// Display precision is derived only from a reviewed, source-cell-verified
// sidecar. Unknown and General formats intentionally retain the stored value.
async function loadSourceFormatMonth(stationId, year, month) {
  const relative = state.sourceFormatIndex?.[`${stationId}/${year}`];
  if (relative !== `${stationId}/${year}.json`) return {};
  try {
    const metadata = await fetchJson(`data/source-display-formats/${relative}`);
    if (metadata.station_id !== stationId || metadata.year !== year) return {};
    return metadata.months?.[String(month)] ?? {};
  } catch {
    return {};
  }
}

function sourceObservationFormat(elementId, date, hour) {
  if (typeof date !== "string" || !Number.isInteger(hour) || hour < 1 || hour > 24) return null;
  const day = Number(date.slice(-2));
  if (!Number.isInteger(day) || day < 1 || day > 31) return null;
  const position = (day - 1) * 24 + hour - 1;
  const groups = state.sourceFormatMonth[elementId];
  if (!Array.isArray(groups)) return null;
  return groups.find(group => Array.isArray(group.ranges) &&
    group.ranges.some(([first, last]) => position >= first && position <= last))?.number_format ?? null;
}

function formatValue(value, numberFormat = null) {
  if (value === null || value === undefined) return "—";
  if (typeof value === "number" && Number.isFinite(value) &&
      typeof numberFormat === "string" && /^0(?:\.0{1,8})?$/.test(numberFormat)) {
    const digits = numberFormat.includes(".") ? numberFormat.split(".")[1].length : 0;
    return new Intl.NumberFormat("en-US", {
      useGrouping: false, minimumFractionDigits: digits, maximumFractionDigits: digits,
    }).format(value);
  }
  return String(value);
}

function formatSourceValue(value, flag, rawValue, numberFormat = null) {
  if (flag === "unrecognized_source_value") {
    return `「${String(rawValue)}」と原データに表記`;
  }
  if (flag === "source_blank" || flag === "source_whitespace") {
    return "元データに記載なし";
  }
  if (value === null || value === undefined) {
    return formatSourceFlag(flag) || formatValue(value);
  }
  return formatValue(value, numberFormat);
}

function formatWindDirection(code) {
  if (code === null || code === undefined) return null;
  const name = windDirectionNames[code] ?? code;
  return `${name}（${code}）`;
}

function formatWeather(code) {
  if (code === null || code === undefined) return null;
  return weatherNames[code] ?? `コード ${code}`;
}

function isUnavailableForPeriod(elementId) {
  return state.datasetMetadata.element_availability?.[elementId]?.status
    === "not_available_for_period";
}

function configureAvailableElements() {
  // City Hall retains its existing layout; other stations show only published elements.
  const isPrimary = state.selectedStation.id === "hitachi-city-hall";
  for (const card of document.querySelectorAll(".observation-card, .detail-values > div")) {
    const values = [...card.querySelectorAll("[data-value]")];
    card.hidden = !isPrimary && values.every((target) => isUnavailableForPeriod(target.dataset.value));
  }
  elements.detailPanel.hidden = !isPrimary
    && [...elements.detailPanel.querySelectorAll(".detail-values > div")].every((item) => item.hidden);
  for (const option of elements.chartElementSelect.options) {
    option.disabled = !isPrimary && isUnavailableForPeriod(option.value);
  }
  const selectedOption = elements.chartElementSelect.selectedOptions[0];
  if (selectedOption?.disabled) {
    state.selectedChartElement = [...elements.chartElementSelect.options].find((option) => !option.disabled).value;
    elements.chartElementSelect.value = state.selectedChartElement;
  }
}

function renderAvailabilityMessage() {
  const unavailableElements = Object.entries(
    state.datasetMetadata.element_availability ?? {},
  ).filter(([, details]) => details.status === "not_available_for_period");

  const sourceTableMessages = [];
  const sourceTableLayouts = state.datasetMetadata.source_table_layouts ?? {};
  if (sourceTableLayouts.precipitation_mm?.status === "no_hourly_values_in_month") {
    sourceTableMessages.push("降水量は時刻別欄が空白のため、日合計を表示します");
  }
  if (sourceTableLayouts.sea_level_pressure_hpa?.status === "no_values_in_month") {
    sourceTableMessages.push("海面気圧は表がありますが、この月の値はありません");
  }

  if (!unavailableElements.length && !sourceTableMessages.length) {
    elements.availabilityMessage.hidden = true;
    elements.availabilityMessageText.textContent = "";
    return;
  }

  const names = unavailableElements.map(([elementId]) => elementNames[elementId] ?? elementId);
  const messages = [];
  if (names.length) {
    messages.push(
      `${names.join("・")}は、この年の公開資料に収録されていません。欠測値とは区別しています`,
    );
  }
  messages.push(...sourceTableMessages);
  elements.availabilityMessageText.textContent = `${messages.join("。")}。`;
  elements.availabilityMessage.hidden = false;
}

function formatSourceFlag(flag) {
  const flagLabels = {
    source_missing: "欠測",
    not_scheduled: "観測予定なし",
    source_blank: "元データに記載なし",
    source_whitespace: "元データに記載なし",
    source_dash: "原資料では「-」",
    source_triple_asterisk: "原資料では「***」",
    unrecognized_source_value: "原データの未解釈表記",
  };
  return flagLabels[flag] ?? "";
}

function formatJapaneseDate(sourceDate) {
  const [year, month, day] = sourceDate.split("-").map(Number);
  const date = new Date(year, month - 1, day);
  const weekday = new Intl.DateTimeFormat("ja-JP", { weekday: "short" }).format(date);
  return `${year}年${month}月${day}日（${weekday}）`;
}


/* ==========================================
   Daily SVG chart
========================================== */

function renderDailyChart() {
  const elementDefinition = chartElements[state.selectedChartElement];
  const dailyObservations = state.observations.filter(
    (item) => item.source_date === state.selectedDate,
  );
  const points = dailyObservations
    .map((item) => ({
      hour: item.source_hour,
      value: item.values[state.selectedChartElement],
    }))
    .filter((point) => Number.isFinite(point.value));

  for (const svg of [elements.dailyChartValueAxis, elements.dailyChart]) {
    svg.querySelectorAll("g").forEach((group) => group.remove());
  }
  elements.chartTitle.textContent = `${formatJapaneseDate(state.selectedDate)}の${elementDefinition.label}`;
  elements.chartDescription.textContent = `原資料に記録された時刻の${elementDefinition.label}を${elementDefinition.unit}で示します。`;

  if (points.length === 0) {
    elements.chartEmptyMessage.hidden = false;
    elements.dailyChartScroll.hidden = true;
    elements.dailyChartValueAxis.setAttribute("hidden", "");
    return;
  }
  elements.chartEmptyMessage.hidden = true;
  elements.dailyChartScroll.hidden = false;
  elements.dailyChartValueAxis.removeAttribute("hidden");

  const height = 300;
  const axis = createNiceValueAxis(points.map((point) => point.value), elementDefinition);
  const tickLabels = axis.ticks.map((value) => `${formatAxisValue(value, axis.step)} ${elementDefinition.unit}`);
  // Reserve space for the longest label, including its sign and unit.
  const labelWidth = Math.max(...tickLabels.map((label) => label.length)) * 9;
  const axisWidth = Math.max(84, labelWidth + 20);
  elements.dailyChartValueAxis.setAttribute("width", axisWidth);
  // Reading the viewport after sizing the axis lets desktop charts fill
  // the available space without stretching labels or markers.
  const width = Math.max(600, elements.dailyChartScroll.clientWidth || 0);
  elements.dailyChart.setAttribute("width", width);
  elements.chartDescription.textContent += ` 値軸は${tickLabels[0]}から${tickLabels.at(-1)}までです。`;
  const margin = { top: 28, right: 28, bottom: 46, left: 12 };
  const plotWidth = width - margin.left - margin.right;
  const plotHeight = height - margin.top - margin.bottom;

  const x = (hour) => margin.left + ((hour - 1) / 23) * plotWidth;
  const y = (value) => margin.top + ((axis.maximum - value) / (axis.maximum - axis.minimum)) * plotHeight;
  const chartGroup = createSvgElement("g");
  const axisGroup = createSvgElement("g");

  for (const [index, gridValue] of axis.ticks.entries()) {
    const gridY = y(gridValue);
    chartGroup.append(createSvgElement("line", {
      x1: 0, y1: gridY, x2: width - margin.right, y2: gridY,
      class: "chart-grid-line",
    }));
    const label = createSvgElement("text", {
      x: axisWidth - 8, y: gridY + 4, "text-anchor": "end", class: "chart-axis-label",
    });
    label.textContent = tickLabels[index];
    axisGroup.append(label);
    axisGroup.append(createSvgElement("line", {
      x1: axisWidth - 4, y1: gridY, x2: axisWidth, y2: gridY,
      class: "chart-grid-line",
    }));
  }

  for (const hour of [1, 6, 12, 18, 24]) {
    const label = createSvgElement("text", {
      x: x(hour), y: height - 16, "text-anchor": "middle", class: "chart-axis-label",
    });
    label.textContent = `${hour}時`;
    chartGroup.append(label);
  }

  const contiguousSegments = splitIntoContiguousSegments(points);
  for (const segment of contiguousSegments) {
    if (segment.length > 1) {
      chartGroup.append(createSvgElement("polyline", {
        points: segment.map((point) => `${x(point.hour)},${y(point.value)}`).join(" "),
        class: "chart-line",
      }));
    }
  }

  for (const point of points) {
    const isSelected = point.hour === state.selectedHour;
    const circle = createSvgElement("circle", {
      cx: x(point.hour), cy: y(point.value), r: isSelected ? 6 : 3.5,
      class: isSelected ? "chart-point chart-point--selected" : "chart-point",
    });
    const title = createSvgElement("title");
    const sourceFormat = sourceObservationFormat(state.selectedChartElement, state.selectedDate, point.hour);
    title.textContent = `${point.hour}時：${formatValue(point.value, sourceFormat)} ${elementDefinition.unit}`;
    circle.append(title);
    chartGroup.append(circle);
  }

  elements.dailyChartValueAxis.append(axisGroup);
  elements.dailyChart.append(chartGroup);
}

function splitIntoContiguousSegments(points) {
  const segments = [];
  let currentSegment = [];
  for (const point of points) {
    const previousPoint = currentSegment.at(-1);
    if (previousPoint && point.hour !== previousPoint.hour + 1) {
      segments.push(currentSegment);
      currentSegment = [];
    }
    currentSegment.push(point);
  }
  if (currentSegment.length) segments.push(currentSegment);
  return segments;
}

/* ==========================================
   Readable value axes
========================================== */

// Use 1, 2, 2.5 and 5 times powers of ten instead of dividing
// arbitrary padded extrema into equal parts.
function chooseNiceAxisStep(desiredStep) {
  const magnitude = 10 ** Math.floor(Math.log10(desiredStep));
  return [1, 2, 2.5, 5, 10]
    .map((multiplier) => Number((multiplier * magnitude).toPrecision(12)))
    .find((step) => step >= desiredStep * (1 - 1e-12));
}

function axisDecimalPlaces(step) {
  const wholePlaces = Math.max(0, -Math.floor(Math.log10(step)));
  const scaledStep = step * 10 ** wholePlaces;
  return Math.abs(scaledStep - Math.round(scaledStep)) < 1e-9
    ? wholePlaces
    : wholePlaces + 1;
}

function formatAxisValue(value, step) {
  // Number conversion removes unnecessary trailing zeros and negative zero.
  return String(Number(value.toFixed(axisDecimalPlaces(step))));
}

function createNiceValueAxis(values, definition) {
  const observedMinimum = Math.min(...values);
  const observedMaximum = Math.max(...values);
  let lower = observedMinimum;
  let upper = observedMaximum;

  // Keep a meaningful range even when the observations are constant.
  const minimumSpan = 4 * definition.minimumStep;
  if (upper - lower < minimumSpan) {
    const center = (lower + upper) / 2;
    lower = center - minimumSpan / 2;
    upper = center + minimumSpan / 2;
  }

  // Physical limits guide the display, never the source values.
  // Out-of-range observations must remain visible for quality review.
  const validLower = definition.lowerLimit === undefined
    || observedMinimum >= definition.lowerLimit;
  const validUpper = definition.upperLimit === undefined
    || observedMaximum <= definition.upperLimit;
  const lowerLimit = validLower && validUpper ? definition.lowerLimit : undefined;
  const upperLimit = validLower && validUpper ? definition.upperLimit : undefined;
  if (lowerLimit !== undefined && lower < lowerLimit) {
    upper += lowerLimit - lower;
    lower = lowerLimit;
  }
  if (upperLimit !== undefined && upper > upperLimit) {
    lower -= upper - upperLimit;
    upper = upperLimit;
  }
  if (definition.includeZero) {
    lower = Math.min(lower, 0);
    upper = Math.max(upper, 0);
  }

  const step = chooseNiceAxisStep(Math.max((upper - lower) / 5, definition.minimumStep));
  const decimals = axisDecimalPlaces(step);
  const tickAt = (index) => Number((index * step).toFixed(decimals));
  let first = Math.floor(lower / step + 1e-10);
  let last = Math.ceil(upper / step - 1e-10);
  // Do not round an actual observation outside the plotted range.
  if (tickAt(first) > observedMinimum) first -= 1;
  if (tickAt(last) < observedMaximum) last += 1;

  const ticks = [];
  for (let index = first; index <= last; index += 1) {
    ticks.push(tickAt(index));
  }
  return { minimum: ticks[0], maximum: ticks.at(-1), step, ticks };
}

function createSvgElement(tagName, attributes = {}) {
  const element = document.createElementNS("http://www.w3.org/2000/svg", tagName);
  for (const [name, value] of Object.entries(attributes)) {
    element.setAttribute(name, value);
  }
  return element;
}


/* ==========================================
   Start application
========================================== */

initializeApplication();
