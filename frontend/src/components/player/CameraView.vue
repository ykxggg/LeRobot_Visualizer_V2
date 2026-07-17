<template>
  <div class="camera-view-container">
    <!-- 平铺显示所有相机 -->
    <div class="camera-grid">
      <div v-for="cam in cameraViews" :key="cam.key" class="camera-tile">
        <div class="camera-label">{{ cam.label }}</div>
        <div class="camera-frame">
          <img
            v-if="frameSrc(cam.key)"
            :src="frameSrc(cam.key)"
            class="frame-image"
            alt="camera frame"
          />
          <div v-else class="frame-placeholder">
            <i class="el-icon-video-camera" style="font-size: 36px; color: #dcdfe6"></i>
          </div>
          <div class="frame-overlay">
            Frame: {{ currentFrameIndex }}
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
import { mapState } from 'vuex'
import { CAMERA_VIEWS } from '@/constants'
import { generateMockFrame } from '@/mock'

export default {
  name: 'CameraView',
  data() {
    return {
      cameraViews: CAMERA_VIEWS
    }
  },
  computed: {
    ...mapState('player', ['currentFrameIndex', 'totalFrames', 'frameCache'])
  },
  watch: {
    currentFrameIndex: {
      immediate: true,
      handler(newIndex) {
        if (newIndex == null) return
        // 为所有相机加载当前帧
        this.cameraViews.forEach((cam) => {
          this.loadFrameImage(newIndex, cam.key)
        })
      }
    }
  },
  methods: {
    /** 获取指定相机的帧图片 */
    frameSrc(camera) {
      const cache = this.frameCache[this.currentFrameIndex]
      if (cache && cache[camera]) {
        return cache[camera]
      }
      return null
    },
    /** 加载/生成帧图片 */
    loadFrameImage(frameIndex, camera) {
      if (frameIndex == null) return

      const cache = this.frameCache[frameIndex]
      if (cache && cache[camera]) return

      // 生成模拟帧图片（实际项目替换为 API 请求）
      const src = generateMockFrame(frameIndex, camera)
      this.$store.dispatch('player/cacheFrameImage', { frameIndex, camera, data: src })
    }
  }
}
</script>

<style scoped>
.camera-view-container {
  width: 100%;
  height: 100%;
  display: flex;
  flex-direction: column;
  overflow: hidden;
  padding: 4px;
  box-sizing: border-box;
}

.camera-grid {
  flex: 1;
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 6px;
  overflow: hidden;
}

.camera-tile {
  display: flex;
  flex-direction: column;
  overflow: hidden;
  background: #1a1a2e;
  border-radius: 4px;
  position: relative;
}

.camera-label {
  position: absolute;
  top: 6px;
  left: 6px;
  background: rgba(0, 0, 0, 0.6);
  color: #fff;
  padding: 1px 8px;
  border-radius: 3px;
  font-size: 11px;
  font-weight: 600;
  z-index: 1;
  text-transform: uppercase;
}

.camera-frame {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  overflow: hidden;
  position: relative;
}

.frame-image {
  width: 100%;
  height: 100%;
  object-fit: contain;
  display: block;
}

.frame-placeholder {
  display: flex;
  align-items: center;
  justify-content: center;
}

.frame-overlay {
  position: absolute;
  bottom: 6px;
  right: 6px;
  background: rgba(0, 0, 0, 0.6);
  color: #fff;
  padding: 1px 8px;
  border-radius: 3px;
  font-size: 10px;
  font-family: monospace;
}
</style>
