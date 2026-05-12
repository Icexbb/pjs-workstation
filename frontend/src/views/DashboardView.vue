<template>
  <div>
    <h1 class="text-[22px] font-bold mb-1">工作台</h1>
    <p class="text-gray-400 mb-5">欢迎回来，{{ auth.user?.username }}</p>

    <div class="grid grid-cols-3 gap-3 mb-5">
      <NCard :bordered="false" class="text-center !p-4 cursor-pointer hover:shadow-md transition-shadow" @click="router.push('/tasks?mine=1')">
        <div class="flex justify-center mb-1"><NIcon size="30" color="#3b82f6"><DocumentTextOutline /></NIcon></div>
        <div class="text-[22px] font-bold text-blue-500">{{ myTasks.length }}</div>
        <div class="text-xs text-gray-400 mt-1">我的任务</div>
      </NCard>
      <NCard :bordered="false" class="text-center !p-4 cursor-pointer hover:shadow-md transition-shadow" @click="router.push('/tasks?available=1')">
        <div class="flex justify-center mb-1"><NIcon size="30" color="#3b82f6"><BulbOutline /></NIcon></div>
        <div class="text-[22px] font-bold text-blue-500">{{ availableTasks.length }}</div>
        <div class="text-xs text-gray-400 mt-1">可接任务</div>
      </NCard>
      <NCard :bordered="false" class="text-center !p-4 cursor-pointer hover:shadow-md transition-shadow" @click="router.push('/tasks?status_filter=completed')">
        <div class="flex justify-center mb-1"><NIcon size="30" color="#3b82f6"><CheckmarkDoneOutline /></NIcon></div>
        <div class="text-[22px] font-bold text-blue-500">{{ tasks.filter(t => t.status === 'completed').length }}</div>
        <div class="text-xs text-gray-400 mt-1">已完成</div>
      </NCard>
    </div>

    <NCard title="我的任务" :bordered="false" class="mb-4">
      <template #header-extra>
        <router-link to="/tasks?mine=1" class="text-xs text-gray-400">查看全部</router-link>
      </template>
      <div v-if="myTasks.length === 0" class="text-gray-400 text-sm py-4 text-center">暂无任务</div>
      <div class="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-3">
      <NCard
        v-for="task in myTasks.slice(0, 5)"
        :key="task.id"
        size="small"
        :bordered="true"
        class="cursor-pointer hover:shadow-md transition-shadow"
        @click="router.push(`/tasks/${task.id}`)"
      >
        <div class="flex justify-between items-center mb-2">
          <span class="text-sm font-semibold text-blue-500 truncate">{{ task.title }}</span>
          <NTag :size="'small'" :type="statusType(task.status)" :bordered="false">
            {{ STATUS_LABELS[task.status] || task.status }}
          </NTag>
        </div>
        <div class="text-xs text-gray-400 mb-2">创建者：{{ task.creator?.username || "未知" }} · {{ new Date(task.created_at).toLocaleString("zh-CN") }}</div>
        <NSteps v-if="task.stages.length" size="small">
          <NStep
            v-for="s in task.stages"
            :key="s.id"
            :title="STAGE_LABELS[s.stage_type]"
            :status="stepStatus(s.status)"
          />
        </NSteps>
      </NCard>
      </div>
    </NCard>

    <NCard title="所有任务" :bordered="false">
      <template #header-extra>
        <router-link to="/tasks" class="text-xs text-gray-400">查看全部</router-link>
      </template>
      <div v-if="tasks.length === 0" class="text-gray-400 text-sm py-4 text-center">暂无任务</div>
      <div class="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-3">
      <NCard
        v-for="task in allTasksSorted"
        :key="task.id"
        size="small"
        :bordered="true"
        class="cursor-pointer hover:shadow-md transition-shadow"
        :class="task.status === 'completed' ? 'opacity-40' : ''"
        @click="router.push(`/tasks/${task.id}`)"
      >
        <div class="flex justify-between items-center mb-2">
          <span class="text-sm font-semibold text-blue-500 truncate">{{ task.title }}</span>
          <NTag :size="'small'" :type="statusType(task.status)" :bordered="false">
            {{ STATUS_LABELS[task.status] || task.status }}
          </NTag>
        </div>
        <div class="text-xs text-gray-400 mb-2">创建者：{{ task.creator?.username || "未知" }} · {{ new Date(task.created_at).toLocaleString("zh-CN") }}</div>
        <NSteps v-if="task.stages.length" size="small">
          <NStep
            v-for="s in task.stages"
            :key="s.id"
            :title="STAGE_LABELS[s.stage_type]"
            :status="stepStatus(s.status)"
          />
        </NSteps>
      </NCard>
      </div>
    </NCard>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from "vue";
import { useRouter } from "vue-router";
import { useAuthStore } from "@/stores/auth";
import { tasksApi } from "@/api/tasks";
import type { Task } from "@/types";
import { STATUS_LABELS, STAGE_LABELS } from "@/types";
import { DocumentTextOutline, BulbOutline, CheckmarkDoneOutline } from "@vicons/ionicons5";

const router = useRouter();

const auth = useAuthStore();
const tasks = ref<Task[]>([]);

const myTasks = computed(() => {
  if (!auth.user) return [];
  return tasks.value.filter((t) =>
    t.stages.some((s) => s.assignee_id === auth.user!.id && s.status === "in_progress") ||
    t.creator_id === auth.user!.id
  );
});

const availableTasks = computed(() =>
  tasks.value.filter((t) => t.stages.some((s) => s.status === "pending" && t.status !== "completed"))
);

const allTasksSorted = computed(() =>
  [...tasks.value].sort((a, b) => {
    if (a.status === "completed" && b.status !== "completed") return 1;
    if (a.status !== "completed" && b.status === "completed") return -1;
    return new Date(b.created_at).getTime() - new Date(a.created_at).getTime();
  })
);

function statusType(s: string): any {
  const m: Record<string, any> = { pending: "default", translating: "info", proofreading: "warning", consensus: "warning", completed: "success" };
  return m[s] || "default";
}

function stepStatus(s: string): "process" | "finish" | "wait" {
  const m: Record<string, "process" | "finish" | "wait"> = { pending: "wait", in_progress: "process", completed: "finish", skipped: "wait" };
  return m[s] || "wait";
}

onMounted(async () => {
  try { tasks.value = await tasksApi.list(); } catch (e) { console.error(e); }
});
</script>
