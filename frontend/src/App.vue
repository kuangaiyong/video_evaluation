<template>
  <el-container class="layout">
    <el-header class="header">
      <div class="brand">音视频评价系统</div>
      <el-menu mode="horizontal" router :default-active="$route.path" class="nav">
        <el-menu-item index="/tasks/create">创建任务</el-menu-item>
        <el-menu-item index="/tasks">任务列表</el-menu-item>
      </el-menu>
    </el-header>
    <el-main>
      <router-view />
    </el-main>
  </el-container>
</template>

<style scoped>
.layout {
  min-height: 100vh;
}

.header {
  display: flex;
  align-items: center;
  gap: 32px;
  background: #ffffff;
  border-bottom: 1px solid #e4e7ed;
}

.brand {
  font-size: 18px;
  font-weight: 700;
  white-space: nowrap;
}

.nav {
  flex: 1;
  border-bottom: none;
}
</style>
