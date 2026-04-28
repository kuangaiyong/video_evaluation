import { createRouter, createWebHistory } from "vue-router";

import CreateTask from "../views/CreateTask.vue";
import TaskDetail from "../views/TaskDetail.vue";
import TaskList from "../views/TaskList.vue";

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: "/", redirect: "/tasks" },
    { path: "/tasks", component: TaskList },
    { path: "/tasks/create", component: CreateTask },
    { path: "/tasks/:taskId", component: TaskDetail, props: true }
  ]
});

export default router;
