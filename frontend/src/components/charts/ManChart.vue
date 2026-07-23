<template>
  <div class="mano-chart">
    <div ref="containerRef" class="three-container"></div>
    <div class="info-overlay">
      <span class="info-text">帧: {{ displayFrame }} | MANO 手部模型 (官方)</span>
      <span class="info-hint">拖拽旋转 · 滚轮缩放</span>
    </div>
  </div>
</template>

<script>
import * as THREE from 'three'
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js'
import { mapState } from 'vuex'
import { getEpisodeFrames } from '@/store/cache/datasetCache'

function rodrigues(r) {
  const theta = Math.sqrt(r[0] * r[0] + r[1] * r[1] + r[2] * r[2])
  if (theta < 1e-8) {
    return [1, 0, 0, 0, 1, 0, 0, 0, 1]
  }
  const c = Math.cos(theta)
  const s = Math.sin(theta)
  const t = 1 - c
  const rx = r[0] / theta, ry = r[1] / theta, rz = r[2] / theta
  return [
    t * rx * rx + c, t * rx * ry - rz * s, t * rx * rz + ry * s,
    t * rx * ry + rz * s, t * ry * ry + c, t * ry * rz - rx * s,
    t * rx * rz - ry * s, t * ry * rz + rx * s, t * rz * rz + c,
  ]
}

function mat4Mul(a, b) {
  const out = new Float32Array(16)
  for (let i = 0; i < 4; i++) {
    for (let j = 0; j < 4; j++) {
      out[i * 4 + j] =
        a[i * 4] * b[j] + a[i * 4 + 1] * b[4 + j] +
        a[i * 4 + 2] * b[8 + j] + a[i * 4 + 3] * b[12 + j]
    }
  }
  return out
}

function mat4FromRotTrans(R9, t3) {
  return new Float32Array([
    R9[0], R9[1], R9[2], t3[0],
    R9[3], R9[4], R9[5], t3[1],
    R9[6], R9[7], R9[8], t3[2],
    0, 0, 0, 1,
  ])
}

function mat4Transform44(m, v4) {
  const out = new Float32Array(4)
  for (let i = 0; i < 4; i++) {
    out[i] = m[i * 4] * v4[0] + m[i * 4 + 1] * v4[1] + m[i * 4 + 2] * v4[2] + m[i * 4 + 3] * v4[3]
  }
  return out
}

function quatToRotMat(q) {
  const x = q[0], y = q[1], z = q[2], w = q[3]
  const x2 = x * x, y2 = y * y, z2 = z * z
  const xy = x * y, xz = x * z, xw = x * w
  const yz = y * z, yw = y * w, zw = z * w
  return [
    1 - 2 * (y2 + z2), 2 * (xy - zw), 2 * (xz + yw),
    2 * (xy + zw), 1 - 2 * (x2 + z2), 2 * (yz - xw),
    2 * (xz - yw), 2 * (yz + xw), 1 - 2 * (x2 + y2),
  ]
}

export default {
  name: 'ManChart',
  data() {
    return {
      scene: null,
      camera: null,
      renderer: null,
      controls: null,
      modelData: null,
      rightModelData: null,
      mesh: null,
      geometry: null,
      rightMesh: null,
      rightGeometry: null,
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
      this.updateManoPose()
    },
  },
  async mounted() {
    await this.loadModel()
    this.$nextTick(() => {
      this.initThree()
      this.buildMesh()
      this.buildRightMesh()
      this.updateManoPose()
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
    if (this.rightMesh) {
      this.rightMesh.geometry.dispose()
      this.rightMesh.material.dispose()
    }
  },
  methods: {
    getManoData(frameIndex, manoKey) {
      if (this.currentEpisodeId === null || this.currentEpisodeId === undefined) return null
      const frames = getEpisodeFrames(this.currentEpisodeId)
      if (!frames || !frames[frameIndex]) return null
      return frames[frameIndex][manoKey] || null
    },

    getLeftMano(frameIndex) {
      return this.getManoData(frameIndex, 'observation.left_hand_mano')
    },

    getRightMano(frameIndex) {
      return this.getManoData(frameIndex, 'observation.right_hand_mano')
    },

    getCameraData(frameIndex) {
      if (this.currentEpisodeId === null || this.currentEpisodeId === undefined) return null
      const frames = getEpisodeFrames(this.currentEpisodeId)
      if (!frames || !frames[frameIndex]) return null
      const posArr = frames[frameIndex]['base_0_camera/position']
      const quatArr = frames[frameIndex]['base_0_camera/quaternion_xyzw']
      if (!posArr || posArr.length < 4 || !quatArr || quatArr.length < 5) return null
      return {
        position: [posArr[1], posArr[2], posArr[3]],
        quaternion: [quatArr[1], quatArr[2], quatArr[3], quatArr[4]],
      }
    },

    async loadModel() {
      try {
        const leftUrl = new URL('../../assets/model/MANO_LEFT.json', import.meta.url)
        const leftResp = await fetch(leftUrl)
        if (!leftResp.ok) throw new Error(`HTTP ${leftResp.status}`)
        this.modelData = await leftResp.json()

        const rightUrl = new URL('../../assets/model/MANO_RIGHT.json', import.meta.url)
        const rightResp = await fetch(rightUrl)
        if (!rightResp.ok) throw new Error(`HTTP ${rightResp.status}`)
        this.rightModelData = await rightResp.json()
      } catch (e) {
        console.warn('[ManChart] Failed to load MANO model:', e)
      }
    },

    initThree() {
      const container = this.$refs.containerRef
      if (!container) return

      const width = container.clientWidth
      const height = container.clientHeight

      this.scene = new THREE.Scene()
      this.scene.background = new THREE.Color(0x1a1a2e)

      this.camera = new THREE.PerspectiveCamera(50, width / height, 0.01, 10)
      this.camera.position.set(0.5, 0.1, 0.5)
      this.camera.lookAt(0, 0.05, 0)

      this.renderer = new THREE.WebGLRenderer({ antialias: true })
      this.renderer.setSize(width, height)
      this.renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2))
      container.appendChild(this.renderer.domElement)

      this.controls = new OrbitControls(this.camera, this.renderer.domElement)
      this.controls.enableDamping = true
      this.controls.dampingFactor = 0.1
      this.controls.target.set(0, -0.05, 0)
      this.controls.update()

      const ambientLight = new THREE.AmbientLight(0xffffff, 0.7)
      this.scene.add(ambientLight)

      const dirLight = new THREE.DirectionalLight(0xffffff, 0.9)
      dirLight.position.set(0.5, 1, 0.8)
      this.scene.add(dirLight)

      const dirLight2 = new THREE.DirectionalLight(0x8888ff, 0.3)
      dirLight2.position.set(-0.5, -0.3, -0.5)
      this.scene.add(dirLight2)

      const gridHelper = new THREE.GridHelper(0.3, 8, 0x444466, 0x333355)
      gridHelper.position.y = -0.15
      this.scene.add(gridHelper)

      const origin = new THREE.Vector3(0, -0.04, 0)
      const length = 0.12
      const headLength = 0.02
      const headWidth = 0.012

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

      this.isInitialized = true
      this.animate()
    },

    buildMesh() {
      if (!this.modelData) return
      const { v_template, f } = this.modelData
      const faceIndices = []
      for (const tri of f) {
        faceIndices.push(tri[0], tri[1], tri[2])
      }

      const vNum = v_template.length
      const flatPos = new Float32Array(vNum * 3)
      for (let i = 0; i < vNum; i++) {
        flatPos[i * 3] = v_template[i][0]
        flatPos[i * 3 + 1] = v_template[i][1]
        flatPos[i * 3 + 2] = v_template[i][2]
      }

      this.geometry = new THREE.BufferGeometry()
      this.geometry.setAttribute('position', new THREE.BufferAttribute(flatPos, 3))
      this.geometry.setIndex(faceIndices)
      this.geometry.computeVertexNormals()

      const material = new THREE.MeshPhongMaterial({
        color: 0xf0c8a0,
        specular: 0x555555,
        shininess: 30,
        side: THREE.DoubleSide,
      })
      this.mesh = new THREE.Mesh(this.geometry, material)
      this.scene.add(this.mesh)
    },

    buildRightMesh() {
      if (!this.rightModelData) return
      const { v_template, f } = this.rightModelData
      const faceIndices = []
      for (const tri of f) {
        faceIndices.push(tri[0], tri[1], tri[2])
      }

      const vNum = v_template.length
      const flatPos = new Float32Array(vNum * 3)
      for (let i = 0; i < vNum; i++) {
        flatPos[i * 3] = v_template[i][0]
        flatPos[i * 3 + 1] = v_template[i][1]
        flatPos[i * 3 + 2] = v_template[i][2]
      }

      this.rightGeometry = new THREE.BufferGeometry()
      this.rightGeometry.setAttribute('position', new THREE.BufferAttribute(flatPos, 3))
      this.rightGeometry.setIndex(faceIndices)
      this.rightGeometry.computeVertexNormals()

      const material = new THREE.MeshPhongMaterial({
        color: 0xc8d8f0,
        specular: 0x555555,
        shininess: 30,
        side: THREE.DoubleSide,
      })
      this.rightMesh = new THREE.Mesh(this.rightGeometry, material)
      this.scene.add(this.rightMesh)
    },

    updateManoPose() {
      if (!this.isInitialized) return
      const frameIndex = this.currentFrameIndex
      if (frameIndex === this.lastFrameIndex) return
      this.lastFrameIndex = frameIndex
      this.displayFrame = frameIndex

      const leftMano = this.getLeftMano(frameIndex)
      const rightMano = this.getRightMano(frameIndex)
      const camera = this.getCameraData(frameIndex)

      if (leftMano && leftMano.length >= 61 && this.modelData && this.mesh) {
        this.applyManoPose(leftMano, this.modelData, this.mesh, this.geometry, camera)
        this.mesh.visible = true
      } else if (this.mesh) {
        this.mesh.visible = false
      }

      if (rightMano && rightMano.length >= 61 && this.rightModelData && this.rightMesh) {
        this.applyManoPose(rightMano, this.rightModelData, this.rightMesh, this.rightGeometry, camera)
        this.rightMesh.visible = true
      } else if (this.rightMesh) {
        this.rightMesh.visible = false
      }
    },

    applyManoPose(mano, modelData, mesh, geometry, camera) {
      const globalOrient = mano.slice(0, 3)
      const handPose = mano.slice(3, 48)
      const betas = mano.slice(48, 58)
      const transl = mano.slice(58, 61)

      const { v_template, shapedirs, J_regressor, weights, posedirs, kintree_table } = modelData

      const vNum = v_template.length
      const numJoints = 16

      const vFlat = new Float32Array(vNum * 3)
      for (let i = 0; i < vNum; i++) {
        vFlat[i * 3] = v_template[i][0]
        vFlat[i * 3 + 1] = v_template[i][1]
        vFlat[i * 3 + 2] = v_template[i][2]
      }

      const shapedirsFlat = new Float32Array(vNum * 3 * 10)
      for (let i = 0; i < vNum; i++) {
        for (let c = 0; c < 3; c++) {
          const row = shapedirs[i][c]
          const offset = (i * 3 + c) * 10
          for (let b = 0; b < 10; b++) {
            shapedirsFlat[offset + b] = row[b]
          }
        }
      }

      const posedirsFlat = new Float32Array(vNum * 3 * 135)
      for (let i = 0; i < vNum; i++) {
        for (let c = 0; c < 3; c++) {
          const row = posedirs[i][c]
          const offset = (i * 3 + c) * 135
          for (let p = 0; p < 135; p++) {
            posedirsFlat[offset + p] = row[p]
          }
        }
      }

      const weightsFlat = new Float32Array(vNum * numJoints)
      for (let i = 0; i < vNum; i++) {
        for (let j = 0; j < numJoints; j++) {
          weightsFlat[i * numJoints + j] = weights[i][j]
        }
      }

      const JregFlat = new Float32Array(numJoints * vNum)
      for (let j = 0; j < numJoints; j++) {
        for (let v = 0; v < vNum; v++) {
          JregFlat[j * vNum + v] = J_regressor[j][v]
        }
      }

      // 1. v_shaped = v_template + shapedirs @ betas
      const v_shaped = new Float32Array(vNum * 3)
      for (let i = 0; i < vNum * 3; i++) {
        let val = vFlat[i]
        for (let b = 0; b < 10; b++) {
          val += shapedirsFlat[i * 10 + b] * betas[b]
        }
        v_shaped[i] = val
      }

      // 2. J = J_regressor @ v_shaped
      const J = new Float32Array(numJoints * 3)
      for (let j = 0; j < numJoints; j++) {
        for (let c = 0; c < 3; c++) {
          let sum = 0
          for (let v = 0; v < vNum; v++) {
            sum += JregFlat[j * vNum + v] * v_shaped[v * 3 + c]
          }
          J[j * 3 + c] = sum
        }
      }

      // 3. lrotmin: Rodrigues(I) - I for joints 1..15
      const fullPose = new Float32Array(48)
      fullPose[0] = globalOrient[0]; fullPose[1] = globalOrient[1]; fullPose[2] = globalOrient[2]
      for (let i = 0; i < 45; i++) fullPose[3 + i] = handPose[i]

      const poseMap = new Float32Array(135)
      let idx = 0
      for (let j = 1; j < 16; j++) {
        const b = j * 3
        const R = rodrigues([fullPose[b], fullPose[b + 1], fullPose[b + 2]])
        poseMap[idx++] = R[0] - 1
        poseMap[idx++] = R[1]
        poseMap[idx++] = R[2]
        poseMap[idx++] = R[3]
        poseMap[idx++] = R[4] - 1
        poseMap[idx++] = R[5]
        poseMap[idx++] = R[6]
        poseMap[idx++] = R[7]
        poseMap[idx++] = R[8] - 1
      }

      // 4. v_posed = v_shaped + posedirs @ poseMap
      const v_posed = new Float32Array(vNum * 3)
      for (let i = 0; i < vNum * 3; i++) {
        let val = v_shaped[i]
        for (let p = 0; p < 135; p++) {
          val += posedirsFlat[i * 135 + p] * poseMap[p]
        }
        v_posed[i] = val
      }

      // 5. LBS global transformations
      const A_global = []
      const kt = kintree_table

      for (let j = 0; j < numJoints; j++) {
        const b = j * 3
        const R = rodrigues([fullPose[b], fullPose[b + 1], fullPose[b + 2]])
        if (j === 0) {
          A_global.push(mat4FromRotTrans(R, [J[0], J[1], J[2]]))
        } else {
          const parentIdx = kt[0][j]
          const parentA = A_global[parentIdx]
          const offset = [
            J[b] - J[parentIdx * 3],
            J[b + 1] - J[parentIdx * 3 + 1],
            J[b + 2] - J[parentIdx * 3 + 2],
          ]
          A_global.push(mat4Mul(parentA, mat4FromRotTrans(R, offset)))
        }
      }

      // A_rest = A_global * [I, -J; 0, 1]
      const A_rest = []
      for (let j = 0; j < numJoints; j++) {
        const b = j * 3
        const negJ = new Float32Array([-J[b], -J[b + 1], -J[b + 2], 1])
        const jWorld = mat4Transform44(A_global[j], negJ)
        const M = new Float32Array(A_global[j])
        M[3] = jWorld[0]
        M[7] = jWorld[1]
        M[11] = jWorld[2]
        A_rest.push(M)
      }

      // 6. Blend skinning
      const posAttr = geometry.attributes.position
      const pos = posAttr.array

      for (let v = 0; v < vNum; v++) {
        const b = v * 3
        const vh = [v_posed[b], v_posed[b + 1], v_posed[b + 2], 1]
        let fx = 0, fy = 0, fz = 0

        const wOff = v * numJoints
        for (let j = 0; j < numJoints; j++) {
          const w = weightsFlat[wOff + j]
          if (w < 1e-6) continue
          const M = A_rest[j]
          fx += w * (M[0] * vh[0] + M[1] * vh[1] + M[2] * vh[2] + M[3])
          fy += w * (M[4] * vh[0] + M[5] * vh[1] + M[6] * vh[2] + M[7])
          fz += w * (M[8] * vh[0] + M[9] * vh[1] + M[10] * vh[2] + M[11])
        }

        let wx = fx + transl[0]
        let wy = fy + transl[1]
        let wz = fz + transl[2]

        if (camera) {
          const R = quatToRotMat(camera.quaternion)
          pos[b] = R[0] * wx + R[1] * wy + R[2] * wz + camera.position[0]
          pos[b + 1] = -(R[3] * wx + R[4] * wy + R[5] * wz + camera.position[1])
          pos[b + 2] = -(R[6] * wx + R[7] * wy + R[8] * wz + camera.position[2])
        } else {
          pos[b] = wx
          pos[b + 1] = -wy
          pos[b + 2] = -wz
        }
      }

      posAttr.needsUpdate = true
      geometry.computeVertexNormals()
    },

    animate() {
      this.animationId = requestAnimationFrame(() => this.animate())
      this.controls.update()
      this.renderer.render(this.scene, this.camera)
    },
  },
}
</script>

<style scoped>
.mano-chart {
  flex: 1;
  overflow: hidden;
  position: relative;
  background: #1a1a2e;
  min-height: 180px;
}

.three-container {
  width: 100%;
  height: 100%;
  min-height: 160px;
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