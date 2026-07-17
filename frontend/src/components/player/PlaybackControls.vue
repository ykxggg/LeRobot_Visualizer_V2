<template>
  <div class="playback-controls">
    <div class="controls-inner">
      <!-- 倍速切换 -->
      <el-select
        v-model="currentSpeed"
        size="mini"
        class="speed-select"
        @change="onSpeedChange"
      >
        <el-option
          v-for="s in speedOptions"
          :key="s"
          :label="`${s}x`"
          :value="s"
        />
      </el-select>

      <!-- 前一帧 -->
      <el-button
        icon="el-icon-d-arrow-left"
        size="mini"
        circle
        :disabled="currentFrameIndex <= 0"
        @click="prevFrame"
      />

      <!-- 播放/暂停 -->
      <el-button
        :icon="isPlaying ? 'el-icon-video-pause' : 'el-icon-video-play'"
        size="mini"
        circle
        type="primary"
        @click="togglePlay"
      />

      <!-- 后一帧 -->
      <el-button
        icon="el-icon-d-arrow-right"
        size="mini"
        circle
        :disabled="currentFrameIndex >= totalFrames - 1"
        @click="nextFrame"
      />

      <!-- 进度条 -->
      <div class="progress-slider" ref="slider">
        <el-slider
          v-model="sliderValue"
          :max="totalFrames - 1"
          :show-tooltip="false"
          :disabled="totalFrames <= 0"
          @input="onSliderInput"
          @change="onSliderChange"
        />
      </div>

      <!-- 时间显示 -->
      <div class="time-display">
        <span class="time-current">{{ currentTimeStr }}</span>
        <span class="time-separator">/</span>
        <span class="time-total">{{ totalTimeStr }}</span>
      </div>

      <!-- 帧计数 -->
      <div class="frame-count">
        <span class="frame-current">{{ currentFrameIndex }}</span>
        <span class="frame-separator">共</span>
        <span class="frame-total">{{ totalFrames }}</span>
      </div>

      <!-- FPS 显示 -->
      <div class="fps-display">{{ fps }} FPS</div>
    </div>
  </div>
</template>

<script>
import { mapState, mapGetters, mapActions } from 'vuex'
import { SPEED_OPTIONS } from '@/constants'
import { formatTime, formatSeconds } from '@/utils'

export default {
  name: 'PlaybackControls',
  data() {
    return {
      speedOptions: SPEED_OPTIONS,
      sliderValue: 0,
      isDragging: false
    }
  },
  computed: {
    ...mapState('player', [
      'currentFrameIndex',
      'totalFrames',
      'isPlaying',
      'speed',
      'fps'
    ]),
    ...mapGetters('player', ['currentTime', 'totalTime']),
    currentSpeed: {
      get() {
        return this.$store.state.player.speed
      },
      set(val) {
        // handled by @change
      }
    },
    currentTimeStr() {
      return formatSeconds(this.currentTime)
    },
    totalTimeStr() {
      return formatSeconds(this.totalTime)
    }
  },
  watch: {
    currentFrameIndex(val) {
      if (!this.isDragging) {
        this.sliderValue = val
      }
    }
  },
  methods: {
    ...mapActions('player', ['togglePlayback', 'setPlaybackSpeed', 'seekToFrame']),
    togglePlay() {
      this.togglePlayback()
    },
    prevFrame() {
      if (this.currentFrameIndex > 0) {
        this.seekToFrame(this.currentFrameIndex - 1)
      }
    },
    nextFrame() {
      if (this.currentFrameIndex < this.totalFrames - 1) {
        this.seekToFrame(this.currentFrameIndex + 1)
      }
    },
    onSpeedChange(speed) {
      this.setPlaybackSpeed(speed)
    },
    // 滑块拖拽中 - 实时更新但不跳帧
    onSliderInput(val) {
      this.isDragging = true
      this.sliderValue = val
    },
    // 滑块拖拽结束 - 跳帧
    onSliderChange(val) {
      this.isDragging = false
      this.seekToFrame(val)
    }
  }
}
</script>

<style scoped>
.playback-controls {
  position: absolute;
  bottom: 0;
  left: 0;
  right: 0;
  height: 56px;
  background: #fff;
  border-top: 1px solid #e4e7ed;
  display: flex;
  align-items: center;
  padding: 0 16px;
  z-index: 20;
}

.controls-inner {
  display: flex;
  align-items: center;
  gap: 12px;
  width: 100%;
}

.speed-select {
  width: 60px;
}

.progress-slider {
  flex: 1;
  min-width: 100px;
}

.progress-slider >>> .el-slider__runway {
  height: 4px;
}

.progress-slider >>> .el-slider__bar {
  background: #409eff;
  height: 4px;
}

.time-display {
  display: flex;
  align-items: center;
  gap: 2px;
  font-family: monospace;
  font-size: 12px;
  color: #606266;
  white-space: nowrap;
}

.time-current {
  color: #409eff;
  font-weight: 600;
}

.time-separator {
  color: #c0c4cc;
}

.time-total {
  color: #909399;
}

.frame-count {
  display: flex;
  align-items: center;
  gap: 2px;
  font-family: monospace;
  font-size: 12px;
  color: #909399;
  white-space: nowrap;
}

.frame-current {
  color: #409eff;
  font-weight: 600;
}

.frame-separator {
  color: #c0c4cc;
}

.frame-total {
  color: #909399;
}

.fps-display {
  font-size: 11px;
  color: #909399;
  font-family: monospace;
  white-space: nowrap;
}
</style>
