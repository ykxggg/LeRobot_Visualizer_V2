<template>
  <div class="episode-list-container">
    <!-- 搜索框 -->
    <div class="search-box">
      <el-input
        v-model="searchQuery"
        size="small"
        placeholder="搜索Episodes..."
        prefix-icon="el-icon-search"
        clearable
        @input="onSearch"
      />
    </div>

    <!-- Episodes -->
    <div class="episode-scroll" ref="scrollContainer">
      <div
        v-for="ep in filteredEpisodes"
        :key="ep.episode_id"
        class="episode-item"
        :class="{ active: ep.episode_id === currentEpisodeId }"
        @click="selectEpisode(ep.episode_id)"
      >
        <div class="episode-task" :title="ep.task">{{ ep.task }}</div>
        <div class="episode-time">{{ ep.timestamp }}</div>
      </div>

      <!-- 空状态 -->
      <div v-if="filteredEpisodes.length === 0" class="episode-empty">
        暂无数据
      </div>
    </div>

    <!-- 底部统计 -->
    <div class="episode-footer">
      <span>共 {{ filteredEpisodes.length }} 条任务</span>
    </div>
  </div>
</template>

<script>
import { mapState, mapGetters, mapActions } from 'vuex'
import { debounce } from '@/utils'

export default {
  name: 'EpisodeList',
  computed: {
    ...mapState('dataset', ['currentEpisodeId', 'searchQuery', 'loading']),
    ...mapGetters('dataset', ['filteredEpisodes']),
    searchQuery: {
      get() {
        return this.$store.state.dataset.searchQuery
      },
      set(val) {
        this.$store.commit('dataset/SET_SEARCH_QUERY', val)
      }
    }
  },
  methods: {
    ...mapActions('dataset', ['loadEpisodeData', 'setSearchQuery']),
    ...mapActions('player', ['pausePlayback']),
    onSearch: debounce(function () {
      // 防抖搜索
    }, 200),
    selectEpisode(episodeId) {
      if (this.currentEpisodeId === episodeId) return
      this.pausePlayback()
      this.loadEpisodeData(episodeId)
    }
  }
}
</script>

<style scoped>
.episode-list-container {
  display: flex;
  flex-direction: column;
  height: 100%;
  overflow: hidden;
}

.search-box {
  padding: 8px;
  flex-shrink: 0;
}

.episode-scroll {
  flex: 1;
  overflow-y: auto;
  padding: 0;
}

.episode-scroll::-webkit-scrollbar {
  width: 4px;
}

.episode-scroll::-webkit-scrollbar-thumb {
  background: #dcdfe6;
  border-radius: 2px;
}

.episode-item {
  padding: 8px 12px;
  cursor: pointer;
  border-bottom: 1px solid #f2f2f2;
  transition: background 0.15s;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
}

.episode-item:nth-child(odd) {
  background: #fafafa;
}

.episode-item:hover {
  background: #ecf5ff;
}

.episode-item.active {
  background: #409eff;
  color: #fff;
}

.episode-item.active .episode-time {
  color: rgba(255, 255, 255, 0.85);
}

.episode-task {
  font-size: 12px;
  flex: 1;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  line-height: 1.4;
}

.episode-time {
  font-size: 11px;
  color: #909399;
  flex-shrink: 0;
  font-family: monospace;
}

.episode-empty {
  text-align: center;
  padding: 24px;
  color: #909399;
  font-size: 13px;
}

.episode-footer {
  flex-shrink: 0;
  padding: 6px 12px;
  border-top: 1px solid #e4e7ed;
  font-size: 12px;
  color: #909399;
  text-align: center;
}
</style>
