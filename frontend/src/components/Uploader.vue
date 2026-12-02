<script setup>
import { ref } from 'vue'

const props = defineProps({ uploading: Boolean })
const emit = defineEmits(['files'])
const inputEl = ref(null)
const captureEl = ref(null)
const dragging = ref(false)

function openPicker() {
  if (!props.uploading && inputEl.value) inputEl.value.click()
}

function openCapture() {
  if (!props.uploading && captureEl.value) captureEl.value.click()
}

function onPick(e) {
  const files = Array.from(e.target.files || [])
  if (files.length) emit('files', files)
  e.target.value = ''
}

function onDrop(e) {
  dragging.value = false
  const files = Array.from(e.dataTransfer.files || []).filter((f) => f.type.startsWith('image/'))
  if (files.length) emit('files', files)
}
</script>

<template>
  <div
    class="uploader"
    :class="{ dragging, busy: uploading }"
    @click="openPicker"
    @dragover.prevent="dragging = true"
    @dragleave.prevent="dragging = false"
    @drop.prevent="onDrop"
  >
    <div v-if="uploading" class="up-state">
      <span class="spinner"></span><span>正在上传并生成缩略图…</span>
    </div>
    <div v-else class="up-idle">
      <span class="plus">＋</span>
      <div>
        <p class="up-title">拖拽照片或视频到此处，或点击选择</p>
        <p class="hint-sm">图片 JPG/PNG/WebP/GIF/BMP · 视频 MP4/MOV/WebM 等，可多选</p>
      </div>
      <button class="capture-btn" @click.stop="openCapture">📷 拍照上传</button>
    </div>
    <input ref="inputEl" type="file" accept="image/*,video/*" multiple hidden @change="onPick" />
    <input ref="captureEl" type="file" accept="image/*" capture="environment" hidden @change="onPick" />
  </div>
</template>