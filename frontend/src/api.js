const BASE = ''

async function handle(res) {
  if (!res.ok) {
    let msg = res.statusText
    try {
      const data = await res.json()
      msg = data.detail || msg
    } catch (e) {}
    throw new Error(msg)
  }
  return res.json()
}

function buildQuery(params) {
  const q = new URLSearchParams()
  Object.entries(params).forEach(([k, v]) => {
    if (v !== undefined && v !== null && v !== '') q.append(k, v)
  })
  return q.toString()
}

export function uploadFiles(files) {
  const fd = new FormData()
  for (const f of files) fd.append('files', f)
  return fetch(`${BASE}/api/photos/upload`, { method: 'POST', body: fd }).then(handle)
}

export function fetchPhotos({ page = 1, pageSize = 60, order = 'desc', year, month, q, favorite } = {}) {
  const qs = buildQuery({ page, page_size: pageSize, order, year, month, q, favorite })
  return fetch(`${BASE}/api/photos?${qs}`).then(handle)
}

export function fetchPhoto(id) {
  return fetch(`${BASE}/api/photos/${id}`).then(handle)
}

export function fetchTimeline() {
  return fetch(`${BASE}/api/photos/timeline`).then(handle)
}

export function fetchSameDay(photoId) {
  return fetch(`${BASE}/api/photos/same-day?photo_id=${photoId}`).then(handle)
}

export function updatePhoto(id, data) {
  return fetch(`${BASE}/api/photos/${id}`, {
    method: 'PATCH',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data)
  }).then(handle)
}

export function deletePhoto(id) {
  return fetch(`${BASE}/api/photos/${id}`, { method: 'DELETE' }).then(handle)
}

export function importDir(path) {
  return fetch(`${BASE}/api/photos/import-dir`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ path })
  }).then(handle)
}

export function batchFavorite(ids, favorite) {
  return fetch(`${BASE}/api/photos/batch-favorite`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ ids, favorite })
  }).then(handle)
}

export function batchDelete(ids) {
  return fetch(`${BASE}/api/photos/batch-delete`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ ids })
  }).then(handle)
}

export function exportUrl(ids) {
  return ids && ids.length ? `/api/photos/export?ids=${ids.join(',')}` : '/api/photos/export'
}

export function backupUrl() {
  return '/api/backup'
}
export function fetchAlbums() {
  return fetch(`${BASE}/api/albums`).then(handle)
}

export function createAlbum(data) {
  return fetch(`${BASE}/api/albums`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data)
  }).then(handle)
}

export function updateAlbum(id, data) {
  return fetch(`${BASE}/api/albums/${id}`, {
    method: 'PATCH',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data)
  }).then(handle)
}

export function deleteAlbum(id) {
  return fetch(`${BASE}/api/albums/${id}`, { method: 'DELETE' }).then(handle)
}

export function fetchAlbumPhotos(id) {
  return fetch(`${BASE}/api/albums/${id}/photos`).then(handle)
}

export function addPhotosToAlbum(id, ids) {
  return fetch(`${BASE}/api/albums/${id}/photos`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ ids })
  }).then(handle)
}

export function removePhotosFromAlbum(id, ids) {
  return fetch(`${BASE}/api/albums/${id}/remove-photos`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ ids })
  }).then(handle)
}
export function fetchBgmList() {
  return fetch(`${BASE}/api/bgm`).then(handle)
}