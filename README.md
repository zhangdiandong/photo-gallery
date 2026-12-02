# 手机相册管理系统 · Personal Photo Album Management System

本地运行、私有部署的个人相册管理工具：**导入照片 → 按拍摄时间时间轴展示 → 编辑描述**。
所有原图与元数据都保存在本机，不依赖任何云服务；手机与电脑连同一局域网即可访问。

> 数据默认存放于 `data/`（已被 `.gitignore` 排除），不会随代码提交到 Git。

---

## ✨ 功能特性

**导入**
- 浏览器上传：拖拽 / 多选 / 手机拍照上传
- 从本机文件夹批量导入：输入绝对路径，递归扫描子目录
- 自动读取 EXIF 拍摄时间（缺失时回退文件修改时间 / 上传时间）
- 原图按拍摄日期分目录存储：`data/photos/年/月/`
- 按内容 SHA-256 去重；损坏文件失败自动回滚并逐条报告

**浏览**
- 按 年 → 月 时间轴分组，缩略图懒加载
- 时间先后切换（最新在前 / 最早在前）
- 按年份 / 月份筛选、描述关键词搜索、只看收藏
- 顶部统计：照片总数 / 覆盖年份 / 最近一年
- 深 / 浅色主题切换（支持 URL 参数 `?theme=dark` / `?theme=light`）

**查看（灯箱）**
- 图片固定展示框、按框自适应缩放，顶部缩放条：缩小 / 缩放百分比 / 放大 / **1:1 原始比例**，放大后可拖拽平移
- 按“同一天”浏览：顶部计数、左右箭头（位于面板外侧）、`←` `→` 键切换
- 底部“同一天照片”缩略图条（居中、带序号），点击切换，当前项高亮
- 完整信息：拍摄时间、尺寸、大小、格式、上传时间、地点（GPS 坐标/地名 + 地图链接）、相机、镜头、快门、光圈、ISO、焦距

**管理**
- 单张编辑描述、收藏、删除
- 批量多选：批量收藏 / 取消收藏 / 导出 / 删除
- 导出选中或全部照片为 ZIP（含 `photos.csv` 清单）
- 一键备份：打包整个 `data/` 目录为 ZIP

---

## 🧱 技术栈

| 层 | 选型 |
|---|---|
| 后端 | Python 3.10+ · FastAPI · Uvicorn |
| 图像处理 | Pillow（EXIF 解析 / 缩略图 / 方向校正） |
| 数据库 | SQLite（单文件，零部署） |
| 前端 | Vue 3 · Vite |
| 静态托管 | FastAPI StaticFiles（单端口交付） |

---

## 📁 目录结构

```
photo-gallery/
├─ backend/
│  ├─ app/
│  │  ├─ config.py      # 路径 / 参数配置
│  │  ├─ db.py          # SQLite 建表 + 存储迁移
│  │  ├─ models.py      # 行 → DTO
│  │  ├─ imaging.py     # EXIF 解析 / 缩略图
│  │  ├─ photos.py      # 照片接口路由
│  │  └─ main.py        # FastAPI 应用入口
│  ├─ cli.py            # 启动命令
│  └─ requirements.txt
├─ frontend/
│  ├─ src/
│  │  ├─ App.vue
│  │  ├─ api.js
│  │  ├─ styles.css / components.css
│  │  └─ components/    # Uploader / Timeline / Lightbox / FilterBar / BatchBar
│  ├─ index.html
│  ├─ package.json
│  └─ vite.config.js
├─ data/                # 本地数据（照片/缩略图/SQLite，已 gitignore）
├─ docs/                # 设计文档
└─ README.md
```

---

## 🚀 快速开始

**环境要求**：Python 3.10+、Node.js 18+

```bash
# 1) 安装后端依赖
cd backend
python -m pip install -r requirements.txt

# 2) 安装并构建前端
cd ../frontend
npm install
npm run build

# 3) 启动服务
cd ../backend
python cli.py serve --port 8080
```

浏览器打开 `http://127.0.0.1:8080/`。
手机访问：与电脑连同一 WLAN，打开 `http://<电脑内网IP>:8080/`。

### 启动参数

```bash
python cli.py serve --host 0.0.0.0 --port 8080 --data-dir ./data --reload
```

| 参数 | 说明 |
|---|---|
| `--host` | 监听地址，默认 `0.0.0.0`（允许手机访问） |
| `--port` | 端口，默认 `8080` |
| `--data-dir` | 数据目录，默认项目内 `data/` |
| `--reload` | 开发模式热重载 |

---

## 🗂️ 数据与隐私

| 路径 | 说明 |
|---|---|
| `data/photos/年/月/` | 原图（按拍摄年月分目录，uuid 命名） |
| `data/thumbs/年/月/` | 缩略图（长边 480px） |
| `data/gallery.db` | SQLite 元数据（拍摄时间、描述、收藏、EXIF 等） |

- 启动时会把历史扁平布局（`data/photos/xxx.jpg`）自动迁移到 `年/月/` 子目录。
- **`data/` 已在 `.gitignore` 中排除**，照片与数据库不会被提交到 Git。
- 备份：直接拷贝 `data/` 目录，或使用页面“备份”按钮导出 ZIP。

---

## 🔌 主要接口（前缀 `/api`）

| 方法 | 路径 | 说明 |
|---|---|---|
| POST | `/photos/upload` | 多文件上传 |
| POST | `/photos/import-dir` | 按文件夹路径批量导入 |
| GET | `/photos` | 列表（分页 + `order`/`year`/`month`/`q`/`favorite`） |
| GET | `/photos/timeline` | 年/月分组计数 |
| GET | `/photos/same-day` | 同一天照片列表（`photo_id`） |
| GET | `/photos/{id}` | 单张详情（含 EXIF meta） |
| PATCH | `/photos/{id}` | 更新描述 / 收藏 |
| DELETE | `/photos/{id}` | 删除单张 |
| POST | `/photos/batch-favorite` | 批量收藏 / 取消收藏 |
| POST | `/photos/batch-delete` | 批量删除 |
| GET | `/photos/export` | 导出照片 ZIP（`ids` 可选，缺省全部） |
| GET | `/backup` | 备份整个 `data/` 为 ZIP |

接口文档：启动后访问 `http://127.0.0.1:8080/docs`（FastAPI 自动生成）。

---

## 🛠️ 开发模式（前后端分离热更新）

```bash
# 终端 1：后端
cd backend && python cli.py serve --port 8080

# 终端 2：前端（Vite dev server，已配置代理到 8080）
cd frontend && npm run dev
```

---

## ❓ 说明

- 图片格式支持 JPG / PNG / WebP / GIF / BMP；HEIC 暂不支持（需额外依赖）。
- “地点”取自照片 GPS EXIF：有坐标时展示并附地图链接；联网时会尝试反查中文地名（OpenStreetMap），无网络时退化为经纬度。
- “同一天”按拍摄日期（`taken_at` 日期部分）归组，同日照片按拍摄时间升序排列。

---

## 📄 文档

- 设计文档：`docs/相册管理系统-设计文档.md`

## 📜 License

暂未指定。可自行选择（如 MIT / Apache-2.0），确定后在此补充并添加 `LICENSE` 文件。