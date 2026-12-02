<script setup>
import { ref, onMounted, onUnmounted, computed } from 'vue'
import { fetchPhotos, fetchBgmList, createAlbum, addPhotosToAlbum } from '../api'

const emit = defineEmits(['created', 'close'])

const name = ref('')
const bgm = ref('')
const bgmList = ref([])
const photos = ref([])
const selected = ref([])
const creating = ref(false)
const loading = ref(false)
const msg = ref('')

const audioEl = ref(null)
const previewing = ref('')

const selectedCount = computed(() => selected.value.length)
const bgmInfo = computed(() => {
  if (!bgm.value) return '未选择（播放时无音乐）'
  const idx = bgmList.value.findIndex((b) => b.name === bgm.value)
  if (idx < 0) return ''
  return '已选：' + bgmLabel(bgmList.value[idx], idx)
})

function bgmLabel(item, idx) {
  const title = item.title || item.name
  if (/^[0-9a-f]{16,}$/i.test(title) || title.length > 24) return `音乐 ${idx + 1}`
  return title
}

async function loadData() {
  loading.value = true
  try {
    const [b, p] = await Promise.all([fetchBgmList(), fetchPhotos({ pageSize: 300, order: 'desc' })])
    bgmList.value = b.items || []
    photos.value = p.items || []
  } catch (e) {
    msg.value = '加载失败：' + e.message
  } finally {
    loading.value = false
  }
}

function togglePhoto(id) {
  const i = selected.value.indexOf(id)
  if (i >= 0) selected.value.splice(i, 1)
  else selected.value.push(id)
}

function selectBgm(name) {
  bgm.value = name
}

function preview(url) {
  if (!audioEl.value) return
  if (previewing.value === url) {
    audioEl.value.pause()
    previewing.value = ''
    return
  }
  audioEl.value.src = url
  audioEl.value.volume = 0.7
  audioEl.value.play().then(() => (previewing.value = url)).catch(() => {})
}

async function doCreate() {
  if (!name.value.trim()) {
    msg.value = '请输入相册名称'
    return
  }
  creating.value = true
  msg.value = ''
  try {
    const album = await createAlbum({ name: name.value.trim(), bgm: bgm.value || null })
    if (selected.value.length) await addPhotosToAlbum(album.id, selected.value)
    emit('created', album)
  } catch (e) {
    msg.value = '创建失败：' + e.message
  } finally {
    creating.value = false
  }
}

function stopPreview() {
  if (audioEl.value) audioEl.value.pause()
}

onMounted(loadData)
onUnmounted(stopPreview)
</script>

<template>
  <div class="modal-mask" @click.self="$emit('close')">
    <div class="modal album-make">
      <div class="am-head">
        <h3>制作相册</h3>
        <span class="am-sub">命名 · 选背景音乐 · 勾选照片</span>
      </div>

      <div class="am-section">
        <label class="am-label">相册名称</label>
        <input v-model="name" class="am-name" placeholder="例如：2026 春游" @keyup.enter="doCreate" />
      </div>

      <div class="am-section">
        <div class="am-label-row">
          <label class="am-label">背景音乐</label>
          <span class="am-count">{{ bgmInfo }}</span>
        </div>
        <div class="bgm-picker">
          <button class="bgm-opt none" :class="{ on: bgm === '' }" @click="selectBgm('')">
            <span class="bgm-emoji">🔇</span>
            <span class="bgm-title">无音乐</span>
            <span class="bgm-tick">✓</span>
          </button>
          <div
            v-for="(item, i) in bgmList"
            :key="item.name"
            class="bgm-opt"
            :class="{ on: bgm === item.name }"
            @click="selectBgm(item.name)"
          >
            <button
              class="bgm-play"
              :title="previewing === item.url ? '暂停试听' : '试听'"
              @click.stop="preview(item.url)"
            >{{ previewing === item.url ? '⏸' : '▶' }}</button>
            <span class="bgm-title">{{ bgmLabel(item, i) }}</span>
            <span class="bgm-tick">✓</span>
          </div>
        </div>
      </div>

      <div class="am-section">
        <div class="am-label-row">
          <label class="am-label">选择照片</label>
          <span class="am-count">已选 {{ selectedCount }} 张</span>
        </div>
        <div v-if="loading" class="hint">加载中…</div>
        <div v-else class="am-photos">
          <div
            v-for="p in photos"
            :key="p.id"
            class="am-photo"
            :class="{ on: selected.includes(p.id) }"
            @click="togglePhoto(p.id)"
          >
            <img :src="p.thumb_url" :alt="p.original_name" loading="lazy" />
            <span class="am-check"></span>
          </div>
        </div>
      </div>

      <p v-if="msg" class="album-msg">{{ msg }}</p>
      <div class="modal-actions">
        <button class="btn-primary" :disabled="creating" @click="doCreate">
          {{ creating ? '创建中…' : '创建相册' }}
        </button>
        <button class="chip ghost" @click="$emit('close')">取消</button>
      </div>

      <audio ref="audioEl"></audio>
    </div>
  </div>
</template>