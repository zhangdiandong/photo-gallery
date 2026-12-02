<script setup>
import { ref, computed, onMounted } from 'vue'
import Uploader from './components/Uploader.vue'
import Timeline from './components/Timeline.vue'
import Lightbox from './components/Lightbox.vue'
import FilterBar from './components/FilterBar.vue'
import BatchBar from './components/BatchBar.vue'
import {
  uploadFiles,
  fetchPhotos,
  fetchTimeline,
  updatePhoto,
  deletePhoto,
  importDir,
  batchFavorite,
  batchDelete,
  exportUrl,
  backupUrl
} from './api'

const params = new URLSearchParams(window.location.search)
const theme = ref(params.get('theme') || localStorage.getItem('gallery-theme') || 'dark')
const photos = ref([])
const total = ref(0)
const timeline = ref([])
const order = ref('desc')
const page = ref(1)
const pageSize = 60
const loading = ref(false)
const uploading = ref(false)
const active = ref(null)
const toast = ref('')

const filters = ref({ year: '', month: '', q: '', favorite: false })
const selecting = ref(false)
const selected = ref([])
const showImport = ref(false)
const importPath = ref('')
const importing = ref(false)

const hasMore = computed(() => photos.value.length < total.value)
const globalTotal = computed(() => timeline.value.reduce((s, g) => s + g.months.reduce((a, m) => a + m.count, 0), 0))
const yearSpan = computed(() => timeline.value.length)
const latestYear = computed(() => timeline.value.reduce((m, g) => Math.max(m, Number(g.year)), 0) || '')

let toastTimer = null
function showToast(msg) {
  toast.value = msg
  clearTimeout(toastTimer)
  toastTimer = setTimeout(() => (toast.value = ''), 2800)
}

function toggleTheme() {
  theme.value = theme.value === 'dark' ? 'light' : 'dark'
  localStorage.setItem('gallery-theme', theme.value)
}

async function loadTimeline() {
  try {
    const data = await fetchTimeline()
    timeline.value = data.groups
  } catch (e) {}
}

async function load(reset = true) {
  loading.value = true
  try {
    const f = filters.value
    const data = await fetchPhotos({
      page: page.value,
      pageSize,
      order: order.value,
      year: f.year || undefined,
      month: f.month || undefined,
      q: f.q || undefined,
      favorite: f.favorite || undefined
    })
    photos.value = reset ? data.items : photos.value.concat(data.items)
    total.value = data.total
  } catch (e) {
    showToast('加载失败：' + e.message)
  } finally {
    loading.value = false
  }
}

function onFilterChange(f) {
  filters.value = { ...f }
  page.value = 1
  load(true)
}

function setOrder(o) {
  if (order.value === o) return
  order.value = o
  page.value = 1
  load(true)
}

function loadMore() {
  if (loading.value || !hasMore.value) return
  page.value += 1
  load(false)
}

async function handleFiles(files) {
  if (!files || !files.length) return
  uploading.value = true
  try {
    const data = await uploadFiles(files)
    const { ok, duplicate, failed } = data.summary
    showToast(`导入完成：成功 ${ok}，重复 ${duplicate}，失败 ${failed}`)
    page.value = 1
    await load(true)
    await loadTimeline()
  } catch (e) {
    showToast('上传失败：' + e.message)
  } finally {
    uploading.value = false
  }
}

function openImport() {
  importPath.value = ''
  showImport.value = true
}

async function submitImport() {
  const path = importPath.value.trim()
  if (!path) return
  importing.value = true
  try {
    const data = await importDir(path)
    const { ok, duplicate, failed } = data.summary
    showToast(`导入完成：成功 ${ok}，重复 ${duplicate}，失败 ${failed}`)
    showImport.value = false
    page.value = 1
    await load(true)
    await loadTimeline()
  } catch (e) {
    showToast('导入失败：' + e.message)
  } finally {
    importing.value = false
  }
}

function openPhoto(p) {
  active.value = p
}

const activeIndex = computed(() =>
  active.value ? photos.value.findIndex((p) => p.id === active.value.id) : -1
)
function prevPhoto() {
  if (activeIndex.value > 0) active.value = photos.value[activeIndex.value - 1]
}
function nextPhoto() {
  if (activeIndex.value >= 0 && activeIndex.value < photos.value.length - 1)
    active.value = photos.value[activeIndex.value + 1]
}
function onJump(p) {
  active.value = p
}

async function saveDescription(text) {
  if (!active.value) return
  try {
    const updated = await updatePhoto(active.value.id, { description: text })
    const idx = photos.value.findIndex((p) => p.id === updated.id)
    if (idx >= 0) photos.value[idx] = updated
    active.value = updated
    showToast('描述已保存')
  } catch (e) {
    showToast('保存失败：' + e.message)
  }
}

async function saveFavorite(v) {
  if (!active.value) return
  try {
    const updated = await updatePhoto(active.value.id, { favorite: v })
    const idx = photos.value.findIndex((p) => p.id === updated.id)
    if (idx >= 0) photos.value[idx] = updated
    active.value = updated
    showToast(v ? '已收藏' : '已取消收藏')
  } catch (e) {
    showToast('操作失败：' + e.message)
  }
}

async function removePhoto() {
  if (!active.value) return
  const id = active.value.id
  const idx = activeIndex.value
  try {
    await deletePhoto(id)
    photos.value = photos.value.filter((p) => p.id !== id)
    total.value = Math.max(0, total.value - 1)
    if (photos.value.length) {
      active.value = photos.value[Math.min(idx, photos.value.length - 1)]
    } else {
      active.value = null
    }
    showToast('已删除')
    await loadTimeline()
  } catch (e) {
    showToast('删除失败：' + e.message)
  }
}

function toggleSelecting() {
  selecting.value = !selecting.value
  if (!selecting.value) selected.value = []
}
function onToggle(id) {
  const i = selected.value.indexOf(id)
  if (i >= 0) selected.value.splice(i, 1)
  else selected.value.push(id)
}
function selectAll() {
  selected.value = photos.value.map((p) => p.id)
}
function cancelSelect() {
  selecting.value = false
  selected.value = []
}

async function doBatchFav(fav) {
  if (!selected.value.length) return
  try {
    await batchFavorite(selected.value, fav)
    showToast(`${fav ? '已收藏' : '已取消收藏'} ${selected.value.length} 张`)
    await load(true)
  } catch (e) {
    showToast('操作失败：' + e.message)
  }
}

async function doBatchDelete() {
  if (!selected.value.length) return
  if (!window.confirm(`确定删除选中的 ${selected.value.length} 张照片吗？此操作不可恢复。`)) return
  try {
    const n = selected.value.length
    await batchDelete(selected.value)
    selected.value = []
    page.value = 1
    await load(true)
    await loadTimeline()
    showToast(`已删除 ${n} 张`)
  } catch (e) {
    showToast('删除失败：' + e.message)
  }
}

function doExportSelected() {
  if (!selected.value.length) return
  window.location.href = exportUrl(selected.value)
}
function doExportAll() {
  window.location.href = exportUrl()
}
function doBackup() {
  window.location.href = backupUrl()
}

const groups = computed(() => {
  const yearMap = new Map()
  for (const p of photos.value) {
    const year = p.taken_at.slice(0, 4)
    const month = p.taken_at.slice(5, 7)
    if (!yearMap.has(year)) yearMap.set(year, new Map())
    const mm = yearMap.get(year)
    if (!mm.has(month)) mm.set(month, [])
    mm.get(month).push(p)
  }
  return Array.from(yearMap, ([year, mm]) => ({
    year,
    months: Array.from(mm, ([month, items]) => ({ month, photos: items }))
  }))
})

onMounted(() => {
  loadTimeline()
  load(true)
})
</script>

<template>
  <div class="app" :data-theme="theme">
    <div class="bg-fx" aria-hidden="true">
      <div class="grid-lines"></div>
      <div class="orb orb-1"></div>
      <div class="orb orb-2"></div>
      <div class="orb orb-3"></div>
      <div class="scanline"></div>
    </div>

    <header class="topbar">
      <div class="brand">
        <span class="logo">◈</span>
        <div class="brand-text">
          <h1>手机相册</h1>
          <p class="subtitle">PHOTO TIMELINE · 本地私有</p>
        </div>
      </div>
      <div class="actions">
        <div class="segmented">
          <button :class="{ active: order === 'desc' }" @click="setOrder('desc')">最新在前</button>
          <button :class="{ active: order === 'asc' }" @click="setOrder('asc')">最早在前</button>
        </div>
        <button class="theme-btn" :class="{ on: selecting }" @click="toggleSelecting">
          {{ selecting ? '✕ 退出选择' : '☑ 选择' }}
        </button>
        <button class="theme-btn" @click="toggleTheme">{{ theme === 'dark' ? '☀ 浅色' : '☾ 深色' }}</button>
      </div>
    </header>

    <main class="content">
      <section class="hero">
        <div class="hero-title">
          <h2>照片时间轴</h2>
          <p>按拍摄时间自动归档 · 记录每一刻</p>
        </div>
        <div class="stats">
          <div class="stat">
            <span class="stat-num">{{ globalTotal }}</span>
            <span class="stat-label">照片总数</span>
          </div>
          <div class="stat">
            <span class="stat-num">{{ yearSpan }}</span>
            <span class="stat-label">覆盖年份</span>
          </div>
          <div class="stat">
            <span class="stat-num">{{ latestYear || '—' }}</span>
            <span class="stat-label">最近一年</span>
          </div>
        </div>
      </section>

      <FilterBar
        :groups="timeline"
        :filters="filters"
        @change="onFilterChange"
        @import-folder="openImport"
        @export-all="doExportAll"
        @backup="doBackup"
      />

      <Uploader :uploading="uploading" @files="handleFiles" />
      <div v-if="loading && !photos.length" class="hint">加载中…</div>
      <Timeline
        v-else
        :groups="groups"
        :has-more="hasMore"
        :loading="loading"
        :selectable="selecting"
        :selected="selected"
        @open="openPhoto"
        @toggle="onToggle"
        @loadmore="loadMore"
      />
    </main>

    <BatchBar
      v-if="selecting"
      :count="selected.length"
      :total="photos.length"
      @favorite="doBatchFav(true)"
      @unfavorite="doBatchFav(false)"
      @export="doExportSelected"
      @delete="doBatchDelete"
      @select-all="selectAll"
      @cancel="cancelSelect"
    />

    <Lightbox
      v-if="active"
      :photo="active"
      @close="active = null"
      @save="saveDescription"
      @favorite="saveFavorite"
      @delete="removePhoto"
      @jump="onJump"
    />

    <div v-if="showImport" class="modal-mask" @click.self="showImport = false">
      <div class="modal">
        <h3>从文件夹导入</h3>
        <p class="modal-tip">输入本机文件夹绝对路径，将递归导入其中所有图片（含子目录）。图片会按拍摄日期存入 <code>data/photos/年/月/</code>。</p>
        <input v-model="importPath" class="modal-input" placeholder="例如 D:\Photos\2024" @keyup.enter="submitImport" />
        <div class="modal-actions">
          <button class="btn-primary" :disabled="importing" @click="submitImport">
            {{ importing ? '导入中…' : '开始导入' }}
          </button>
          <button class="chip ghost" @click="showImport = false">取消</button>
        </div>
      </div>
    </div>

    <transition name="fade">
      <div v-if="toast" class="toast">{{ toast }}</div>
    </transition>
  </div>
</template>