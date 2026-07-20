<template>
  <div class="camera-view-container">
    <div class="camera-grid">
      <div v-for="cam in cameraViews" :key="cam.key" class="camera-tile">
        <div class="camera-label">{{ cam.label }}</div>
        <div class="camera-frame">
          <template v-if="currentEpisodeId !== null && currentEpisodeId !== undefined">
            <video
              :key="currentEpisodeId + '-' + cam.key"
              :data-camera="cam.key"
              :src="videoSrc(cam.key)"
              :playbackRate="speed"
              preload="metadata"
              playsinline
              muted
              @loadedmetadata="onLoadedMetadata($event, cam.key)"
              @timeupdate="onTimeUpdate($event, cam.key)"
              @progress="onProgress($event, cam.key)"
              @error="onError($event, cam.key)"
              @waiting="onWaiting(cam.key)"
              @canplay="onCanPlay(cam.key)"
              @ended="onEnded"
            ></video>
            <div v-if="videoStates[cam.key]?.loading" class="frame-placeholder">
              <i class="el-icon-video-camera" style="font-size: 36px; color: #dcdfe6"></i>
              <span style="font-size: 11px; color: #909399; margin-top: 4px;">加载中...</span>
            </div>
            <div v-else-if="videoStates[cam.key]?.error" class="frame-error">
              <i class="el-icon-warning-outline" style="font-size: 24px;"></i>
              <span>视频加载失败</span>
            </div>
          </template>
          <div v-else class="frame-placeholder">
            <i class="el-icon-video-camera" style="font-size: 36px; color: #dcdfe6"></i>
          </div>
          <div class="frame-overlay">
            <span>{{ formatTime(currentVideoTime) }}</span>
            <span class="overlay-sep">/</span>
            <span>{{ formatTime(durations[cam.key]) }}</span>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
import { mapState } from 'vuex'
import { CAMERA_VIEWS, API_BASE_URL } from '@/constants'

function formatTime(seconds) {
  if (!seconds || !isFinite(seconds)) return '00:00'
  const m = Math.floor(seconds / 60)
  const s = Math.floor(seconds % 60)
  return `${String(m).padStart(2, '0')}:${String(s).padStart(2, '0')}`
}

export default {
  name: 'CameraView',
  data() {
    return {
      durations: {},
      bufferedRanges: {},
      videoStates: {},
      currentVideoTime: 0,
      _isInternalSeek: false
    }
  },
  computed: {
    ...mapState('player', ['currentFrameIndex', 'totalFrames', 'isPlaying', 'speed', 'fps']),
    ...mapState('dataset', ['currentEpisodeId', 'currentVideos', 'currentVideoNames', 'cameraViews', 'showLables']),
    token() {
      return this.$store.state.dataset?.currentEpisode?.token || ''
    }
  },
  watch: {
    isPlaying(playing) {
      this.cameraViews.forEach(cam => {
        const video = this.getVideoEl(cam.key)
        if (!video) return
        if (playing) {
          video.play().catch(() => {})
        } else {
          video.pause()
        }
      })
    },
    currentFrameIndex(index) {
      if (this._isInternalSeek) {
        this._isInternalSeek = false
        return
      }
      this.cameraViews.forEach(cam => {
        const video = this.getVideoEl(cam.key)
        const state = this.videoStates[cam.key]
        if (!video || !video.duration || state?.loading) return
        const targetTime = index / this.fps
        if (Math.abs(video.currentTime - targetTime) > 0.5 / this.fps) {
          video.currentTime = targetTime
        }
      })
    },
    speed(val) {
      this.cameraViews.forEach(cam => {
        const video = this.getVideoEl(cam.key)
        if (video) video.playbackRate = val
      })
    },
    currentEpisodeId() {
      this.resetVideoState()
    }
  },
  methods: {
    formatTime,

    getVideoEl(cameraKey) {
      return this.$el.querySelector(`video[data-camera="${cameraKey}"]`)
    },

    videoSrc(cameraKey) {
      console.log(JSON.stringify(import.meta.env))

      if (this.currentEpisodeId === null || this.currentEpisodeId === undefined) return null
      const params = new URLSearchParams({ camera: cameraKey })
      if (this.token) {
        params.set('token', this.token)
      }
      return `${API_BASE_URL}/video/${this.currentEpisodeId}?${params.toString()}`
    },

    resetVideoState() {
      this.durations = {}
      this.bufferedRanges = {}
      this.videoStates = {}
      this.currentVideoTime = 0
      this.$store.commit('player/SET_VIDEO_TIME', 0)
    },

    onLoadedMetadata(event, cameraKey) {
      const video = event.target
      this.$set(this.durations, cameraKey, video.duration)
      video.playbackRate = this.speed
    },

    onTimeUpdate(event, cameraKey) {
      const video = event.target
      this.currentVideoTime = video.currentTime
      this.$store.commit('player/SET_VIDEO_TIME', video.currentTime)
      if (!video.duration) return
      const frameIndex = Math.round(video.currentTime * this.fps)
      if (frameIndex !== this.currentFrameIndex) {
        this._isInternalSeek = true
        this.$store.commit('player/SET_CURRENT_FRAME',
          Math.min(frameIndex, this.totalFrames - 1)
        )
      }
    },

    onProgress(event, cameraKey) {
      const video = event.target
      if (video.buffered.length > 0) {
        const ranges = []
        for (let i = 0; i < video.buffered.length; i++) {
          ranges.push({
            start: video.buffered.start(i),
            end: video.buffered.end(i)
          })
        }
        this.$set(this.bufferedRanges, cameraKey, ranges)
      }
    },

    onError(event, cameraKey) {
      const video = event.target
      this.$set(this.videoStates, cameraKey, {
        loading: false,
        error: true
      })
      if (video.error) {
        console.warn(`[CameraView] ${cameraKey} video error:`, video.error.message || video.error.code)
        if (video.error.code === MediaError.MEDIA_ERR_NETWORK) {
          video.load()
        }
      }
    },

    onWaiting(cameraKey) {
      const current = this.videoStates[cameraKey] || {}
      this.$set(this.videoStates, cameraKey, {
        ...current,
        loading: true,
        error: false
      })
    },

    onCanPlay(cameraKey) {
      this.$set(this.videoStates, cameraKey, {
        loading: false,
        error: false
      })
    },

    onEnded() {
      this.$store.commit('player/SET_PLAYING', false)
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
  background: #111;
}

.camera-frame video {
  width: 100%;
  height: 100%;
  object-fit: contain;
  display: block;
}

.frame-placeholder {
  position: absolute;
  inset: 0;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  background: #1a1a2e;
  z-index: 1;
  pointer-events: none;
}

.frame-error {
  position: absolute;
  inset: 0;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 4px;
  background: rgba(26, 26, 46, 0.9);
  color: #f56c6c;
  font-size: 12px;
  z-index: 1;
  pointer-events: none;
}

.frame-overlay {
  position: absolute;
  bottom: 6px;
  right: 6px;
  background: rgba(0, 0, 0, 0.6);
  color: #fff;
  padding: 2px 8px;
  border-radius: 3px;
  font-size: 11px;
  font-family: monospace;
  display: flex;
  align-items: center;
  gap: 2px;
  line-height: 1.4;
  z-index: 2;
  pointer-events: none;
}

.overlay-sep {
  opacity: 0.5;
  margin: 0 1px;
}
</style>
