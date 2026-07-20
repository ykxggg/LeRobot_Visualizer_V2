// ============================================================
// ECharts 图表配置生成器
// ============================================================
import { JOINT_NAMES, JOINT_COLORS } from '@/constants'

/**
 * 生成关节时序折线图的 option 配置
 * @param {Array} timeAxis - 时间轴数据（秒）
 * @param {Object} jointData - 关节数据 { jointName: [values] }
 * @param {Object} refData - 参考轨迹数据 { jointName: [values] }
 * @param {number} currentTime - 当前播放时间（秒）
 * @returns {Object} ECharts option
 */
export function generateJointChartOption(timeAxis, jointData, refData, currentTime) {
  const series = []

  JOINT_NAMES.forEach((name, index) => {
    const color = JOINT_COLORS[index]

    // 实际轨迹 - 实线
    if (jointData[name] && jointData[name].length > 0) {
      series.push({
        name: `${name}`,
        type: 'line',
        data: jointData[name],
        smooth: true,
        symbol: 'none',
        lineStyle: { color, width: 2 },
        itemStyle: { color }
      })
    }

    // 参考轨迹 - 虚线
    if (refData[name] && refData[name].length > 0) {
      series.push({
        name: `${name}_ref`,
        type: 'line',
        data: refData[name],
        smooth: true,
        symbol: 'none',
        lineStyle: { color, width: 1, type: 'dashed', opacity: 0.5 },
        itemStyle: { color, opacity: 0.5 }
      })
    }
  })

  return {
    tooltip: {
      trigger: 'axis',
      backgroundColor: 'rgba(255, 255, 255, 0.95)',
      borderColor: '#ddd',
      textStyle: { color: '#333', fontSize: 12 },
      formatter: function (params) {
        let result = `<div style="font-weight:bold;margin-bottom:4px">时间: ${params[0].axisValue.toFixed(2)}s</div>`
        params.forEach((p) => {
          const color = p.color
          const value = typeof p.value === 'number' ? p.value.toFixed(2) : p.value
          result += `<div style="display:flex;align-items:center;gap:4px">
            <span style="display:inline-block;width:10px;height:10px;border-radius:50%;background:${color};margin-right:4px"></span>
            ${p.seriesName}: <b>${value}</b>
          </div>`
        })
        return result
      }
    },
    legend: {
      data: JOINT_NAMES,
      top: 5,
      right: 20,
      textStyle: { fontSize: 11, color: '#666' },
      icon: 'roundRect',
      itemWidth: 16,
      itemHeight: 2
    },
    grid: {
      left: 60,
      right: 30,
      top: 40,
      bottom: 30
    },
    xAxis: {
      type: 'category',
      data: timeAxis,
      boundaryGap: false,
      axisLine: { lineStyle: { color: '#ddd' } },
      axisLabel: { color: '#666', fontSize: 10 },
      splitLine: { show: false },
      name: '时间 (s)',
      nameTextStyle: { color: '#666', fontSize: 11 }
    },
    yAxis: {
      type: 'value',
      min: -100,
      max: 120,
      axisLine: { show: false },
      axisLabel: { color: '#666', fontSize: 10 },
      splitLine: { lineStyle: { color: 'rgba(0,0,0,0.08)' } },
      name: '角度 (°)',
      nameTextStyle: { color: '#666', fontSize: 11 }
    },
    dataZoom: [
      {
        type: 'inside',
        start: 0,
        end: 100,
        minValueSpan: 10
      },
      {
        type: 'slider',
        start: 0,
        end: 100,
        height: 20,
        bottom: 0,
        borderColor: '#ddd',
        backgroundColor: 'rgba(255, 255, 255, 0.8)',
        fillerColor: 'rgba(64, 158, 255, 0.15)',
        handleStyle: { color: '#409EFF' },
        textStyle: { color: '#666' }
      }
    ],
    markLine: currentTime !== null
      ? {
          silent: true,
          symbol: 'none',
          lineStyle: { color: '#ff4444', width: 2, type: 'solid' },
          label: {
            show: true,
            formatter: currentTime.toFixed(2) + 's',
            color: '#ff4444',
            fontSize: 11,
            position: 'start'
          },
          data: [{ xAxis: currentTime.toFixed(3) }]
        }
      : undefined,
    backgroundColor: 'transparent'
  }
}
