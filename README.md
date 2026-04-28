# 音视频评价系统

本仓库按“方案一：集中式 FastAPI + Redis 队列 + 分析 Worker”启动首期 MVP，实现任务提交、MySQL 持久化、Redis 排队、Worker 探测分析、Fail-Fast 规则判定、证据元数据和 Vue 前端基础页面。

## 当前包含

- FastAPI 后端工程：实时流任务、文件任务、上传、查询、取消、报告和证据接口。
- MySQL 数据模型：任务、指标、结果、证据、上传文件、算法版本。
- Redis 队列：`queue:stream_analysis`、`queue:file_analysis` 和任务进度缓存。
- Worker 骨架：消费队列，调用 `ffprobe` 探测，执行基础参数、完整性和音频轨规则判定。
- 前端基础页面：创建实时流任务、任务列表、任务详情、指标和证据展示。

## 本地启动

1. 启动依赖：

```bash
docker compose up -d mysql redis
```

2. 启动后端：

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -e ".[dev]"
uvicorn app.main:app --reload
```

3. 启动 Worker：

```bash
cd backend
.venv\Scripts\activate
python -m app.workers.stream_worker
python -m app.workers.file_worker
```

4. 启动前端：

```bash
cd frontend
npm install
npm run dev
```

## 运行测试

```bash
cd backend
pytest
```

## 注意事项

- Worker 依赖本机可执行 `ffprobe`，请先安装 FFmpeg 并加入 `PATH`。如未加入 `PATH`，可在 `.env` 中设置 `FFPROBE_PATH=C:\ffmpeg\bin\ffprobe.exe`。
- 如果 MySQL 密码包含 `@`、`:` 等 URL 保留字符，后端会在加载 `DATABASE_URL` 时自动编码账号密码部分；也可以在 `.env` 中手动写成 `%40`、`%3A` 等标准 URL 编码形式。
- 当前质量检测先打通基础闭环，黑白帧、模糊、卡顿、音量等窗口级检测模块已预留，后续可在 Worker 中接入抽帧和音频特征分析。
- 生产环境建议将自动建表替换为 Alembic 迁移，并将证据存储从本地文件系统切换到 MinIO、S3 或 NAS。
