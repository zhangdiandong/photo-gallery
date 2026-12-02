<script setup>
import { ref, watch, computed, onMounted, onUnmounted } from 'vue'
import { fetchSameDay } from '../api'

const props = defineProps({ photo: Object })
const emit = defineEmits(['close', 'save', 'delete', 'favorite', 'jump'])

const desc = ref('')
const locationName = ref('')
const sameDay = ref([])
let reqToken = 0

const imgEl = ref(null)
const zoomScale = ref(1)
const panX = ref(0)
const panY = ref(0)
const fitPct = ref(100)
const dragging = ref(false)
let dragStart = { x: 0, y: 0, px: 0, py: 0 }

watch(
  () => props.photo,
  async (p) => {
    zoomScale.value = 1
    panX.value = 0
    panY.value = 0
    fitPct.value = 100
    desc.value = p ? p.description || '' : ''
    locationName.value = ''
    if (!p) {
      sameDay.value = []
      return
    }
    const tok = ++reqToken
    try {
      const d = await fetchSameDay(p.id)
      if (tok === reqToken) sameDay.value = d.items || []
    } catch (e) {}
    const gps = p.meta?.gps
    if (gps && gps.lat != null && gps.lon != null) {
      try {
        const ctrl = new AbortController()
        const timer = setTimeout(() => ctrl.abort(), 4000)
        const url = `https://nominatim.openstreetmap.org/reverse?format=jsonv2&lat=${gps.lat}&lon=${gps.lon}&accept-language=zh-CN`
        const res = await fetch(url, { signal: ctrl.signal, headers: { Accept: 'application/json' } })
        clearTimeout(timer)
        if (res.ok) {
          const data = await res.json()
          locationName.value = data.display_name || ''
        }
      } catch (e) {}
    }
  },
  { immediate: true }
)

const currentIndex = computed(() => sameDay.value.findIndex((p) => p.id === props.photo?.id))
const dispIndex = computed(() => Math.max(0, currentIndex.value))
const sameDayTotal = computed(() => Math.max(1, sameDay.value.length))
const gps = computed(() => props.photo?.meta?.gps || null)

const zoomPct = computed(() => Math.round(fitPct.value * zoomScale.value))
const imgStyle = computed(() => ({
  transform: `translate(${panX.value}px, ${panY.value}px) scale(${zoomScale.value})`,
  cursor: zoomScale.value > 1 ? (dragging.value ? 'grabbing' : 'grab') : 'default'
}))

function onImgLoad() {
  const el = imgEl.value
  const p = props.photo
  if (!el) return
  const ow = p?.width || el.naturalWidth || 1
  const rect = el.getBoundingClientRect()
  const baseW = rect.width / (zoomScale.value || 1)
  if (baseW > 0 && ow > 0) fitPct.value = Math.max(1, Math.round((baseW / ow) * 100))
}

function clampScale(s) {
  return Math.min(10, Math.max(0.1, s))
}
function zoomOut() {
  zoomScale.value = clampScale(zoomScale.value / 1.25)
  if (zoomScale.value <= 1) {
    panX.value = 0
    panY.value = 0
  }
}
function zoomIn() {
  zoomScale.value = clampScale(zoomScale.value * 1.25)
}
function zoomReset() {
  if (!fitPct.value) return
  zoomScale.value = clampScale(100 / fitPct.value)
  panX.value = 0
  panY.value = 0
}

function onDown(e) {
  if (zoomScale.value <= 1) return
  dragging.value = true
  dragStart = { x: e.clientX, y: e.clientY, px: panX.value, py: panY.value }
}
function onMove(e) {
  if (!dragging.value) return
  panX.value = dragStart.px + (e.clientX - dragStart.x)
  panY.value = dragStart.py + (e.clientY - dragStart.y)
}
function onUp() {
  dragging.value = false
}

const sizeText = computed(() => {
  const s = props.photo?.file_size || 0
  if (s < 1024) return s + ' B'
  if (s < 1024 * 1024) return (s / 1024).toFixed(1) + ' KB'
  return (s / 1024 / 1024).toFixed(1) + ' MB'
})

const metaRows = computed(() => {
  const m = props.photo?.meta
  const rows = []
  if (m) {
    const cam = `${m.make || ''} ${m.model || ''}`.trim()
    if (cam) rows.push(['相机', cam])
    if (m.lens) rows.push(['镜头', m.lens])
    if (m.exposure) rows.push(['快门', m.exposure])
    if (m.f_number) rows.push(['光圈', m.f_number])
    if (m.iso) rows.push(['ISO', m.iso])
    if (m.focal_length) rows.push(['焦距', m.focal_length])
    if (m.datetime) rows.push(['拍摄', m.datetime])
  }
  if (gps.value) {
    rows.push(['地点', locationName.value || `${gps.value.lat}, ${gps.value.lon}`])
  }
  return rows
})

const mapUrl = computed(() =>
  gps.value
    ? `https://www.openstreetmap.org/?mlat=${gps.value.lat}&mlon=${gps.value.lon}#map=15/${gps.value.lat}/${gps.value.lon}`
    : ''
)

function go(idx) {
  if (idx >= 0 && idx < sameDay.value.length) emit('jump', sameDay.value[idx])
}
function prev() {
  if (currentIndex.value > 0) go(currentIndex.value - 1)
}
function next() {
  if (currentIndex.value >= 0 && currentIndex.value < sameDay.value.length - 1)
    go(currentIndex.value + 1)
}
function fmt(t) {
  return t ? t.replace('T', ' ').slice(0, 19) : '—'
}
function save() {
  emit('save', desc.value.trim())
}
function del() {
  if (window.confirm('确定删除这张照片吗？此操作不可恢复。')) emit('delete')
}
function toggleFav() {
  emit('favorite', !props.photo.favorite)
}
function onKey(e) {
  if (e.key === 'ArrowLeft') prev()
  else if (e.key === 'ArrowRight') next()
  else if (e.key === 'Escape') emit('close')
}
onMounted(() => window.addEventListener('keydown', onKey))
onUnmounted(() => window.removeEventListener('keydown', onKey))
</script>

<template>
  <div class="lightbox" @click.self="$emit('close')">
    <button class="lb-close" @click="$emit('close')">×</button>

    <div class="lb-counter">{{ dispIndex + 1 }} / {{ sameDayTotal }}</div>

    <button class="lb-prev" :disabled="currentIndex <= 0" title="上一张（←）" @pointerdown.stop @click.stop="prev">‹</button>
    <button class="lb-next" :disabled="currentIndex < 0 || currentIndex >= sameDay.length - 1" title="下一张（→）" @pointerdown.stop @click.stop="next">›</button>

    <div class="lb-inner">
      <div class="lb-media">
        <div
          class="lb-viewer"
          :class="{ dragging }"
          @pointerdown="onDown"
          @pointermove="onMove"
          @pointerup="onUp"
          @pointerleave="onUp"
        >
          <video
            v-if="photo.media_type === 'video'"
            :key="photo.id"
            class="lb-video"
            :src="photo.origin_url"
            controls
            autoplay
            playsinline
          ></video>
          <img
            v-else
            ref="imgEl"
            :src="photo.origin_url"
            :alt="photo.original_name"
            :style="imgStyle"
            draggable="false"
            @load="onImgLoad"
          />

          <div v-if="photo.media_type !== 'video'" class="lb-zoom" @pointerdown.stop @click.stop>
            <button title="缩小" @click="zoomOut">－</button>
            <span class="lb-zoom-pct">{{ zoomPct }}%</span>
            <button title="放大" @click="zoomIn">＋</button>
            <button class="lb-zoom-11" :class="{ active: zoomPct === 100 }" title="原始比例 1:1" @click="zoomReset">1:1</button>
          </div>
        </div>

        <div v-if="sameDay.length > 1" class="lb-strip-wrap">
          <div class="lb-strip-cap">同一天 · {{ sameDay.length }} 张</div>
          <div class="lb-strip">
            <button
              v-for="(p, i) in sameDay"
              :key="p.id"
              class="lb-thumb"
              :class="{ active: p.id === photo.id }"
              :title="p.original_name"
              @click.stop="$emit('jump', p)"
            >
              <img :src="p.thumb_url" loading="lazy" :alt="p.original_name" />
              <span class="lb-thumb-n">{{ i + 1 }}</span>
            </button>
          </div>
        </div>
      </div>

      <div class="lb-side">
        <div class="lb-title">
          <h3>{{ photo.original_name }}</h3>
          <button class="fav-toggle" :class="{ on: photo.favorite }" @click="toggleFav">
            {{ photo.favorite ? '★' : '☆' }}
          </button>
        </div>

        <div class="meta">
          <div><span>拍摄时间</span><b>{{ fmt(photo.taken_at) }}</b></div>
          <div><span>尺寸</span><b>{{ photo.width }} × {{ photo.height }}</b></div>
          <div><span>大小</span><b>{{ sizeText }}</b></div>
          <div><span>格式</span><b>{{ (photo.mime_type || '').replace('image/', '').toUpperCase() || '—' }}</b></div>
          <div><span>上传时间</span><b>{{ fmt(photo.uploaded_at) }}</b></div>
        </div>

        <div v-if="metaRows.length" class="meta-block">
          <div class="meta-block-title">拍摄信息</div>
          <div v-for="row in metaRows" :key="row[0]" class="meta-row">
            <span>{{ row[0] }}</span><b>{{ row[1] }}</b>
          </div>
          <a v-if="mapUrl" class="lb-loc-link" :href="mapUrl" target="_blank" rel="noopener">在地图中查看 ↗</a>
        </div>

        <label class="desc-label">描述</label>
        <textarea v-model="desc" maxlength="2000" placeholder="为这张照片添加描述…"></textarea>
        <div class="lb-actions">
          <button class="btn-primary" @click="save">保存描述</button>
          <button class="btn-danger" @click="del">删除照片</button>
        </div>
      </div>
    </div>
  </div>
</template>