<script setup>
import { ref } from 'vue'

defineProps({
  albums: { type: Array, default: () => [] },
  count: { type: Number, default: 0 }
})
const emit = defineEmits(['add', 'create', 'close'])
const newName = ref('')

function doCreate() {
  const name = newName.value.trim()
  if (!name) return
  emit('create', name)
  newName.value = ''
}
</script>

<template>
  <div class="modal-mask" @click.self="$emit('close')">
    <div class="modal album-picker">
      <h3>加入相册<span class="picker-count">已选 {{ count }} 张</span></h3>
      <p class="modal-tip">选择一个相册，或新建相册后加入。</p>

      <div class="picker-list">
        <button v-for="a in albums" :key="a.id" class="picker-item" @click="$emit('add', a.id)">
          <span class="picker-cover">
            <img v-if="a.cover_url" :src="a.cover_url" alt="" />
            <span v-else>🗂</span>
          </span>
          <span class="picker-name">{{ a.name }}</span>
          <span class="picker-num">{{ a.count }} 张</span>
        </button>
        <p v-if="!albums.length" class="picker-empty">暂无相册，可在下方新建</p>
      </div>

      <div class="picker-create">
        <input v-model="newName" placeholder="新相册名称" @keyup.enter="doCreate" />
        <button class="btn-primary" :disabled="!newName.trim()" @click="doCreate">新建并加入</button>
      </div>
      <div class="modal-actions">
        <button class="chip ghost" @click="$emit('close')">关闭</button>
      </div>
    </div>
  </div>
</template>