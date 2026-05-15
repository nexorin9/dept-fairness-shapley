/**
 * 因子贡献条形图绘制模块
 */

const FACTOR_SOLID_COLORS = {
  'bed_size': '#667eea',
  'talent_structure': '#f5576c',
  'workload': '#00f2fe',
  'risk_factor': '#fee140',
  'turnover_rate': '#a8edea',
  'night_shift': '#d299c2'
};

/**
 * 渲染因子贡献条形图
 * @param {string} containerId - 容器 ID
 * @param {Object} shapleyValues - Shapley 值字典
 * @param {Object} contributions - 贡献字典 {factor: {absolute, percentage}}
 */
function renderBarChart(containerId, shapleyValues, contributions) {
  const container = document.getElementById(containerId);
  if (!container) return;

  const entries = Object.entries(shapleyValues);
  const maxValue = Math.max(...entries.map(([, v]) => v), 0.001);

  // 按值排序
  const sorted = [...entries].sort((a, b) => b[1] - a[1]);

  const labels = (typeof FACTOR_LABELS_CN !== 'undefined') ? FACTOR_LABELS_CN : {};

  let html = '';
  for (const [factor, value] of sorted) {
    const pct = contributions[factor]?.percentage || 0;
    const colorClass = factor.replace(/[^a-z_]/gi, '_').toLowerCase();
    const color = FACTOR_SOLID_COLORS[factor] || '#667eea';
    const label = labels[factor] || factor;
    const widthPct = (value / maxValue) * 100;

    html += `
      <div class="factor-bar">
        <div class="factor-label">
          <span class="factor-name">${label}</span>
          <span class="factor-value">${value.toFixed(4)} (${pct.toFixed(1)}%)</span>
        </div>
        <div class="bar-track">
          <div class="bar-fill ${colorClass}" style="width: ${widthPct}%; background: ${color};"></div>
        </div>
      </div>
    `;
  }

  container.innerHTML = html;
}

/**
 * 渲染科室对比条形图
 * @param {string} containerId - 容器 ID
 * @param {Array} depts - 科室名称数组
 * @param {Object} results - 结果字典 {dept_name: {total_score, shapley_values}}
 */
function renderComparisonBars(containerId, depts, results) {
  const container = document.getElementById(containerId);
  if (!container) return;

  // 收集所有因子
  const allFactors = new Set();
  depts.forEach(d => {
    if (results[d]?.shapley_values) {
      Object.keys(results[d].shapley_values).forEach(f => allFactors.add(f));
    }
  });

  const factors = Array.from(allFactors).sort();
  const maxValue = Math.max(
    ...depts.flatMap(d => Object.values(results[d]?.shapley_values || {})),
    0.001
  );

  const labels = (typeof FACTOR_LABELS_CN !== 'undefined') ? FACTOR_LABELS_CN : {};

  let html = '<table class="comparison-table"><thead><tr><th>因子</th>';
  depts.forEach(d => {
    html += `<th>${d}</th>`;
  });
  html += '</tr></thead><tbody>';

  for (const factor of factors) {
    const label = labels[factor] || factor;
    html += `<tr><td>${label}</td>`;
    for (const dept of depts) {
      const value = results[dept]?.shapley_values?.[factor] || 0;
      const pct = (value / maxValue) * 100;
      html += `<td>
        <div style="display: flex; align-items: center; gap: 8px;">
          <div style="flex: 1; height: 8px; background: rgba(255,255,255,0.1); border-radius: 4px;">
            <div style="width: ${pct}%; height: 100%; background: ${FACTOR_SOLID_COLORS[factor] || '#667eea'}; border-radius: 4px;"></div>
          </div>
          <span style="font-size: 0.8rem; color: #a0a0a0;">${value.toFixed(3)}</span>
        </div>
      </td>`;
    }
    html += '</tr>';
  }

  html += '</tbody></table>';
  container.innerHTML = html;
}

// 导出给全局使用
window.renderBarChart = renderBarChart;
window.renderComparisonBars = renderComparisonBars;