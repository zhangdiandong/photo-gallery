<script setup>
defineProps({ count: { type: Number, default: 0 }, total: { type: Number, default: 0 } })
defineEmits(['favorite', 'unfavorite', 'export', 'delete', 'select-all', 'cancel', 'add-album'])
</script>

<template>
  <div class="batchbar">
    <div class="batch-info">
      已选 <b>{{ count }}</b> 张<span v-if="!count" class="batch-hint">（点击照片勾选）</span>
    </div>
    <div class="batch-actions">
      <button class="chip" @click="$emit('select-all')">全选本页</button>
      <button class="chip" :disabled="!count" @click="$emit('favorite')">★ 收藏</button>
      <button class="chip" :disabled="!count" @click="$emit('unfavorite')">☆ 取消收藏</button>
      <button class="chip" :disabled="!count" @click="$emit('add-album')">🗂 加入相册</button>
      <button class="chip" :disabled="!count" @click="$emit('export')">⬇ 导出选中</button>
      <button class="chip danger" :disabled="!count" @click="$emit('delete')">🗑 删除</button>
      <button class="chip ghost" @click="$emit('cancel')">退出选择</button>
    </div>
  </div>
</template>