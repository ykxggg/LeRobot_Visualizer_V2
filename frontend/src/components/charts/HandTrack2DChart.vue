<template>
  <div class="hand-track-2d-chart">
    <canvas ref="canvasRef" class="projection-canvas"></canvas>
    <button class="coord-toggle-btn" @click="showCoordinates = !showCoordinates" :title="showCoordinates ? '隐藏坐标' : '显示坐标'">
      <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
        <polyline points="4 7 4 4 7 4"></polyline>
        <polyline points="17 4 20 4 20 7"></polyline>
        <polyline points="20 17 20 20 17 20"></polyline>
        <polyline points="7 20 4 20 4 17"></polyline>
        <rect x="9" y="9" width="6" height="6"></rect>
      </svg>
    </button>
    <div v-show="showCoordinates" class="coord-panel">
      <div class="coord-panel-title">坐标值</div>
      <div class="coord-panel-body">
        <div v-if="leftCoordText" class="coord-group">
          <div class="coord-group-header left">左手</div>
          <pre class="coord-text">{{ leftCoordText }}</pre>
        </div>
        <div v-if="rightCoordText" class="coord-group">
          <div class="coord-group-header right">右手</div>
          <pre class="coord-text">{{ rightCoordText }}</pre>
        </div>
        <div v-if="!leftCoordText && !rightCoordText" class="coord-empty">无数据</div>
      </div>
    </div>
    <div class="info-overlay">
      <span class="info-text">帧: {{ displayFrame }} | 左手(暖色) · 右手(冷色)</span>
      <span class="info-hint">滚轮缩放</span>
    </div>
  </div>
</template>

<script>
import { mapState } from 'vuex'
import { getEpisodeFrames } from '@/store/cache/datasetCache'

const HAND_BONES = [
  [0, 1], [1, 2], [2, 3], [3, 4],
  [0, 5], [5, 6], [6, 7], [7, 8],
  [0, 9], [9, 10], [10, 11], [11, 12],
  [0, 13], [13, 14], [14, 15], [15, 16],
  [0, 17], [17, 18], [18, 19], [19, 20],
]

const LEFT_JOINT_COLORS = [
  '#ff6b6b', '#ffa94d', '#ffd43b', '#69db7c',
  '#4dabf7', '#9775fa', '#f06595', '#20c997',
  '#845ef7', '#5c7cfa', '#36c9d6', '#94d82d',
  '#fcc419', '#ff922b', '#ff6b6b', '#be4bdb',
  '#7950f2', '#339af0', '#22b8cf', '#20c997',
  '#51cf66',
]

const RIGHT_JOINT_COLORS = [
  '#66b3ff', '#4d94ff', '#3385ff', '#1a75ff',
  '#0066ff', '#0066cc', '#0052a3', '#66ccff',
  '#33bbff', '#00aaff', '#0099e6', '#66d9ff',
  '#33ccff', '#00bfff', '#00ace6', '#80b3ff',
  '#6699ff', '#4d80ff', '#3366ff', '#1a4dff',
  '#0033ff',
]

export default {
  name: 'HandTrack2DChart',
  data() {
    return {
      displayFrame: 0,
      showCoordinates: false,
      zoomLevel: 1,
    }
  },
  computed: {
    ...mapState('dataset', ['currentEpisodeId']),
    ...mapState('player', ['currentFrameIndex']),
    leftCoordText() {
      return this.getCoordText('left_hand/tracks')
    },
    rightCoordText() {
      return this.getCoordText('right_hand/tracks')
    },
  },
  watch: {
    currentFrameIndex() {
      this.draw()
    },
  },
  mounted() {
    this.$nextTick(() => this.draw())
    this.resizeObserver = new ResizeObserver(() => this.draw())
    this.resizeObserver.observe(this.$refs.canvasRef.parentElement)
    const canvas = this.$refs.canvasRef
    if (canvas) {
      this._onWheel = (e) => {
        e.preventDefault()
        this.zoomLevel *= e.deltaY > 0 ? 0.9 : 1.1
        this.zoomLevel = Math.max(0.2, Math.min(10, this.zoomLevel))
        this.draw()
      }
      canvas.addEventListener('wheel', this._onWheel, { passive: false })
    }
  },
  beforeDestroy() {
    if (this.resizeObserver) {
      this.resizeObserver.disconnect()
    }
    const canvas = this.$refs.canvasRef
    if (canvas && this._onWheel) {
      canvas.removeEventListener('wheel', this._onWheel)
    }
  },
  methods: {
    getHandTracks(frameIndex, handKey) {
      if (this.currentEpisodeId === null || this.currentEpisodeId === undefined) return null
      const frames = getEpisodeFrames(this.currentEpisodeId)
      if (!frames || !frames[frameIndex]) return null
      return frames[frameIndex][handKey] || null
    },

    getLeftTracks(frameIndex) {
      return this.getHandTracks(frameIndex, 'left_hand/tracks')
    },

    getRightTracks(frameIndex) {
      return this.getHandTracks(frameIndex, 'right_hand/tracks')
    },

    extractPositions(tracks) {
      const positions = []
      for (let k = 0; k < 21; k++) {
        const idx = 1 + k * 3
        positions.push({ x: tracks[idx], y: tracks[idx + 1], z: tracks[idx + 2] })
      }
      return positions
    },

    centerPositions(positions) {
      const cx = positions.reduce((s, p) => s + p.x, 0) / positions.length
      const cy = positions.reduce((s, p) => s + p.y, 0) / positions.length
      const cz = positions.reduce((s, p) => s + p.z, 0) / positions.length
      return positions.map(p => ({ x: p.x - cx, y: p.y - cy, z: p.z - cz }))
    },

    draw() {
      const canvas = this.$refs.canvasRef
      if (!canvas) return
      const container = canvas.parentElement
      if (!container) return

      const dpr = window.devicePixelRatio || 1
      const w = container.clientWidth
      const h = container.clientHeight
      if (w === 0 || h === 0) return

      canvas.width = w * dpr
      canvas.height = h * dpr
      canvas.style.width = w + 'px'
      canvas.style.height = h + 'px'

      const ctx = canvas.getContext('2d')
      ctx.scale(dpr, dpr)

      this.displayFrame = this.currentFrameIndex

      const leftTracks = this.getLeftTracks(this.currentFrameIndex)
      const rightTracks = this.getRightTracks(this.currentFrameIndex)
      const hasLeft = leftTracks && leftTracks.length >= 64
      const hasRight = rightTracks && rightTracks.length >= 64

      const margin = 28
      const drawW = w - margin * 2
      const drawH = h - margin * 2

      ctx.clearRect(0, 0, w, h)
      ctx.fillStyle = '#1a1a2e'
      ctx.fillRect(0, 0, w, h)

      let allRaw = []
      if (hasLeft) {
        allRaw = allRaw.concat(this.extractPositions(leftTracks))
      }
      if (hasRight) {
        allRaw = allRaw.concat(this.extractPositions(rightTracks))
      }

      let maxDist = 0.1
      for (const p of allRaw) {
        const d = Math.sqrt(p.x * p.x + p.y * p.y)
        if (d > maxDist) maxDist = d
      }
      const scale = (Math.min(drawW, drawH) * 0.4 * this.zoomLevel) / maxDist

      const cx = w / 2
      const cy = h / 2

      this.drawGrid(ctx, w, h, margin, cx, cy, scale)

      if (hasLeft) {
        this.drawHand(ctx, leftTracks, scale, cx, cy, LEFT_JOINT_COLORS, 'rgba(136,136,204,0.7)', 1)
      }
      if (hasRight) {
        this.drawHand(ctx, rightTracks, scale, cx, cy, RIGHT_JOINT_COLORS, 'rgba(68,170,204,0.7)', 1)
      }
    },

    drawGrid(ctx, w, h, margin, cx, cy, scale) {
      const step = 0.05
      const range = Math.max(w, h) / scale
      const steps = Math.ceil(range / step) + 2

      ctx.strokeStyle = 'rgba(68, 68, 102, 0.25)'
      ctx.lineWidth = 0.5
      for (let i = -steps; i <= steps; i++) {
        const vx = cx - i * step * scale
        if (vx >= margin && vx <= w - margin) {
          ctx.beginPath()
          ctx.moveTo(vx, margin)
          ctx.lineTo(vx, h - margin)
          ctx.stroke()
        }
        const vy = cy - i * step * scale
        if (vy >= margin && vy <= h - margin) {
          ctx.beginPath()
          ctx.moveTo(margin, vy)
          ctx.lineTo(w - margin, vy)
          ctx.stroke()
        }
      }

      ctx.strokeStyle = 'rgba(255, 255, 255, 0.2)'
      ctx.lineWidth = 1
      ctx.beginPath()
      ctx.moveTo(margin, cy)
      ctx.lineTo(w - margin, cy)
      ctx.stroke()
      ctx.beginPath()
      ctx.moveTo(cx, margin)
      ctx.lineTo(cx, h - margin)
      ctx.stroke()

      ctx.font = '11px sans-serif'
      ctx.textAlign = 'center'
      ctx.textBaseline = 'bottom'
      ctx.fillStyle = '#ff6b6b'
      ctx.fillText('X \u2192', w - margin - 12, cy + 4)
      ctx.fillStyle = '#44ff44'
      ctx.textBaseline = 'top'
      ctx.fillText('Y \u2193', cx + 4, h - margin - 2)
    },

    drawHand(ctx, tracks, scale, cx, cy, colors, boneColor, radius) {
      const positions = this.extractPositions(tracks)

      const proj = positions.map(p => ({
        sx: cx + p.x * scale,
        sy: cy + p.y * scale,
      }))

      ctx.strokeStyle = boneColor
      ctx.lineWidth = 1.5
      for (const [i, j] of HAND_BONES) {
        ctx.beginPath()
        ctx.moveTo(proj[i].sx, proj[i].sy)
        ctx.lineTo(proj[j].sx, proj[j].sy)
        ctx.stroke()
      }

      for (let i = 0; i < 21; i++) {
        const isTip = i === 4 || i === 8 || i === 12 || i === 16 || i === 20
        const r = isTip ? radius * 1.3 : radius
        ctx.beginPath()
        ctx.arc(proj[i].sx, proj[i].sy, r, 0, Math.PI * 2)
        ctx.fillStyle = colors[i]
        ctx.fill()
        if (isTip) {
          ctx.strokeStyle = 'rgba(255,255,255,0.35)'
          ctx.lineWidth = 0.5
          ctx.stroke()
        }
      }
    },

    getCoordText(handKey) {
      if (this.currentEpisodeId === null || this.currentEpisodeId === undefined) return ''
      const frames = getEpisodeFrames(this.currentEpisodeId)
      if (!frames || !frames[this.currentFrameIndex]) return ''
      const tracks = frames[this.currentFrameIndex][handKey]
      if (!tracks || tracks.length < 64) return ''

      const lines = []
      for (let k = 0; k < 21; k++) {
        const idx = 1 + k * 3
        const x = tracks[idx].toFixed(4)
        const y = tracks[idx + 1].toFixed(4)
        const z = tracks[idx + 2].toFixed(4)
        lines.push(`${k.toString().padStart(2)}: (${x}, ${y}, ${z})`)
      }
      return lines.join('\n')
    },
  },
}
</script>

<style scoped>
.hand-track-2d-chart {
  flex: 1;
  overflow: hidden;
  position: relative;
  background: #1a1a2e;
  min-height: 100px;
}

.projection-canvas {
  width: 100%;
  height: 100%;
  display: block;
}

.coord-toggle-btn {
  position: absolute;
  top: 6px;
  right: 10px;
  z-index: 10;
  width: 28px;
  height: 28px;
  border: 1px solid rgba(255, 255, 255, 0.2);
  border-radius: 6px;
  background: rgba(0, 0, 0, 0.45);
  color: rgba(255, 255, 255, 0.7);
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: all 0.2s;
}

.coord-toggle-btn:hover {
  background: rgba(255, 255, 255, 0.15);
  color: #fff;
  border-color: rgba(255, 255, 255, 0.4);
}

.coord-panel {
  position: absolute;
  top: 38px;
  right: 10px;
  z-index: 10;
  width: 260px;
  max-height: calc(100% - 56px);
  background: rgba(10, 10, 30, 0.88);
  border: 1px solid rgba(255, 255, 255, 0.12);
  border-radius: 8px;
  backdrop-filter: blur(8px);
  overflow: hidden;
  display: flex;
  flex-direction: column;
}

.coord-panel-title {
  padding: 6px 10px;
  font-size: 11px;
  font-weight: 600;
  color: rgba(255, 255, 255, 0.55);
  background: rgba(255, 255, 255, 0.04);
  border-bottom: 1px solid rgba(255, 255, 255, 0.08);
  letter-spacing: 0.5px;
  text-transform: uppercase;
}

.coord-panel-body {
  overflow-y: auto;
  padding: 6px 10px 10px;
}

.coord-group {
  margin-top: 6px;
}

.coord-group:first-child {
  margin-top: 0;
}

.coord-group-header {
  font-size: 11px;
  font-weight: 600;
  padding: 2px 0 4px;
}

.coord-group-header.left {
  color: #ff6b6b;
}

.coord-group-header.right {
  color: #66b3ff;
}

.coord-text {
  font-family: 'Consolas', 'Monaco', 'Courier New', monospace;
  font-size: 10px;
  line-height: 1.55;
  color: rgba(255, 255, 255, 0.75);
  margin: 0;
  white-space: pre;
}

.coord-empty {
  color: rgba(255, 255, 255, 0.3);
  font-size: 12px;
  text-align: center;
  padding: 20px 0;
}

.info-overlay {
  position: absolute;
  bottom: 6px;
  left: 0;
  right: 0;
  display: flex;
  justify-content: space-between;
  padding: 0 10px;
  pointer-events: none;
}

.info-text {
  color: rgba(255, 255, 255, 0.7);
  font-size: 11px;
  background: rgba(0, 0, 0, 0.4);
  padding: 1px 6px;
  border-radius: 4px;
}

.info-hint {
  color: rgba(255, 255, 255, 0.4);
  font-size: 10px;
  background: rgba(0, 0, 0, 0.3);
  padding: 1px 6px;
  border-radius: 4px;
}
</style>