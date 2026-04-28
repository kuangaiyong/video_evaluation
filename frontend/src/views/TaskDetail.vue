<script setup lang="ts">
import { ElMessage } from "element-plus";
import { onMounted, ref } from "vue";

import { cancelEvaluation, getEvaluation, getReport } from "../api/evaluations";
import type { Report, Task } from "../types";

const props = defineProps<{ taskId: string }>();

const loading = ref(false);
const task = ref<Task | null>(null);
const report = ref<Report | null>(null);

function formatJson(value: unknown) {
  return JSON.stringify(value ?? {}, null, 2);
}

async function loadDetail() {
  loading.value = true;
  try {
    task.value = await getEvaluation(props.taskId);
    report.value = await getReport(props.taskId);
  } catch (error) {
    ElMessage.error("加载任务详情失败");
  } finally {
    loading.value = false;
  }
}

async function cancelTask() {
  await cancelEvaluation(props.taskId);
  ElMessage.success("任务已取消");
  await loadDetail();
}

onMounted(loadDetail);
</script>

<template>
  <div class="page">
    <el-card v-loading="loading" class="page-card">
      <template #header>
        <div class="toolbar">
          <strong>任务详情</strong>
          <div>
            <el-button @click="loadDetail">刷新</el-button>
            <el-button
              v-if="task && ['pending', 'running'].includes(task.status)"
              type="danger"
              @click="cancelTask"
            >
              取消任务
            </el-button>
          </div>
        </div>
      </template>

      <el-descriptions v-if="task" :column="2" border>
        <el-descriptions-item label="任务 ID">{{ task.task_id }}</el-descriptions-item>
        <el-descriptions-item label="状态">
          <el-tag>{{ task.status }}</el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="类型">{{ task.source_type }}</el-descriptions-item>
        <el-descriptions-item label="协议">{{ task.protocol || "-" }}</el-descriptions-item>
        <el-descriptions-item label="音频检测">{{ task.has_audio ? "启用" : "跳过" }}</el-descriptions-item>
        <el-descriptions-item label="监控时长">{{ task.duration_seconds }} 秒</el-descriptions-item>
        <el-descriptions-item label="来源" :span="2">{{ task.url_masked || "-" }}</el-descriptions-item>
      </el-descriptions>

      <el-divider content-position="left">报告结论</el-divider>
      <el-alert
        v-if="report?.conclusion"
        :title="report.conclusion === 'passed' ? '评价通过' : '评价未通过'"
        :type="report.conclusion === 'passed' ? 'success' : 'error'"
        show-icon
        :description="report.failed_reason || '全部基础检测项通过'"
      />
      <el-empty v-else description="报告尚未生成" />

      <el-divider content-position="left">检测指标</el-divider>
      <el-table :data="report?.metrics || []" empty-text="暂无指标">
        <el-table-column prop="check_item" label="检测项" width="160" />
        <el-table-column prop="passed" label="是否通过" width="120">
          <template #default="{ row }">
            <el-tag :type="row.passed ? 'success' : 'danger'">
              {{ row.passed ? "通过" : "失败" }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="实际值">
          <template #default="{ row }">
            <pre>{{ formatJson(row.actual_value) }}</pre>
          </template>
        </el-table-column>
        <el-table-column label="阈值">
          <template #default="{ row }">
            <pre>{{ formatJson(row.threshold_value) }}</pre>
          </template>
        </el-table-column>
      </el-table>

      <el-divider content-position="left">证据</el-divider>
      <el-table :data="report?.evidence || []" empty-text="暂无证据">
        <el-table-column prop="evidence_type" label="类型" width="160" />
        <el-table-column prop="check_item" label="检测项" width="160" />
        <el-table-column prop="storage_url" label="存储地址" show-overflow-tooltip />
        <el-table-column prop="file_hash" label="Hash" show-overflow-tooltip />
      </el-table>
    </el-card>
  </div>
</template>

<style scoped>
.toolbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

pre {
  margin: 0;
  white-space: pre-wrap;
  word-break: break-word;
}
</style>
