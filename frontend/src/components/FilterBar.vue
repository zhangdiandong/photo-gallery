<script setup>
import { computed, ref, watch } from 'vue'

const props = defineProps({
  groups: { type: Array, default: () => [] },
  filters: { type: Object, default: () => ({}) }
})
const emit = defineEmits(['change', 'import-folder', 'backup', 'export-all'])

const year = ref(props.filters.year || '')
const month = ref(props.filters.month || '')
const q = ref(props.filters.q || '')
const favorite = ref(!!props.filters.favorite)

watch(
  () => props.filters,
  (f) => {
    year.value = f.year || ''
    month.value = f.month || ''
    q.value = f.q || ''
    favorite.value = !!f.favorite
  },
  { deep: true }
)

const yearOptions = computed(() => props.groups.map((g) => g.year))
const monthOptions = computed(() => {
  if (!year.value) return []
  const g = props.groups.find((x) => String(x.year) === String(year.value))
  return g ? g.months.map((m) => m.month) : []
})

function apply() {
  emit('change', { year: year.value, month: month.value, q: q.value.trim(), favorite: favorite.value })
}
function onYearChange() {
  month.value = ''
  apply()
}
function toggleFav() {
  favorite.value = !favorite.value
  apply()
}
function reset() {
  year.value = ''
  month.value = ''
  q.value = ''
  favorite.value = false
  apply()
}
</script>

<template>
  <div class="filterbar">
    <div class="filter-group">
      <select v-model="year" class="sel" @change="onYearChange">
        <option value="">全部年份</option>
        <option v-for="y in yearOptions" :key="y" :value="y">{{ y }} 年</option>
      </select>
      <select v-model="month" class="sel" :disabled="!year" @change="apply">
        <option value="">全部月份</option>
        <option v-for="m in monthOptions" :key="m" :value="m">{{ Number(m) }} 月</option>
      </select>
      <div class="search-field">
        <input v-model="q" type="text" placeholder="搜索描述关键词…" @keyup.enter="apply" />
        <button class="search-btn" title="搜索" @click="apply">搜索</button>
      </div>
      <button class="chip" :class="{ on: favorite }" @click="toggleFav">★ 收藏</button>
      <button class="chip ghost" @click="reset">重置</button>
    </div>
    <div class="filter-actions">
      <button class="icon-btn sm" title="从文件夹导入" aria-label="从文件夹导入" @click="$emit('import-folder')">📁</button>
      <button class="icon-btn sm" title="导出全部照片" aria-label="导出全部照片" @click="$emit('export-all')">⬇</button>
      <button class="icon-btn sm" title="备份数据" aria-label="备份数据" @click="$emit('backup')">🗄</button>
    </div>
  </div>
</template>