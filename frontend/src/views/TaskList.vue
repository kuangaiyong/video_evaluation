<script setup lang="ts">
import { ElMessage } from "element-plus";
import { onMounted, ref } from "vue";
import { useRouter } from "vue-router";

import { listEvaluations } from "../api/evaluations";
import type { Task } from "../types";

const router = useRouter();
const loading = ref(false);
const tasks = ref<Task[]>([]);
const total = ref(0);

function statusType(status: Task["status"]) {
  if (status === "success") return "success";
  if (status === "failed" || status === "timeout") return "danger";
  if (status === "running") return "warning";
  return "info";
}

async function loadTasks() {
  loading.value = true;
  try {
    const data = await listEvaluations();
    tasks.value = data.items;
    total.value = data.total;
  } catch (error) {
    ElMessage.error("加载任务列表失败");
  } finally {
    loading.value = false;
  }
}

onMounted(loadTasks);
</script>

<template>
  <div class="page">
    <el-card class="page-card">
      <template #header>
        <div class="toolbar">
          <strong>任务列表</strong>
          <div>
            <el-button @click="loadTasks">刷新</el-button>
            <el-button type="primary" @click="router.push('/tasks/create')">创建任务</el-button>
          </div>
        </div>
      </template>

      <el-table v-loading="loading" :data="tasks" empty-text="暂无任务">
        <el-table-column label="任务 ID" min-width="240">
          <template #default="{ row }">
            <el-link type="primary" @click="router.push(`/tasks/${row.task_id}`)">
              {{ row.task_id }}
            </el-link>
          </template>
        </el-table-column>
        <el-table-column prop="source_type" label="类型" width="100" />
        <el-table-column prop="protocol" label="协议" width="120" />
        <el-table-column label="状态" width="120">
          <template #default="{ row }">
            <el-tag :type="statusType(row.status)">{{ row.status }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="url_masked" label="来源" min-width="240" show-overflow-tooltip />
        <el-table-column prop="created_at" label="创建时间" width="190" />
      </el-table>

      <div class="footer muted">共 {{ total }} 个任务</div>
    </el-card>
  </div>
</template>

<style scoped>
.toolbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.footer {
  margin-top: 16px;
  text-align: right;
}
</style>
