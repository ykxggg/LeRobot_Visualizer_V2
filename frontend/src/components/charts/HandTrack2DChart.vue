<template>
  <div class="hand-track-2d-chart">
    <canvas ref="canvasRef" class="projection-canvas"></canvas>
    <div class="info-overlay">
      <span class="info-text">帧: {{ displayFrame }} | X-Z 平面投影 (Z↑ X←)</span>
      <span class="info-hint">左手(暖色) · 右手(冷色)</span>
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
    }
  },
  computed: {
    ...mapState('dataset', ['currentEpisodeId']),
    ...mapState('player', ['currentFrameIndex']),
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
  },
  beforeDestroy() {
    if (this.resizeObserver) {
      this.resizeObserver.disconnect()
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

      let allCentered = []
      if (hasLeft) {
        allCentered = allCentered.concat(this.centerPositions(this.extractPositions(leftTracks)))
      }
      if (hasRight) {
        allCentered = allCentered.concat(this.centerPositions(this.extractPositions(rightTracks)))
      }

      let maxDist = 0.1
      for (const p of allCentered) {
        const d = Math.sqrt(p.x * p.x + p.z * p.z)
        if (d > maxDist) maxDist = d
      }
      const scale = (Math.min(drawW, drawH) * 0.4) / maxDist

      const cx = w / 2
      const cy = h / 2

      const project = (px, pz) => ({
        sx: cx - px * scale,
        sy: cy - pz * scale,
      })

      this.drawGrid(ctx, w, h, margin, cx, cy, scale)

      if (hasLeft) {
        this.drawHand(ctx, leftTracks, scale, cx, cy, LEFT_JOINT_COLORS, 'rgba(136,136,204,0.7)', 2.5)
      }
      if (hasRight) {
        this.drawHand(ctx, rightTracks, scale, cx, cy, RIGHT_JOINT_COLORS, 'rgba(68,170,204,0.7)', 2)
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
      ctx.textBaseline = 'top'
      ctx.fillStyle = '#ff6b6b'
      ctx.fillText('X \u2190', margin + 12, cy + 4)
      ctx.fillStyle = '#4488ff'
      ctx.fillText('Z \u2191', cx + 4, margin + 2)
    },

    drawHand(ctx, tracks, scale, cx, cy, colors, boneColor, radius) {
      const positions = this.centerPositions(this.extractPositions(tracks))

      const proj = positions.map(p => ({
        sx: cx - p.x * scale,
        sy: cy - p.z * scale,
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