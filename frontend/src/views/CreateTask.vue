<script setup lang="ts">
import { ElMessage } from "element-plus";
import { reactive, ref } from "vue";
import { useRouter } from "vue-router";

import { createStreamEvaluation } from "../api/evaluations";

const router = useRouter();
const submitting = ref(false);
const form = reactive({
  protocol: "RTSP",
  url: "",
  duration_seconds: 300,
  has_audio: true,
  width: 1920,
  height: 1080,
  fps: 25,
  bitrate_kbps: 4096,
  bitrate_tolerance: 0.25
});

async function submit() {
  submitting.value = true;
  try {
    const task = await createStreamEvaluation({
      source_type: "stream",
      protocol: form.protocol,
      url: form.url,
      duration_seconds: form.duration_seconds,
      has_audio: form.has_audio,
      expectation: {
        width: form.width,
        height: form.height,
        fps: form.fps,
        bitrate_kbps: form.bitrate_kbps,
        bitrate_tolerance: form.bitrate_tolerance
      },
      streams: [],
      rule_profile: "default"
    });
    ElMessage.success("任务已创建");
    router.push(`/tasks/${task.task_id}`);
  } finally {
    submitting.value = false;
  }
}
</script>

<template>
  <div class="page">
    <el-card class="page-card">
      <template #header>
        <div>
          <strong>创建实时流评价任务</strong>
          <span class="muted">  首期先支持实时流任务，文件任务接口已预留。</span>
        </div>
      </template>

      <el-form :model="form" label-width="130px" @submit.prevent>
        <el-form-item label="协议类型">
          <el-select v-model="form.protocol">
            <el-option label="RTSP" value="RTSP" />
            <el-option label="RTSPS" value="RTSPS" />
            <el-option label="HLS" value="HLS" />
            <el-option label="HLS HTTPS" value="HLS_HTTPS" />
            <el-option label="HTTP-FLV" value="FLV_HTTP" />
            <el-option label="HTTPS-FLV" value="FLV_HTTPS" />
          </el-select>
        </el-form-item>

        <el-form-item label="流地址">
          <el-input v-model="form.url" placeholder="rtsp://user:token@example.com/live/main" />
        </el-form-item>

        <el-form-item label="监控时长">
          <el-input-number v-model="form.duration_seconds" :min="1" :max="1800" />
          <span class="hint">秒</span>
        </el-form-item>

        <el-form-item label="包含音频">
          <el-switch v-model="form.has_audio" />
        </el-form-item>

        <el-divider content-position="left">期望参数</el-divider>

        <el-row :gutter="16">
          <el-col :span="6">
            <el-form-item label="宽度">
              <el-input-number v-model="form.width" :min="1" />
            </el-form-item>
          </el-col>
          <el-col :span="6">
            <el-form-item label="高度">
              <el-input-number v-model="form.height" :min="1" />
            </el-form-item>
          </el-col>
          <el-col :span="6">
            <el-form-item label="帧率">
              <el-input-number v-model="form.fps" :min="1" />
            </el-form-item>
          </el-col>
          <el-col :span="6">
            <el-form-item label="码率 kbps">
              <el-input-number v-model="form.bitrate_kbps" :min="1" />
            </el-form-item>
          </el-col>
        </el-row>

        <el-form-item label="码率容忍度">
          <el-input-number v-model="form.bitrate_tolerance" :min="0" :max="1" :step="0.05" />
        </el-form-item>

        <el-form-item>
          <el-button type="primary" :loading="submitting" @click="submit">提交任务</el-button>
          <el-button @click="router.push('/tasks')">返回列表</el-button>
        </el-form-item>
      </el-form>
    </el-card>
  </div>
</template>

<style scoped>
.hint {
  margin-left: 8px;
  color: #8492a6;
}
</style>
