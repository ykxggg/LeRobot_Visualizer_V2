const cache = {
  episodes_data: null,
  episodes_meta: null,
  info: null,
}

export function setDataset(dataset) {
  cache.info = dataset.info
  cache.episodes_meta = dataset.episodes_meta
  cache.episodes_data = dataset.episodes_data
}

export function getEpisodeFrames(episodeId) {
  return cache.episodes_data?.[episodeId] || []
}

export function getEpisodeMeta(episodeId) {
  return cache.episodes_meta?.[episodeId] || null
}

export function getDatasetInfo() {
  return cache.info
}

export function clearCache() {
  cache.episodes_data = null
  cache.episodes_meta = null
  cache.info = null
}