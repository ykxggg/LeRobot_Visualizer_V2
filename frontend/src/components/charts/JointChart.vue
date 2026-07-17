<template>
  <div class="joint-chart-container">
    <div ref="chartRef" class="chart-canvas"></div>
  </div>
</template>

<script>
import * as echarts from 'echarts'
import { mapState, mapGetters } from 'vuex'
import { generateJointChartOption } from '@/utils/echarts-config'
import { debounce } from '@/utils'

export default {
  name: 'JointChart',
  data() {
    return {
      chartInstance: null
    }
  },
  computed: {
    ...mapState('dataset', ['jointData', 'refData', 'timeAxis']),
    ...mapState('player', ['currentFrameIndex', 'fps']),
    ...mapGetters('player', ['currentTime'])
  },
  watch: {
    // 数据改变时重绘
    timeAxis: {
      handler() {
        this.$nextTick(() => {
          this.updateChart()
        })
      },
      immediate: false
    },
    // 帧改变时更新红线
    currentTime() {
      this.updateMarkLine()
    },
    // 监听布局变化，重新适配
    '$store.state.layout': {
      handler() {
        this.$nextTick(() => this.resizeChart())
      },
      deep: false
    }
  },
  mounted() {
    this.initChart()
    // 响应式适配
    this.resizeHandler = debounce(() => this.resizeChart(), 100)
    window.addEventListener('resize', this.resizeHandler)
    // 等到 DOM 稳定后绘制
    this.$nextTick(() => this.updateChart())
  },
  beforeDestroy() {
    window.removeEventListener('resize', this.resizeHandler)
    if (this.chartInstance) {
      this.chartInstance.dispose()
      this.chartInstance = null
    }
  },
  methods: {
    /** 初始化 ECharts 实例 */
    initChart() {
      if (!this.$refs.chartRef) return
      this.chartInstance = echarts.init(this.$refs.chartRef, null, {
        renderer: 'canvas'
      })
    },

    /** 更新图表完整配置 */
    updateChart() {
      if (!this.chartInstance) {
        this.initChart()
        if (!this.chartInstance) return
      }
      if (!this.timeAxis || this.timeAxis.length === 0) {
        this.chartInstance.clear()
        return
      }

      const option = generateJointChartOption(
        this.timeAxis,
        this.jointData,
        this.refData,
        this.currentTime
      )
      this.chartInstance.setOption(option, true)
    },

    /** 仅更新红色时间游标（高频调用优化） */
    updateMarkLine() {
      if (!this.chartInstance || !this.timeAxis || this.timeAxis.length === 0) return
      this.chartInstance.setOption(
        {
          series: this.chartInstance.getOption().series.map((s) => ({
            ...s,
            markLine: {
              silent: true,
              symbol: 'none',
              lineStyle: { color: '#ff4444', width: 2 },
              label: {
                show: true,
                formatter: this.currentTime.toFixed(2) + 's',
                color: '#ff4444',
                fontSize: 11,
                position: 'start'
              },
              data: [{ xAxis: this.currentTime.toFixed(3) }]
            }
          }))
        },
        true
      )
    },

    /** 尺寸自适应 */
    resizeChart() {
      if (this.chartInstance) {
        this.chartInstance.resize()
      }
    }
  }
}
</script>

<style scoped>
.joint-chart-container {
  flex: 1;
  overflow: hidden;
  padding: 8px;
  background: #1e1e2e;
  min-height: 200px;
}

.chart-canvas {
  width: 100%;
  height: 100%;
  min-height: 180px;
}
</style>
