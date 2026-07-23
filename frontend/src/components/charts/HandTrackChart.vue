<template>
  <div class="hand-track-chart">
    <div ref="containerRef" class="three-container"></div>
    <div class="info-overlay">
      <span class="info-text">帧: {{ displayFrame }} | 左手(暖色) · 右手(冷色) 指尖追踪</span>
      <span class="info-hint">拖拽旋转 · 滚轮缩放</span>
    </div>
  </div>
</template>

<script>
import * as THREE from 'three'
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js'
import { mapState } from 'vuex'
import { getEpisodeFrames } from '@/store/cache/datasetCache'

/** 21 个手部关节点之间的骨骼连接（MANO 拓扑） */
const HAND_BONES = [
  [0, 1], [1, 2], [2, 3], [3, 4],       // 拇指
  [0, 5], [5, 6], [6, 7], [7, 8],       // 食指
  [0, 9], [9, 10], [10, 11], [11, 12],  // 中指
  [0, 13], [13, 14], [14, 15], [15, 16], // 无名指
  [0, 17], [17, 18], [18, 19], [19, 20], // 小指
]

/** 每个关节点颜色（左手暖色） */
const JOINT_COLORS = [
  0xff6b6b, 0xffa94d, 0xffd43b, 0x69db7c,
  0x4dabf7, 0x9775fa, 0xf06595, 0x20c997,
  0x845ef7, 0x5c7cfa, 0x36c9d6, 0x94d82d,
  0xfcc419, 0xff922b, 0xff6b6b, 0xbe4bdb,
  0x7950f2, 0x339af0, 0x22b8cf, 0x20c997,
  0x51cf66,
]

/** 右手关节点颜色（右手冷色） */
const RIGHT_JOINT_COLORS = [
  0x66b3ff, 0x4d94ff, 0x3385ff, 0x1a75ff,
  0x0066ff, 0x0066cc, 0x0052a3, 0x66ccff,
  0x33bbff, 0x00aaff, 0x0099e6, 0x66d9ff,
  0x33ccff, 0x00bfff, 0x00ace6, 0x80b3ff,
  0x6699ff, 0x4d80ff, 0x3366ff, 0x1a4dff,
  0x0033ff,
]

export default {
  name: 'HandTrackChart',
  data() {
    return {
      scene: null,
      camera: null,
      renderer: null,
      controls: null,
      jointSpheres: [],
      rightJointSpheres: [],
      boneLines: [],
      rightBoneLines: [],
      displayFrame: 0,
      animationId: null,
      isInitialized: false,
      lastFrameIndex: -1,
    }
  },
  computed: {
    ...mapState('dataset', ['currentEpisodeId']),
    ...mapState('player', ['currentFrameIndex']),
  },
  watch: {
    currentFrameIndex() {
      this.updateHandPose()
    },
  },
  mounted() {
    this.$nextTick(() => {
      this.initThree()
      this.updateHandPose()
    })
  },
  beforeDestroy() {
    if (this.animationId) {
      cancelAnimationFrame(this.animationId)
    }
    if (this.renderer) {
      this.renderer.dispose()
    }
    if (this.controls) {
      this.controls.dispose()
    }
  },
  methods: {
    /** 从缓存中获取当前帧的 hand tracks 数据 */
    getHandTracks(frameIndex, handKey) {
      if (this.currentEpisodeId === null || this.currentEpisodeId === undefined) return null
      const frames = getEpisodeFrames(this.currentEpisodeId)
      if (!frames || !frames[frameIndex]) return null
      return frames[frameIndex][handKey] || null
    },

    getLeftHandTracks(frameIndex) {
      return this.getHandTracks(frameIndex, 'left_hand/tracks')
    },

    getRightHandTracks(frameIndex) {
      return this.getHandTracks(frameIndex, 'right_hand/tracks')
    },

    /** 初始化 Three.js 场景 */
    initThree() {
      const container = this.$refs.containerRef
      if (!container) return

      const width = container.clientWidth
      const height = container.clientHeight

      this.scene = new THREE.Scene()
      this.scene.background = new THREE.Color(0x1a1a2e)

      this.camera = new THREE.PerspectiveCamera(50, width / height, 0.01, 10)
      this.camera.position.set(0.6, 0.3, 0.8)
      this.camera.lookAt(0, 0, 0)

      this.renderer = new THREE.WebGLRenderer({ antialias: true })
      this.renderer.setSize(width, height)
      this.renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2))
      container.appendChild(this.renderer.domElement)

      this.controls = new OrbitControls(this.camera, this.renderer.domElement)
      this.controls.enableDamping = true
      this.controls.dampingFactor = 0.1
      this.controls.target.set(0, 0, -0.15)
      this.controls.update()

      // 环境光 + 双方向光，保证手部立体感
      const ambientLight = new THREE.AmbientLight(0xffffff, 0.6)
      this.scene.add(ambientLight)

      const dirLight = new THREE.DirectionalLight(0xffffff, 0.8)
      dirLight.position.set(1, 1, 1)
      this.scene.add(dirLight)

      const dirLight2 = new THREE.DirectionalLight(0xffffff, 0.3)
      dirLight2.position.set(-1, -0.5, -1)
      this.scene.add(dirLight2)

      // 地面网格参考
      const gridHelper = new THREE.GridHelper(0.6, 12, 0x444466, 0x333355)
      gridHelper.position.y = -0.15
      this.scene.add(gridHelper)

      // 坐标轴箭头
      const origin = new THREE.Vector3(0, -0.04, 0)
      const length = 0.15
      const headLength = 0.025
      const headWidth = 0.015

      const arrowX = new THREE.ArrowHelper(new THREE.Vector3(1, 0, 0), origin, length, 0xff4444, headLength, headWidth)
      this.scene.add(arrowX)

      const arrowY = new THREE.ArrowHelper(new THREE.Vector3(0, -1, 0), origin, length, 0x44ff44, headLength, headWidth)
      this.scene.add(arrowY)

      const arrowZ = new THREE.ArrowHelper(new THREE.Vector3(0, 0, -1), origin, length, 0x4488ff, headLength, headWidth)
      this.scene.add(arrowZ)

      const makeLabel = (text, color, pos) => {
        const canvas = document.createElement('canvas')
        canvas.width = 64
        canvas.height = 64
        const ctx = canvas.getContext('2d')
        ctx.fillStyle = color
        ctx.font = 'bold 48px Arial'
        ctx.textAlign = 'center'
        ctx.textBaseline = 'middle'
        ctx.fillText(text, 32, 32)
        const texture = new THREE.CanvasTexture(canvas)
        const material = new THREE.SpriteMaterial({ map: texture, transparent: true, depthTest: false })
        const sprite = new THREE.Sprite(material)
        sprite.position.copy(pos)
        sprite.scale.set(0.06, 0.06, 1)
        this.scene.add(sprite)
      }

      const tipX = new THREE.Vector3(length + 0.02, -0.04, 0)
      const tipY = new THREE.Vector3(0, -0.04 - length - 0.02, 0)
      const tipZ = new THREE.Vector3(0, -0.04, -(length + 0.02))
      makeLabel('X', '#ff4444', tipX)
      makeLabel('Y', '#44ff44', tipY)
      makeLabel('Z', '#4488ff', tipZ)

      // 初始化关节点球体（左右手）
      this.initJointSpheres()
      this.initRightJointSpheres()

      // 初始化骨骼连线（左右手）
      this.initBoneLines()
      this.initRightBoneLines()

      this.isInitialized = true
      this.animate()
    },

    /** 创建 21 个关节点的球体 Mesh（左手） */
    initJointSpheres() {
      const jointGeometry = new THREE.SphereGeometry(0.008, 12, 12)
      const tipGeometry = new THREE.SphereGeometry(0.012, 12, 12)

      this.jointSpheres = []
      for (let i = 0; i < 21; i++) {
        const geo = (i === 4 || i === 8 || i === 12 || i === 16 || i === 20) ? tipGeometry : jointGeometry
        const color = JOINT_COLORS[i % JOINT_COLORS.length]
        const material = new THREE.MeshPhongMaterial({
          color,
          emissive: color,
          emissiveIntensity: 0.2,
          specular: 0x444444,
          shininess: 30,
        })
        const sphere = new THREE.Mesh(geo, material)
        sphere.visible = false
        this.scene.add(sphere)
        this.jointSpheres.push(sphere)
      }
    },

    /** 创建 21 个关节点的球体 Mesh（右手，冷色调） */
    initRightJointSpheres() {
      const jointGeometry = new THREE.SphereGeometry(0.004, 12, 12)
      const tipGeometry = new THREE.SphereGeometry(0.006, 12, 12)

      this.rightJointSpheres = []
      for (let i = 0; i < 21; i++) {
        const geo = (i === 4 || i === 8 || i === 12 || i === 16 || i === 20) ? tipGeometry : jointGeometry
        const color = RIGHT_JOINT_COLORS[i % RIGHT_JOINT_COLORS.length]
        const material = new THREE.MeshPhongMaterial({
          color,
          emissive: color,
          emissiveIntensity: 0.2,
          specular: 0x444444,
          shininess: 30,
        })
        const sphere = new THREE.Mesh(geo, material)
        sphere.visible = false
        this.scene.add(sphere)
        this.rightJointSpheres.push(sphere)
      }
    },

    /** 创建骨骼连线（左手） */
    initBoneLines() {
      this.boneLines = []
      for (const [i, j] of HAND_BONES) {
        const material = new THREE.LineBasicMaterial({
          color: 0x8888cc,
          transparent: true,
          opacity: 0.7,
        })
        const geometry = new THREE.BufferGeometry()
        const positions = new Float32Array(6)
        geometry.setAttribute('position', new THREE.BufferAttribute(positions, 3))
        const line = new THREE.Line(geometry, material)
        line.visible = false
        this.scene.add(line)
        this.boneLines.push({ line, i, j })
      }
    },

    /** 创建骨骼连线（右手，青色系） */
    initRightBoneLines() {
      this.rightBoneLines = []
      for (const [i, j] of HAND_BONES) {
        const material = new THREE.LineBasicMaterial({
          color: 0x44aacc,
          transparent: true,
          opacity: 0.7,
        })
        const geometry = new THREE.BufferGeometry()
        const positions = new Float32Array(6)
        geometry.setAttribute('position', new THREE.BufferAttribute(positions, 3))
        const line = new THREE.Line(geometry, material)
        line.visible = false
        this.scene.add(line)
        this.rightBoneLines.push({ line, i, j })
      }
    },

    /** 根据当前帧更新双手姿态 */
    updateHandPose() {
      if (!this.isInitialized) return
      const frameIndex = this.currentFrameIndex
      if (frameIndex === this.lastFrameIndex) return
      this.lastFrameIndex = frameIndex
      this.displayFrame = frameIndex

      const leftTracks = this.getLeftHandTracks(frameIndex)
      const rightTracks = this.getRightHandTracks(frameIndex)

      const hasLeft = leftTracks && leftTracks.length >= 64
      const hasRight = rightTracks && rightTracks.length >= 64

      if (!hasLeft && !hasRight) {
        this.setVisibility(false)
        return
      }

      if (hasLeft) {
        this.updateSingleHand(leftTracks, this.jointSpheres, this.boneLines)
      } else {
        this.setHandVisibility(this.jointSpheres, this.boneLines, false)
      }

      if (hasRight) {
        this.updateSingleHand(rightTracks, this.rightJointSpheres, this.rightBoneLines)
      } else {
        this.setHandVisibility(this.rightJointSpheres, this.rightBoneLines, false)
      }
    },

    /** 更新单只手的球体和骨骼 */
    updateSingleHand(tracks, jointSpheres, boneLines) {
      const positions = []
      for (let k = 0; k < 21; k++) {
        const idx = 1 + k * 3
        positions.push(new THREE.Vector3(tracks[idx], -tracks[idx + 1], -tracks[idx + 2]))
      }

      for (let i = 0; i < 21; i++) {
        const sphere = jointSpheres[i]
        sphere.position.copy(positions[i])
        sphere.visible = true
      }

      for (const { line, i, j } of boneLines) {
        const pos = line.geometry.attributes.position.array
        pos[0] = positions[i].x
        pos[1] = positions[i].y
        pos[2] = positions[i].z
        pos[3] = positions[j].x
        pos[4] = positions[j].y
        pos[5] = positions[j].z
        line.geometry.attributes.position.needsUpdate = true
        line.geometry.computeBoundingSphere()
        line.visible = true
      }
    },

    setHandVisibility(jointSpheres, boneLines, visible) {
      for (const sphere of jointSpheres) {
        sphere.visible = visible
      }
      for (const { line } of boneLines) {
        line.visible = visible
      }
    },

    setVisibility(visible) {
      this.setHandVisibility(this.jointSpheres, this.boneLines, visible)
      this.setHandVisibility(this.rightJointSpheres, this.rightBoneLines, visible)
    },

    /** 渲染循环 */
    animate() {
      this.animationId = requestAnimationFrame(() => this.animate())
      this.controls.update()
      this.renderer.render(this.scene, this.camera)
    },
  },
}
</script>

<style scoped>
.hand-track-chart {
  flex: 1;
  overflow: hidden;
  position: relative;
  background: #1a1a2e;
  min-height: 200px;
}

.three-container {
  width: 100%;
  height: 100%;
  min-height: 180px;
}

.info-overlay {
  position: absolute;
  bottom: 8px;
  left: 0;
  right: 0;
  display: flex;
  justify-content: space-between;
  padding: 0 12px;
  pointer-events: none;
}

.info-text {
  color: rgba(255, 255, 255, 0.7);
  font-size: 12px;
  background: rgba(0, 0, 0, 0.4);
  padding: 2px 8px;
  border-radius: 4px;
}

.info-hint {
  color: rgba(255, 255, 255, 0.4);
  font-size: 11px;
  background: rgba(0, 0, 0, 0.3);
  padding: 2px 8px;
  border-radius: 4px;
}
</style>
