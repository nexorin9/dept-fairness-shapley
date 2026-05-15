/**
 * 科室对比排名表模块
 */

/**
 * 渲染科室对比排名表
 * @param {string} containerId - 容器 ID
 * @param {Array} depts - 科室名称数组
 * @param {Object} results - 结果字典 {dept_name: {total_score, fairness_gap, contributions}}
 */
function renderComparisonTable(containerId, depts, results) {
  const container = document.getElementById(containerId);
  if (!container) return;

  // 按总分排序
  const rankings = depts.map(name => ({
    name,
    score: results[name]?.total_score || 0,
    gap: results[name]?.fairness_gap || 0
  })).sort((a, b) => b.score - a.score);

  let html = `
    <table class="comparison-table">
      <thead>
        <tr>
          <th>排名</th>
          <th>科室</th>
          <th>综合评分</th>
          <th>公平差距</th>
        </tr>
      </thead>
      <tbody>
  `;

  rankings.forEach((r, i) => {
    const rankClass = i === 0 ? 'rank-1' : i === 1 ? 'rank-2' : i === 2 ? 'rank-3' : '';
    const medal = i === 0 ? '🥇' : i === 1 ? '🥈' : i === 2 ? '🥉' : '';
    const gapSign = r.gap >= 0 ? '+' : '';
    const gapColor = r.gap > 0 ? '#667eea' : r.gap < 0 ? '#f5576c' : '#a0a0a0';

    html += `
      <tr>
        <td>
          <span class="rank-badge ${rankClass}">${medal}${i + 1}</span>
        </td>
        <td>${r.name}</td>
        <td style="color: #fff; font-weight: 500;">${r.score.toFixed(4)}</td>
        <td style="color: ${gapColor};">${gapSign}${r.gap.toFixed(4)}</td>
      </tr>
    `;
  });

  html += '</tbody></table>';
  container.innerHTML = html;
}

/**
 * 渲染单科室详情表
 * @param {string} containerId - 容器 ID
 * @param {Object} data - 单科室数据 {dept_name, shapley_values, contributions, total_score, fairness_gap}
 */
function renderDeptDetailTable(containerId, data) {
  const container = document.getElementById(containerId);
  if (!container) return;

  const { dept_name, shapley_values, contributions, total_score, fairness_gap } = data;
  const gapSign = fairness_gap >= 0 ? '+' : '';
  const gapColor = fairness_gap > 0 ? '#667eea' : fairness_gap < 0 ? '#f5576c' : '#a0a0a0';

  let html = `
    <div class="stat-card">
      <div class="stat-label">科室</div>
      <div class="stat-value">${dept_name}</div>
    </div>
    <div class="stat-card">
      <div class="stat-label">综合评分</div>
      <div class="stat-value highlight">${total_score.toFixed(4)}</div>
    </div>
    <div class="stat-card">
      <div class="stat-label">公平差距</div>
      <div class="stat-value" style="color: ${gapColor}">${gapSign}${fairness_gap.toFixed(4)}</div>
    </div>
  `;

  container.innerHTML = html;
}

// 导出给全局使用
window.renderComparisonTable = renderComparisonTable;
window.renderDeptDetailTable = renderDeptDetailTable;