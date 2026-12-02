<script setup>
import { ref, computed, onMounted, onUnmounted } from 'vue'

const props = defineProps({
  photos: { type: Array, default: () => [] },
  startIndex: { type: Number, default: 0 },
  bgmUrl: { type: String, default: '' }
})
const emit = defineEmits(['close'])

const INTERVAL = 4000

const index = ref(Math.min(props.startIndex, Math.max(0, props.photos.length - 1)))
const playing = ref(true)
const showControls = ref(true)
const rootEl = ref(null)

const audioEl = ref(null)
const musicInput = ref(null)
const musicName = ref('')
const musicUrl = ref('')
const musicOn = ref(false)
const volume = ref(0.6)

let slideTimer = null
let idleTimer = null
const playEpoch = ref(0)

const current = computed(() => props.photos[index.value] || null)
const progressKey = computed(() => `${index.value}-${playEpoch.value}`)

function next() {
  if (!props.photos.length) return
  index.value = (index.value + 1) % props.photos.length
}
function prev() {
  if (!props.photos.length) return
  index.value = (index.value - 1 + props.photos.length) % props.photos.length
}
function startTimer() {
  stopTimer()
  playEpoch.value++
  if (props.photos.length > 1 && playing.value) slideTimer = setInterval(next, INTERVAL)
}
function stopTimer() {
  if (slideTimer) {
    clearInterval(slideTimer)
    slideTimer = null
  }
}
function togglePlay() {
  playing.value = !playing.value
  if (playing.value) startTimer()
  else stopTimer()
}
function poke() {
  showControls.value = true
  clearTimeout(idleTimer)
  idleTimer = setTimeout(() => {
    showControls.value = false
  }, 3000)
}
function toggleFullscreen() {
  if (document.fullscreenElement) document.exitFullscreen?.()
  else rootEl.value?.requestFullscreen?.().catch(() => {})
}
function close() {
  emit('close')
}

function playSrc(src, name) {
  if (!audioEl.value) return
  audioEl.value.src = src
  audioEl.value.loop = true
  audioEl.value.volume = volume.value
  musicName.value = name || ''
  audioEl.value.play().then(() => (musicOn.value = true)).catch(() => (musicOn.value = false))
}
function pickMusic() {
  musicInput.value?.click()
}
function onMusicPick(e) {
  const file = (e.target.files || [])[0]
  if (!file) return
  if (musicUrl.value) URL.revokeObjectURL(musicUrl.value)
  musicUrl.value = URL.createObjectURL(file)
  playSrc(musicUrl.value, file.name)
  e.target.value = ''
}
function toggleMusic() {
  if (!audioEl.value || !audioEl.value.src) {
    pickMusic()
    return
  }
  if (audioEl.value.paused) {
    audioEl.value.play().then(() => (musicOn.value = true)).catch(() => {})
  } else {
    audioEl.value.pause()
    musicOn.value = false
  }
}
function onVolume() {
  if (audioEl.value) audioEl.value.volume = volume.value
}

function onKey(e) {
  if (e.key === 'ArrowLeft') {
    prev()
    startTimer()
  } else if (e.key === 'ArrowRight') {
    next()
    startTimer()
  } else if (e.key === ' ') {
    e.preventDefault()
    togglePlay()
  } else if (e.key === 'Escape') {
    close()
  } else if (e.key === 'f' || e.key === 'F') {
    toggleFullscreen()
  } else if (e.key === 'm' || e.key === 'M') {
    toggleMusic()
  }
}

onMounted(() => {
  startTimer()
  poke()
  if (props.bgmUrl) {
    playSrc(props.bgmUrl, decodeURIComponent(props.bgmUrl.split('/').pop() || ''))
  }
  rootEl.value?.requestFullscreen?.().catch(() => {})
  window.addEventListener('keydown', onKey)
})
onUnmounted(() => {
  stopTimer()
  clearTimeout(idleTimer)
  window.removeEventListener('keydown', onKey)
  if (audioEl.value) audioEl.value.pause()
  if (musicUrl.value) URL.revokeObjectURL(musicUrl.value)
  if (document.fullscreenElement) document.exitFullscreen?.()
})
</script>

<template>
  <div ref="rootEl" class="slideshow" @mousemove="poke">
    <div class="ss-bg" :style="current ? { backgroundImage: `url(${current.origin_url})` } : {}"></div>

    <div class="ss-count" v-show="showControls">{{ index + 1 }} / {{ photos.length }}</div>
    <button class="ss-close" v-show="showControls" @click="close">× 退出</button>

    <img
      v-if="current"
      :key="current.id"
      class="ss-img"
      :src="current.origin_url"
      :alt="current.original_name"
    />

    <div
      v-if="playing && photos.length > 1"
      :key="progressKey"
      class="ss-progress"
      :style="{ animationDuration: INTERVAL + 'ms' }"
    ></div>

    <div v-if="current" class="ss-info" v-show="showControls">
      <h3>{{ current.original_name }}</h3>
      <p>
        {{ (current.taken_at || '').replace('T', ' ').slice(0, 19) }}
        <span v-if="current.description"> · {{ current.description }}</span>
      </p>
      <p v-if="musicName" class="ss-music-now">♪ {{ musicName }}</p>
    </div>

    <div class="ss-controls" v-show="showControls">
      <button title="上一张" @click="prev">‹</button>
      <button :title="playing ? '暂停' : '播放'" @click="togglePlay">{{ playing ? '⏸' : '▶' }}</button>
      <button title="下一张" @click="next">›</button>
      <span class="ss-sep"></span>
      <button
        class="ss-music"
        :class="{ on: musicOn }"
        :title="musicName ? '背景音乐：' + musicName + '（点击暂停/播放）' : '选择背景音乐'"
        @click="toggleMusic"
      >🎵</button>
      <input v-model.number="volume" class="ss-vol" type="range" min="0" max="1" step="0.05" title="音量" @input="onVolume" />
      <button title="全屏" @click="toggleFullscreen">⛶</button>
    </div>

    <audio ref="audioEl" loop></audio>
    <input ref="musicInput" type="file" accept="audio/*" hidden @change="onMusicPick" />
  </div>
</template>