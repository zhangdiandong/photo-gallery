<script setup>
defineProps({
  groups: { type: Array, default: () => [] },
  hasMore: Boolean,
  loading: Boolean,
  selectable: Boolean,
  selected: { type: Array, default: () => [] }
})
defineEmits(['open', 'toggle', 'loadmore'])

function fmtDur(sec) {
  if (sec === null || sec === undefined) return ''
  const s = Math.round(sec)
  return Math.floor(s / 60) + ':' + String(s % 60).padStart(2, '0')
}
</script>

<template>
  <div class="timeline">
    <div v-if="!groups.length && !loading" class="empty">
      <div class="empty-icon">🖼</div>
      <p>还没有照片，拖拽或点击上方区域导入吧</p>
    </div>

    <section v-for="yg in groups" :key="yg.year" class="year-block">
      <h2 class="year-heading">
        <span class="year-bar"></span>
        <span class="year-num">{{ yg.year }}</span>
        <span class="year-unit">年</span>
        <span class="year-line"></span>
      </h2>
      <div v-for="mg in yg.months" :key="mg.month" class="month-block">
        <h3 class="month-heading">
          {{ yg.year }}年{{ Number(mg.month) }}月
          <span class="count">{{ mg.photos.length }} 张</span>
        </h3>
        <div class="grid">
          <button
            v-for="(p, i) in mg.photos"
            :key="p.id"
            class="cell"
            :class="{ selectable, selected: selectable && selected.includes(p.id) }"
            :style="{ '--i': i }"
            @click="selectable ? $emit('toggle', p.id) : $emit('open', p)"
          >
            <img :src="p.thumb_url" :alt="p.original_name" loading="lazy" />
            <span v-if="p.media_type === 'video'" class="video-play">▶</span>
            <span v-if="p.media_type === 'video'" class="video-badge">{{ fmtDur(p.duration) }}</span>
            <span v-if="p.favorite" class="fav-mark" title="已收藏">★</span>
            <span v-else-if="p.description" class="has-desc" title="有描述">✎</span>
            <span v-if="selectable" class="check" :class="{ on: selected.includes(p.id) }"></span>
          </button>
        </div>
      </div>
    </section>

    <div v-if="hasMore" class="loadmore">
      <button :disabled="loading" @click="$emit('loadmore')">{{ loading ? '加载中…' : '加载更多' }}</button>
    </div>
  </div>
</template>