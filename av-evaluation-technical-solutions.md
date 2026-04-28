# 音视频评价系统两套技术实现方案

## 1. 需求理解

本系统用于对视频实时流和音视频文件进行自动化质量评价，目标是建立一套科学、全面、可操作的音视频评价体系。系统不处理单独音频文件，音频检测仅针对视频流或视频文件中包含的音频轨。

调用方通过 API 传入实时流 URL 或视频文件，并传入评价所需的期望参数。服务端默认调用方已经完成 URL 鉴权、权限判断和来源可信校验，评价系统只负责拉流、解析、检测、记录、证据保存和结果输出。

### 1.1 支持的输入类型

- 音视频实时流：调用方传入 `RTSP` 等实时流 URL，系统进行实时或准实时评价。
- 音视频文件：调用方上传文件或传入文件地址，系统进行准实时分析。

### 1.2 支持的协议范围

| 协议 | 支持方式 | 说明 |
| --- | --- | --- |
| `RTSP` | FFmpeg/GStreamer 原生接入 | 推荐作为主力实时流接入协议 |
| `RTSPS` | FFmpeg/GStreamer + TLS | 依赖运行环境编译选项和证书配置 |
| `HLS` | FFmpeg 原生接入 | 适合切片流分析 |
| `HLS_HTTPS` | FFmpeg + TLS | 需要校验证书、超时和重试策略 |
| `FLV_HTTP` | FFmpeg 原生接入 | 适合 HTTP-FLV 直播流 |
| `FLV_HTTPS` | FFmpeg + TLS | 同 HTTPS 拉流要求 |
| `RTSP_WS` | 代理转换后接入 | 不建议直接依赖 FFmpeg，推荐 WebSocket 转 RTSP/HTTP-FLV/HLS |

### 1.3 调用方需要传入的关键参数

- 流或文件信息：实时流 URL、协议类型、文件 ID 或上传文件。
- 认证信息：可以放在 URL query、header 映射或任务参数中，系统默认不做二次权限校验。
- 基础期望参数：分辨率、帧率、码率。
- 码流信息：主码流、辅码流 URL 或标识，以及对应期望参数。
- 音频信息：是否包含音频；如果为 `false`，跳过音频质量检测。
- 监控时长：实时流默认 5 分钟，调用方可覆盖。
- 检测规则版本：可选，默认使用系统当前启用阈值和算法版本。

### 1.4 评价结论策略

只要任意检测项不符合要求，系统立即判定为不通过，并返回失败原因、异常指标、异常时间点和证据。系统不要求所有检测项全部执行完再输出失败结果，以提升实时评价效率。

## 2. FFmpeg + OpenCV 能力评估

### 2.1 可以稳定覆盖的能力

FFmpeg 和 OpenCV 可以作为系统基础检测管线，覆盖大部分工程化音视频解析、基础参数检测和简单异常检测能力。

| 检测内容 | 推荐实现 | 可行性 |
| --- | --- | --- |
| 协议接入 | FFmpeg/GStreamer | 对 RTSP、HLS、HTTP-FLV 支持成熟 |
| 文件解析 | FFprobe/FFmpeg | 可读取容器、编码、时长、码率、音视频轨 |
| 分辨率检测 | FFprobe + 解码帧校验 | 稳定 |
| 帧率检测 | metadata + 实际解码帧统计 | 稳定，建议两者结合 |
| 码率检测 | 容器码率 + 时间窗口统计 | 稳定 |
| 解码错误 | FFmpeg stderr、返回码、错误日志 | 稳定 |
| 黑帧/白帧 | OpenCV 灰度均值、极端像素比例 | 稳定 |
| 亮度异常 | Y 通道均值、直方图、过曝/欠曝比例 | 稳定 |
| 模糊 | Laplacian 方差、Tenengrad、Sobel 梯度 | 可用，需要场景阈值 |
| 卡顿/冻结 | PTS 间隔、实际帧率、帧间差异、感知哈希 | 可用，需要避免误判静止场景 |
| 无声音 | FFmpeg `silencedetect`、RMS | 稳定 |
| 音量异常 | `volumedetect`、`ebur128`、LUFS、峰值 | 稳定 |
| 爆音初筛 | clipping ratio、短时能量突变、峰值 | 可用 |
| 文件损坏 | FFmpeg 解码、容器探测 | 稳定 |

### 2.2 不建议只依赖 FFmpeg + OpenCV 的能力

| 检测内容 | 风险 | 建议补充 |
| --- | --- | --- |
| 花屏、马赛克、块效应 | 传统规则容易误判复杂纹理、水面、树叶、雨雪、低码率压缩 | 图像分类模型或视频异常检测模型 |
| 色彩失真 | 无参考场景下难以判断真实颜色是否失真 | HSV/YUV 规则 + 场景基线 + 模型辅助 |
| 噪点过多 | 噪声、纹理、低照度、压缩块容易混淆 | 频域噪声估计 + 低照度识别 + 模型辅助 |
| 杂音 | 仅靠能量和频谱难以区分环境声、电流声、风噪、人声背景 | 音频异常分类模型、DNSMOS/NISQA |
| 主辅码流语义识别 | FFmpeg 只能读取参数，不能知道业务上的主码流和辅码流 | 由调用方明确传入主辅码流配置 |
| `RTSP_WS` | FFmpeg 原生支持不稳定 | 协议代理层转换为标准 RTSP/HTTP-FLV/HLS |

### 2.3 推荐算法组合

基础版本使用 FFmpeg + OpenCV + Python 音频特征即可落地；增强版本引入模型服务提升复杂异常识别准确率。

- 视频无参考质量评价：BRISQUE、NIQE、PIQE，或自研 NR-IQA 模型。
- 花屏、马赛克、噪点、严重色彩异常：轻量 CNN/ViT 分类模型。
- 模糊：Laplacian/Tenengrad 规则初筛，模型复核边界样本。
- 卡顿：PTS 间隔、实际帧率、连续重复帧、SSIM、感知哈希联合判断。
- 音频异常：RMS、LUFS、峰值、削波比例、短时能量突变、频谱平坦度、SNR 估计。
- 高级音频质量：DNSMOS、NISQA；有参考音频时可考虑 PESQ，POLQA 存在授权成本。
- 有参考视频质量：如果未来可拿到原始参考视频，可扩展 VMAF、SSIM、PSNR。

## 3. 方案一：集中式 FastAPI + Redis 队列 + 分析 Worker

### 3.1 方案定位

方案一适合快速落地、MVP 验证和中等规模部署。系统以 FastAPI 为统一入口，Redis 负责任务队列、临时状态和分布式锁，MySQL 保存任务、指标、结果和证据元数据，分析 Worker 负责拉流、切片、解码、检测和证据保存。

### 3.2 架构图

```mermaid
flowchart TD
    Frontend[Vue_ElementUI_Frontend] --> Api[FastAPI_API_Service]
    Api --> MySQL[(MySQL)]
    Api --> Redis[(Redis)]
    Redis --> Worker[Analysis_Worker_Cluster]
    Worker --> FFmpeg[FFmpeg_GStreamer]
    Worker --> OpenCV[OpenCV_Rule_Detectors]
    Worker --> Model[Quality_Model_Service]
    Worker --> Evidence[(Evidence_Storage)]
    Worker --> MySQL
    Api --> Push[WebSocket_SSE]
    Push --> Frontend
```

### 3.3 核心模块

| 模块 | 职责 |
| --- | --- |
| API 服务 | 任务创建、文件上传、实时流任务提交、取消任务、查询结果、下载报告 |
| 参数校验模块 | 校验协议、URL、监控时长、分辨率、帧率、码率、音频标记、主辅码流配置 |
| 任务调度模块 | 将实时流任务、文件任务、证据处理任务推入 Redis 队列 |
| 分析 Worker | 拉流、解码、抽帧、音频提取、规则检测、模型推理、Fail-Fast 判定 |
| 规则引擎 | 对检测项执行阈值判断，任一失败立即结束 |
| 证据保存模块 | 保存实时流片段、异常截图、音频片段、指标快照 |
| 前端展示模块 | 任务列表、任务详情、实时进度、失败原因、证据回放、报告导出 |

### 3.4 实时流评价流程

1. 调用方提交实时流 URL、协议类型、是否含音频、监控时长、基础期望参数、主辅码流信息。
2. FastAPI 创建任务，写入 MySQL，状态为 `pending`。
3. API 服务将任务推入 Redis 队列。
4. Worker 拉取任务，启动 FFmpeg/GStreamer 拉流，同时开始证据录制。
5. Worker 按窗口抽帧和提取音频，例如每 1 秒统计基础指标，每 5 秒做一次画面质量和音频质量聚合。
6. 规则引擎发现任一检测项失败，立即停止拉流和后续检测。
7. Worker 固化已录制片段、异常截图、音频片段、指标 JSON，并更新 MySQL。
8. 前端通过 WebSocket/SSE 或轮询获取失败原因、证据地址和报告。

### 3.5 文件评价流程

1. 调用方上传文件或传入文件地址。
2. API 服务完成基础校验并创建任务。
3. Worker 使用 FFprobe 探测容器、编码、音视频轨、时长、码率、帧率。
4. Worker 对文件按时间窗口抽帧、提取音频，执行画面、音频、完整性检测。
5. 任一检测项失败则提前结束，记录失败位置和证据。
6. 全部检测通过后，任务状态更新为 `success`，生成完整报告。

### 3.6 API 设计建议

| API | 方法 | 用途 |
| --- | --- | --- |
| `/api/v1/evaluations/streams` | `POST` | 创建实时流评价任务 |
| `/api/v1/evaluations/files` | `POST` | 创建视频文件评价任务 |
| `/api/v1/files/upload/init` | `POST` | 初始化大文件上传 |
| `/api/v1/files/upload/chunk` | `POST` | 上传文件分片 |
| `/api/v1/files/upload/complete` | `POST` | 合并分片并创建文件记录 |
| `/api/v1/evaluations/{task_id}` | `GET` | 查询任务详情 |
| `/api/v1/evaluations/{task_id}/cancel` | `POST` | 取消任务 |
| `/api/v1/evaluations/{task_id}/report` | `GET` | 查询报告 |
| `/api/v1/evaluations/{task_id}/evidence` | `GET` | 查询证据列表 |
| `/api/v1/ws/evaluations/{task_id}` | `GET` | 推送任务进度和结果事件 |

### 3.7 推荐请求模型

```json
{
  "source_type": "stream",
  "protocol": "RTSP",
  "url": "rtsp://user:token@example.com/live/main",
  "duration_seconds": 300,
  "has_audio": true,
  "expectation": {
    "width": 1920,
    "height": 1080,
    "fps": 25,
    "bitrate_kbps": 4096,
    "bitrate_tolerance": 0.25
  },
  "streams": [
    {
      "stream_type": "main",
      "url": "rtsp://example.com/live/main",
      "expected_width": 1920,
      "expected_height": 1080,
      "expected_fps": 25,
      "expected_bitrate_kbps": 4096
    },
    {
      "stream_type": "sub",
      "url": "rtsp://example.com/live/sub",
      "expected_width": 640,
      "expected_height": 360,
      "expected_fps": 15,
      "expected_bitrate_kbps": 768
    }
  ],
  "rule_profile": "default"
}
```

### 3.8 数据模型建议

| 表 | 说明 |
| --- | --- |
| `evaluation_task` | 任务 ID、任务类型、状态、协议、URL 脱敏值、监控时长、是否含音频、创建时间、开始时间、结束时间 |
| `evaluation_expectation` | 期望分辨率、帧率、码率、主辅码流配置、阈值配置 |
| `evaluation_metric` | 检测项、实际值、阈值、窗口开始时间、窗口结束时间、是否通过、置信度 |
| `evaluation_result` | 最终结论、失败项、失败原因、失败时间点、错误码、摘要 |
| `evaluation_evidence` | 证据类型、文件路径或对象存储 URL、hash、时间范围、关联检测项、截图路径 |
| `uploaded_file` | 文件名、大小、格式、hash、存储路径、上传状态 |
| `algorithm_version` | 算法名称、版本、阈值版本、模型版本 |

### 3.9 高性能与高可用设计

- FastAPI 多实例部署，由 Nginx 或网关做负载均衡。
- Worker 按任务类型拆队列，例如 `stream_analysis`、`file_analysis`、`evidence_persist`。
- Worker 以进程隔离 FFmpeg 子进程，避免单路异常流拖垮整个节点。
- Redis 使用 Sentinel 或 Cluster；MySQL 使用主从、MGR 或云数据库高可用版本。
- 证据文件保存到 NAS、MinIO、S3 或共享文件系统，MySQL 只保存元数据。
- 任务状态机固定为 `pending -> running -> success / failed / cancelled / timeout`。
- Redis 保存短期进度、心跳、任务锁和队列状态，MySQL 保存最终结果。

### 3.10 优缺点

| 维度 | 评价 |
| --- | --- |
| 优点 | 开发周期短、链路清晰、排障简单、适合快速上线 |
| 优点 | 实时流和文件分析可以复用同一套 Worker 逻辑 |
| 优点 | Worker 可横向扩展，满足中等规模并发 |
| 缺点 | Worker 同时承担拉流、切片、检测、证据保存，职责较重 |
| 缺点 | Redis 队列对复杂任务编排和事件追踪支持有限 |
| 缺点 | 大规模实时流并发时，长连接和 FFmpeg 进程数量会成为瓶颈 |

### 3.11 适用场景

- 项目初期需要尽快交付可用版本。
- 实时流并发规模为几十到几百路。
- 文件分析任务可以接受异步排队。
- 团队规模较小，运维和算法平台能力仍在建设中。

## 4. 方案二：事件驱动流媒体接入 + 分布式分析服务

### 4.1 方案定位

方案二适合高并发、高可用、高扩展场景。系统将 API、任务编排、流接入、切片、分析、规则判定、证据保存、报告生成拆成独立服务，通过 Redis Streams、Redis Queue、Pub/Sub 或后续可替换消息中间件进行事件协同。

### 4.2 架构图

```mermaid
flowchart TD
    Frontend[Vue_ElementUI_Frontend] --> Gateway[FastAPI_Gateway]
    Gateway --> TaskSvc[Task_Orchestration_Service]
    TaskSvc --> MySQL[(MySQL)]
    TaskSvc --> RedisStreams[(Redis_Streams)]
    RedisStreams --> Ingest[Stream_Ingest_Service]
    Ingest --> Segment[Segment_Service]
    Segment --> SegmentStore[(Segment_Buffer_Storage)]
    Segment --> RedisStreams
    RedisStreams --> VideoAnalysis[Video_Analysis_Service]
    RedisStreams --> AudioAnalysis[Audio_Analysis_Service]
    RedisStreams --> IntegrityAnalysis[Integrity_Analysis_Service]
    VideoAnalysis --> Rule[Rule_Engine_Service]
    AudioAnalysis --> Rule
    IntegrityAnalysis --> Rule
    Rule --> Evidence[Evidence_Service]
    Evidence --> EvidenceStore[(Evidence_Storage)]
    Rule --> Report[Report_Service]
    Report --> MySQL
    Rule --> Push[Realtime_Push_Service]
    Push --> Frontend
```

### 4.3 核心模块

| 模块 | 职责 |
| --- | --- |
| FastAPI Gateway | 统一 API 入口、基础鉴权、限流、任务提交、查询接口 |
| 任务编排服务 | 维护任务生命周期、状态机、取消、超时、重试、失败提前结束 |
| 流接入服务 | 负责 RTSP/RTSPS/HLS/FLV/代理后的 RTSP_WS 流连接和保活 |
| 协议代理层 | 将 RTSP_WS 转换为标准 RTSP、HTTP-FLV 或 HLS |
| 切片服务 | 按固定窗口生成片段，维护最近 N 秒环形缓存 |
| 文件预处理服务 | 文件转码、探测、抽帧、音频提取、分片任务生成 |
| 视频分析服务 | 模糊、黑白帧、亮度异常、卡顿、花屏、色彩异常、噪点 |
| 音频分析服务 | 无声、音量异常、爆音、杂音 |
| 完整性分析服务 | 解码错误、文件损坏、缺失帧、时间戳异常、流中断 |
| 规则引擎服务 | 阈值判断、检测项优先级、Fail-Fast 结束策略 |
| 证据服务 | 固化片段、截图、音频片段、指标 JSON，计算 hash 并写入元数据 |
| 报告服务 | 生成评价结论、失败原因、指标明细、算法版本、证据索引 |
| 实时推送服务 | 通过 WebSocket/SSE 推送任务状态、进度和失败事件 |

### 4.4 实时流评价流程

1. 调用方提交实时流任务，任务编排服务创建任务并发布 `task.created` 事件。
2. 流接入服务消费事件，建立拉流连接，发布 `stream.connected` 或 `stream.failed`。
3. 切片服务接收流数据，按窗口切片并维护环形缓存，发布 `segment.ready`。
4. 视频、音频、完整性分析服务分别消费片段事件，输出 `metric.detected`。
5. 规则引擎消费检测指标，任一检测项失败即发布 `task.failed`。
6. 流接入服务、切片服务、分析服务接收到失败事件后停止该任务相关工作。
7. 证据服务从环形缓存和已生成片段中固化证据，报告服务写入最终结果。
8. 前端收到实时失败事件并展示原因、异常指标和证据。

### 4.5 文件评价流程

1. 文件上传或注册后，文件预处理服务探测文件基本信息。
2. 文件预处理服务将视频切分为多个时间窗口，生成 `segment.ready` 事件。
3. 各分析服务并行消费文件片段，提高大文件分析吞吐。
4. 任一片段出现失败项，规则引擎发布 `task.failed`，取消未执行片段。
5. 若所有片段通过，报告服务生成通过结论。

### 4.6 事件设计建议

| 事件 | 说明 |
| --- | --- |
| `task.created` | 任务已创建，携带任务参数和期望指标 |
| `stream.connected` | 实时流连接成功 |
| `stream.disconnected` | 实时流中断 |
| `segment.ready` | 片段可分析，携带片段路径、时间范围、hash |
| `metric.detected` | 检测指标已产生，携带检测项、实际值、阈值、置信度 |
| `task.failed` | 任务失败，携带失败项、失败原因、证据需求 |
| `task.completed` | 任务通过 |
| `task.cancelled` | 任务取消 |
| `evidence.persisted` | 证据已保存 |

所有事件必须携带 `task_id`、`stream_id`、`segment_id`、`trace_id`、`algorithm_version`。所有消费者必须实现幂等处理，避免重复消费导致任务状态污染。

### 4.7 高性能与高可用设计

- 分析服务按能力独立扩容，视频分析可使用 CPU/GPU 节点，音频分析可使用 CPU 节点。
- Redis Streams 使用消费者组支持并发消费、ACK、重试和死信处理。
- API 服务和任务编排服务无状态部署，多实例负载均衡。
- 流接入服务限制单节点最大拉流数，结合节点心跳实现任务迁移。
- 切片服务使用环形缓存，降低证据保存延迟。
- 证据服务统一管理存储、hash、过期策略、冷热分层。
- 任务状态变更采用乐观锁或版本号，避免并发事件导致状态回退。
- 日志、指标、链路追踪按 `trace_id` 串联全流程。

### 4.8 优缺点

| 维度 | 评价 |
| --- | --- |
| 优点 | 模块职责清晰，故障隔离能力强 |
| 优点 | 实时流并发扩展能力强，适合数百到上千路流 |
| 优点 | 文件分析可分片并行，吞吐高 |
| 优点 | Fail-Fast 可以通过事件广播让全链路同时停止，资源释放更彻底 |
| 优点 | 后续接入新算法、新协议、新模型服务成本低 |
| 缺点 | 架构复杂，开发周期和运维成本高 |
| 缺点 | 事件一致性、重复消费、取消竞态、死信处理需要严谨设计 |
| 缺点 | 初期需要更多监控、链路追踪和部署自动化能力 |

### 4.9 适用场景

- 系统一开始就要求高并发、高可用、高扩展。
- 实时流并发预计达到数百到上千路。
- 文件分析量大，需要并行分析缩短评价时间。
- 检测算法会持续增加，且需要按服务独立升级。
- 系统未来会作为平台能力对外提供 API 或多租户能力。

## 5. 两套方案详细对比

| 对比维度 | 方案一：集中式 API + Worker | 方案二：事件驱动分布式服务 |
| --- | --- | --- |
| 落地速度 | 快，适合 MVP | 较慢，需要先建设事件和服务治理 |
| 架构复杂度 | 低 | 高 |
| 实时流并发 | 中等，几十到几百路 | 高，数百到上千路 |
| 文件分析吞吐 | 任务级并行 | 文件片段级并行 |
| Fail-Fast | Worker 内部停止 | 事件广播，全链路停止 |
| 算法扩展 | 集成简单，长期可能臃肿 | 独立服务化，便于版本管理 |
| 高可用 | 依赖部署规范 | 架构天然隔离更好 |
| 运维成本 | 低 | 高 |
| 证据管理 | Worker 直接保存 | 证据服务统一管理 |
| 适合阶段 | 初期、MVP、中等规模 | 规模化、平台化、长期演进 |

## 6. 推荐选型

建议当前优先选择方案一作为首期落地方案，同时在数据模型、任务状态机、事件命名、证据接口和算法版本管理上预留向方案二演进的边界。

推荐理由：

- 当前仓库是新项目，首要目标应是尽快形成从任务提交、拉流/解析、检测、Fail-Fast、证据保存到报告输出的闭环。
- 方案一更容易控制开发周期和排障成本，适合先验证检测算法与业务阈值。
- 方案一可以通过合理分层避免后期完全重写，例如把分析 Worker 内部拆为接入、切片、检测、规则、证据等模块。
- 当实时流并发超过数百路、算法服务显著增多、或需要多租户平台化时，再演进到方案二更稳妥。

首期推荐架构为：

```mermaid
flowchart TD
    Api[FastAPI_API] --> Queue[Redis_Queue]
    Queue --> Worker[Analysis_Worker]
    Worker --> Analyzer[Analyzer_Modules]
    Analyzer --> Rule[FailFast_Rule_Engine]
    Rule --> Result[(MySQL_Result)]
    Worker --> Evidence[(Evidence_Storage)]
    Api --> Frontend[Vue_ElementUI]
```

## 7. 默认阈值建议

以下阈值用于 MVP 默认规则，正式上线前应基于真实样本、摄像机类型、业务场景和人工标注数据校准。

### 7.1 基础参数阈值

| 检测项 | 默认规则 | 失败条件 |
| --- | --- | --- |
| 分辨率 | 实际宽高必须等于调用方期望值 | 任一维度不一致 |
| 帧率 | 实际帧率允许低于期望值 10% | 连续 10 秒实际帧率低于期望值 90% |
| 码率 | 允许相对期望码率上下浮动 25% | 连续 10 秒低于 75% 或高于 125% |
| 主辅码流 | 每路码流分别校验期望分辨率、帧率、码率 | 任一路不符合即失败 |
| 默认监控时长 | 300 秒 | 超时未完成或调用方传入非法时长 |

### 7.2 画面质量阈值

| 检测项 | 默认规则 | 失败条件 |
| --- | --- | --- |
| 黑帧 | 灰度均值低于 15，且暗像素占比超过 95% | 连续 2 秒满足 |
| 白帧 | 灰度均值高于 240，且亮像素占比超过 95% | 连续 2 秒满足 |
| 亮度异常 | 过曝或欠曝像素占比超过 80% | 连续 5 秒满足 |
| 模糊 | Laplacian 方差低于场景阈值 | 连续 5 秒低于阈值 |
| 卡顿/冻结 | 连续帧相似度极高且 PTS/帧率异常 | 连续 3 秒无有效画面变化且非静态豁免 |
| 花屏 | 块效应/异常颜色块规则命中或模型判定异常 | 单窗口置信度超过阈值 |
| 色彩失真 | 色偏、饱和度异常、白平衡异常超阈值 | 连续 5 秒满足 |
| 噪点过多 | 高频噪声估计超过阈值 | 连续 5 秒满足 |

### 7.3 音频质量阈值

| 检测项 | 默认规则 | 失败条件 |
| --- | --- | --- |
| 无声音 | RMS 接近 0 或 FFmpeg `silencedetect` 命中 | 连续 5 秒静音 |
| 音量过低 | LUFS 低于业务阈值 | 连续 10 秒过低 |
| 音量过高 | 峰值接近 0 dBFS 或 LUFS 过高 | 连续 3 秒过高 |
| 爆音 | clipping ratio 或短时能量突变超阈值 | 单窗口严重爆音或连续多次轻微爆音 |
| 杂音 | 频谱平坦度、SNR、异常模型命中 | 连续 5 秒命中 |

如果调用方传入 `has_audio=false`，系统默认跳过音频质量检测，但可以记录实际是否存在音频轨，用于审计。

### 7.4 完整性阈值

| 检测项 | 默认规则 | 失败条件 |
| --- | --- | --- |
| 实时流连接 | 拉流连接必须在超时时间内建立 | 连接超时或认证失败 |
| 实时流中断 | 持续接收有效帧 | 连续 5 秒无有效视频帧 |
| 解码错误 | FFmpeg 解码错误计数 | 单窗口严重错误或错误率超阈值 |
| 文件可播放 | FFmpeg 能完整探测并开始解码 | 无法打开或无法解码 |
| 缺失帧 | PTS 连续性和实际帧数检查 | 时间戳跳变或缺帧率超阈值 |

## 8. 检测项实现策略

### 8.1 基础参数

基础参数由调用方传入期望值，系统通过 FFprobe 和实际解码统计获取真实值。帧率必须同时参考 metadata 和实际单位时间解码帧数，码率必须按时间窗口统计，避免只使用容器声明值。

### 8.2 码流校验

调用方必须明确传入主码流、辅码流及其期望参数。系统不自动猜测业务语义上的主辅码流，只对传入配置进行一致性校验。

### 8.3 画面质量

- 模糊：Laplacian 方差和 Tenengrad 作为基础指标，模型用于边界样本复核。
- 花屏：先用块效应、颜色块、宏块异常规则初筛，再用模型增强。
- 卡顿：结合 PTS、实际帧率、连续相似帧和感知哈希，避免静态画面误判。
- 黑帧/白帧：基于灰度均值和极端像素比例判断。
- 色彩失真：基于 HSV/YUV 分布、色偏、饱和度和白平衡异常判断。
- 亮度异常：基于亮度均值、直方图、过曝/欠曝比例判断。
- 噪点过多：基于频域噪声估计和低照度场景识别判断。

### 8.4 音频质量

如果调用方声明无音频，则跳过无声、杂音、爆音、音量异常检测。如果调用方声明有音频，则先检查是否存在音频轨，再执行静音、音量、爆音和杂音检测。基础版本使用 FFmpeg filters 和 Python 音频特征，增强版本接入音频异常模型。

### 8.5 完整性

实时流重点检测拉流失败、流中断、解码错误、时间戳跳变、长时间无新帧。文件重点检测无法播放、容器损坏、解码错误、时长异常、缺失帧、音视频轨异常。

## 9. 证据保存策略

实时流任务从开始分析时同步录制证据。默认保存分析时长内的完整流片段；如果提前失败，则保存已分析片段、失败前后若干秒片段、异常截图、音频片段和指标 JSON。

推荐策略：

- 实时流切片窗口：5 秒或 10 秒。
- 环形缓存：至少保留最近 30 秒片段。
- 异常截图：保存失败窗口内 1 到 3 张关键帧。
- 证据命名：`task_id/stream_id/timestamp/check_item.ext`。
- 元数据：记录 hash、大小、时间范围、检测项、算法版本、阈值版本。
- 存储介质：本地开发使用文件系统，生产推荐 MinIO、S3、NAS 或云对象存储。

## 10. 前端功能设计

前端采用 Vue 全家桶和 Element UI，首期重点完成任务提交、任务列表、任务详情、报告和证据回放。

| 页面 | 功能 |
| --- | --- |
| 任务创建页 | 选择实时流或文件，填写 URL、协议、监控时长、期望分辨率/帧率/码率、是否含音频、主辅码流信息 |
| 任务列表页 | 展示任务状态、结论、创建时间、耗时、失败原因 |
| 任务详情页 | 展示检测进度、检测项结果、指标曲线、失败项、证据片段、截图、算法版本 |
| 报告页 | 展示通过/不通过结论、失败原因、指标明细、证据链接，支持导出 |
| 系统配置页 | 配置阈值、算法版本、协议白名单、证据保留周期、并发限制 |

## 11. 持久化与缓存设计

MySQL 保存强一致、可审计的数据，包括任务、参数、指标、结果、证据元数据、算法版本和阈值版本。Redis 保存短期状态、任务队列、任务进度、Worker 心跳、分布式锁和事件流。证据视频、截图、音频片段、指标 JSON 保存到文件系统或对象存储。

### 11.1 MySQL 关键表

```sql
CREATE TABLE evaluation_task (
  id BIGINT PRIMARY KEY AUTO_INCREMENT,
  task_id VARCHAR(64) NOT NULL UNIQUE,
  source_type VARCHAR(32) NOT NULL,
  protocol VARCHAR(32),
  status VARCHAR(32) NOT NULL,
  url_masked VARCHAR(1024),
  duration_seconds INT NOT NULL DEFAULT 300,
  has_audio BOOLEAN NOT NULL DEFAULT TRUE,
  rule_profile VARCHAR(64) NOT NULL DEFAULT 'default',
  created_at DATETIME NOT NULL,
  started_at DATETIME NULL,
  finished_at DATETIME NULL
);

CREATE TABLE evaluation_result (
  id BIGINT PRIMARY KEY AUTO_INCREMENT,
  task_id VARCHAR(64) NOT NULL,
  conclusion VARCHAR(32) NOT NULL,
  failed_item VARCHAR(64),
  failed_reason VARCHAR(1024),
  failed_at_seconds DECIMAL(10, 3),
  summary JSON,
  created_at DATETIME NOT NULL
);

CREATE TABLE evaluation_metric (
  id BIGINT PRIMARY KEY AUTO_INCREMENT,
  task_id VARCHAR(64) NOT NULL,
  check_item VARCHAR(64) NOT NULL,
  actual_value JSON,
  threshold_value JSON,
  passed BOOLEAN NOT NULL,
  confidence DECIMAL(5, 4),
  window_start_seconds DECIMAL(10, 3),
  window_end_seconds DECIMAL(10, 3),
  created_at DATETIME NOT NULL
);

CREATE TABLE evaluation_evidence (
  id BIGINT PRIMARY KEY AUTO_INCREMENT,
  task_id VARCHAR(64) NOT NULL,
  evidence_type VARCHAR(32) NOT NULL,
  check_item VARCHAR(64),
  storage_url VARCHAR(1024) NOT NULL,
  file_hash VARCHAR(128),
  window_start_seconds DECIMAL(10, 3),
  window_end_seconds DECIMAL(10, 3),
  created_at DATETIME NOT NULL
);
```

### 11.2 Redis 关键数据

| Key 或 Stream | 用途 |
| --- | --- |
| `queue:stream_analysis` | 实时流分析任务队列 |
| `queue:file_analysis` | 文件分析任务队列 |
| `queue:evidence_persist` | 证据持久化任务队列 |
| `task:{task_id}:progress` | 任务进度缓存 |
| `task:{task_id}:heartbeat` | Worker 心跳 |
| `lock:task:{task_id}` | 任务处理锁 |
| `stream:evaluation_events` | 方案二事件流 |

## 12. MVP 实施拆分

### 12.1 首期 MVP 范围

首期建议按方案一实现，目标是打通完整业务闭环，而不是一次性追求所有复杂模型能力。

必须包含：

- FastAPI 后端基础工程。
- MySQL 任务、指标、结果、证据元数据表。
- Redis 队列和任务进度缓存。
- 实时流评价 API。
- 文件评价 API。
- FFmpeg/FFprobe 接入。
- OpenCV 基础画面检测。
- 音频基础检测。
- Fail-Fast 规则引擎。
- 证据保存。
- Vue + Element UI 任务创建、列表、详情、报告页面。

可延后到增强版本：

- 花屏、噪点、杂音的深度学习模型。
- RTSP_WS 通用协议代理。
- 多租户和细粒度权限。
- GPU 推理调度。
- Redis Streams 完整事件驱动架构。
- 算法在线训练和样本标注平台。

### 12.2 后端目录建议

```text
backend/
  app/
    api/
      v1/
        evaluations.py
        files.py
    core/
      config.py
      logging.py
      security.py
    db/
      models.py
      session.py
      migrations/
    schemas/
      evaluation.py
      result.py
    services/
      task_service.py
      stream_service.py
      file_service.py
      evidence_service.py
      report_service.py
    analyzers/
      ffmpeg_probe.py
      video_quality.py
      audio_quality.py
      integrity.py
      rule_engine.py
    workers/
      stream_worker.py
      file_worker.py
      evidence_worker.py
  tests/
frontend/
  src/
    api/
    router/
    store/
    views/
    components/
```

### 12.3 MVP 迭代计划

| 阶段 | 目标 | 产出 |
| --- | --- | --- |
| 第 1 阶段 | 后端任务闭环 | 任务创建、状态流转、MySQL/Redis、基础 API |
| 第 2 阶段 | FFmpeg 能力接入 | 实时流拉取、文件探测、基础参数检测、证据录制 |
| 第 3 阶段 | 基础质量检测 | 黑白帧、亮度、模糊、卡顿、无声、音量、完整性 |
| 第 4 阶段 | Fail-Fast 和报告 | 任一失败提前结束、证据固化、报告生成 |
| 第 5 阶段 | 前端页面 | 任务创建、任务列表、详情、证据回放、报告查看 |
| 第 6 阶段 | 增强算法 | 花屏、噪点、杂音、色彩异常模型化 |

### 12.4 MVP 验收标准

- 能创建实时流评价任务，并在默认 5 分钟内完成或提前失败。
- 能创建视频文件评价任务，并输出通过或不通过结论。
- 能根据调用方传入的分辨率、帧率、码率、主辅码流参数完成校验。
- 能根据 `has_audio` 正确启用或跳过音频质量检测。
- 能检测至少黑帧、白帧、亮度异常、模糊、卡顿、无声、音量异常、解码错误。
- 任一检测项失败后能够停止任务并返回明确失败原因。
- 实时流能保存分析期间的视频片段作为证据。
- MySQL 中可追溯任务、指标、结果、证据和算法版本。
- 前端能查看任务状态、失败原因、指标和证据。

## 13. 风险与应对

| 风险 | 影响 | 应对 |
| --- | --- | --- |
| 真实流协议差异大 | 拉流失败、超时、兼容性问题 | 引入 GStreamer/MediaMTX/SRS，建立协议兼容测试集 |
| 阈值误判 | 误报或漏报 | 使用真实样本校准阈值，引入场景化规则 |
| 静态画面误判卡顿 | 误报 | 结合 PTS、实际帧率和画面变化，不只看帧相似度 |
| 花屏/噪点/杂音规则不稳定 | 漏报或误报 | 规则初筛 + 模型复核 |
| 证据存储增长快 | 存储成本高 | 配置保留周期、冷热分层、失败证据优先长期保存 |
| Worker 被异常流拖垮 | 影响其他任务 | FFmpeg 子进程隔离、超时控制、任务心跳、自动回收 |
| Redis/MySQL 单点 | 服务不可用 | Redis Sentinel/Cluster，MySQL 主从/MGR |
| RTSP_WS 兼容性 | 无法直接分析 | 协议代理转换为标准协议 |

## 14. 结论

两套方案均能满足音视频评价系统建设要求。方案一更适合当前阶段快速落地，方案二更适合未来大规模、高并发、平台化演进。

建议实施路径为：首期采用方案一完成 MVP 和业务闭环，在模块划分、数据模型、状态机、证据接口、算法版本管理上按方案二预留扩展边界。当并发规模、算法复杂度和运维能力达到要求后，再逐步演进为事件驱动的分布式分析架构。
