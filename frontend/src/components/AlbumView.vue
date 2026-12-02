<script setup>
import { ref, onMounted } from 'vue'
import {
  fetchAlbums,
  updateAlbum,
  deleteAlbum,
  fetchAlbumPhotos,
  removePhotosFromAlbum,
  fetchBgmList
} from '../api'
import AlbumMake from './AlbumMake.vue'

const emit = defineEmits(['open-photo', 'play'])

const albums = ref([])
const current = ref(null)
const photos = ref([])
const loading = ref(false)
const msg = ref('')
const showMake = ref(false)
const bgmList = ref([])
const currentBgm = ref('')
let msgTimer = null

function showMsg(text) {
  msg.value = text
  clearTimeout(msgTimer)
  msgTimer = setTimeout(() => (msg.value = ''), 2600)
}

function bgmTitle(name) {
  const b = bgmList.value.find((x) => x.name === name)
  return b ? b.title : name
}

async function loadAlbums() {
  try {
    albums.value = (await fetchAlbums()).items
  } catch (e) {}
}
async function loadBgm() {
  try {
    bgmList.value = (await fetchBgmList()).items
  } catch (e) {}
}

async function openAlbum(a) {
  current.value = a
  currentBgm.value = a.bgm || ''
  loading.value = true
  try {
    photos.value = (await fetchAlbumPhotos(a.id)).items
  } catch (e) {
    photos.value = []
  } finally {
    loading.value = false
  }
}

function back() {
  current.value = null
  photos.value = []
  loadAlbums()
}

function onCreated() {
  showMake.value = false
  loadAlbums()
  showMsg('相册已创建')
}

async function changeBgm() {
  if (!current.value) return
  try {
    const dto = await updateAlbum(current.value.id, { bgm: currentBgm.value || null })
    current.value = { ...current.value, ...dto }
    showMsg('背景音乐已设置')
  } catch (e) {
    showMsg('设置音乐失败：' + e.message)
  }
}

async function doRename() {
  const name = prompt('重命名相册', current.value.name)
  if (!name || !name.trim() || name.trim() === current.value.name) return
  try {
    const dto = await updateAlbum(current.value.id, { name: name.trim() })
    current.value = { ...current.value, ...dto }
    await loadAlbums()
  } catch (e) {
    alert('修改失败：' + e.message)
  }
}

async function doDeleteAlbum() {
  if (!confirm(`确定删除相册「${current.value.name}」吗？相册内照片不会被删除。`)) return
  try {
    await deleteAlbum(current.value.id)
    back()
  } catch (e) {
    alert('删除失败：' + e.message)
  }
}

async function removeFromAlbum(p) {
  try {
    await removePhotosFromAlbum(current.value.id, [p.id])
    photos.value = photos.value.filter((x) => x.id !== p.id)
    if (current.value) current.value.count = photos.value.length
  } catch (e) {
    alert('移除失败：' + e.message)
  }
}

onMounted(() => {
  loadAlbums()
  loadBgm()
})
defineExpose({ reload: loadAlbums })
</script>

<template>
  <div class="albumview">
    <div v-if="!current">
      <div class="album-head">
        <div>
          <h2>我的相册</h2>
          <p class="album-sub">把照片归类到自定义相册 · 可配背景音乐 · 本地保存</p>
        </div>
        <button class="btn-primary" @click="showMake = true">＋ 制作相册</button>
      </div>
      <p v-if="msg" class="album-msg">{{ msg }}</p>

      <div v-if="!albums.length" class="empty">
        <div class="empty-icon">📚</div>
        <p>还没有相册。点击右上角「制作相册」，选照片和背景音乐即可创建</p>
      </div>
      <div v-else class="album-grid">
        <button v-for="a in albums" :key="a.id" class="album-card" @click="openAlbum(a)">
          <div class="album-cover">
            <img v-if="a.cover_url" :src="a.cover_url" :alt="a.name" loading="lazy" />
            <span v-else class="album-cover-empty">🗂</span>
            <span v-if="a.bgm" class="album-bgm-badge">♪</span>
            <span class="album-count">{{ a.count }}</span>
          </div>
          <div class="album-meta">
            <span class="album-name">{{ a.name }}</span>
          </div>
        </button>
      </div>
    </div>

    <div v-else class="album-detail">
      <div class="album-detail-head">
        <button class="chip ghost" @click="back">← 返回相册</button>
        <h2>{{ current.name }} <span class="album-detail-count">{{ photos.length }} 张</span></h2>
        <div class="album-detail-actions">
          <select v-model="currentBgm" class="sel am-bgm-sel" @change="changeBgm" title="背景音乐">
            <option value="">🔇 无背景音乐</option>
            <option v-for="b in bgmList" :key="b.name" :value="b.name">♪ {{ b.title }}</option>
          </select>
          <button class="chip" :disabled="!photos.length" @click="$emit('play', photos, current.bgm_url)">▶ 播放</button>
          <button class="chip" @click="doRename">改名</button>
          <button class="chip danger" @click="doDeleteAlbum">删除相册</button>
        </div>
      </div>

      <div v-if="loading" class="hint">加载中…</div>
      <div v-else-if="!photos.length" class="empty">
        <div class="empty-icon">🖼</div>
        <p>该相册暂无照片。去时间轴勾选照片后点「加入相册」</p>
      </div>
      <div v-else class="grid album-photo-grid">
        <div v-for="(p, i) in photos" :key="p.id" class="cell album-cell" :style="{ '--i': i }">
          <img :src="p.thumb_url" :alt="p.original_name" loading="lazy" @click="$emit('open-photo', p)" />
          <button class="album-remove" title="从相册移除" @click.stop="removeFromAlbum(p)">✕</button>
        </div>
      </div>
    </div>

    <AlbumMake v-if="showMake" @created="onCreated" @close="showMake = false" />
  </div>
</template>