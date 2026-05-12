<template>
  <div>
    <div class="flex justify-between items-center mb-4">
      <h1 class="text-[22px] font-bold">{{ listTitle }}</h1>
      <NButton type="primary" tag="a" :href="router.resolve('/tasks/create').href">
        <template #icon><NIcon size="18"><AddOutline /></NIcon></template>创建任务
      </NButton>
    </div>

    <div class="flex items-center gap-3 mb-4 bg-white rounded-lg px-4 py-3 shadow-sm">
      <span class="text-sm text-gray-500">筛选状态：</span>
      <NSelect
        v-model:value="statusFilter"
        :options="statusOptions"
        placeholder="全部"
        style="width:140px"
        @update:value="fetchTasks"
      />
    </div>

    <NSpin :show="loading">
      <div v-if="filteredTasks.length === 0" class="text-gray-400 text-center py-8">暂无任务</div>
      <div class="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-3">
      <NCard
        v-for="task in filteredTasks"
        :key="task.id"
        :bordered="false"
        class="cursor-pointer hover:shadow-md transition-shadow"
        @click="router.push(`/tasks/${task.id}`)"
      >
        <div class="flex justify-between items-center mb-2">
          <span class="text-base font-semibold text-blue-500">{{ task.title }}</span>
          <NTag :size="'small'" :type="statusType(task.status)" :bordered="false">
            {{ STATUS_LABELS[task.status] || task.status }}
          </NTag>
        </div>
        <div class="text-xs text-gray-400 flex gap-4">
          <span>创建者：{{ task.creator?.username || "未知" }}</span>
          <span>创建时间：{{ new Date(task.created_at).toLocaleString("zh-CN") }}</span>
        </div>
        <div v-if="task.description" class="text-sm text-gray-500 mt-2 truncate max-w-[600px]">{{ task.description }}</div>
        <NSteps v-if="task.stages.length" size="small" class="mt-2">
          <NStep
            v-for="s in task.stages"
            :key="s.id"
            :title="STAGE_LABELS[s.stage_type]"
            :status="stepStatus(s.status)"
          />
        </NSteps>
      </NCard>
      </div>
    </NSpin>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from "vue";
import { useRouter, useRoute } from "vue-router";
import { tasksApi } from "@/api/tasks";
import { useAuthStore } from "@/stores/auth";
import type { Task } from "@/types";
import { STATUS_LABELS, STAGE_LABELS } from "@/types";
import { AddOutline } from "@vicons/ionicons5";

const router = useRouter();
const route = useRoute();
const auth = useAuthStore();
const tasks = ref<Task[]>([]);
const loading = ref(true);
const statusFilter = ref((route.query.status_filter as string) || "");
const showMine = computed(() => route.query.mine === "1");
const showAvailable = computed(() => route.query.available === "1");

const listTitle = computed(() => {
  if (showMine.value) return "我的任务";
  if (showAvailable.value) return "可接任务";
  if (statusFilter.value) return STATUS_LABELS[statusFilter.value] || "任务列表";
  return "任务列表";
});

const statusOptions = [
  { label: "全部", value: "" },
  ...Object.entries(STATUS_LABELS).map(([k, v]) => ({ label: v, value: k })),
];

const filteredTasks = computed(() => {
  let list = tasks.value;
  if (statusFilter.value) {
    list = list.filter((t) => t.status === statusFilter.value);
  }
  if (showMine.value && auth.user) {
    list = list.filter((t) =>
      t.stages.some((s) => s.assignee_id === auth.user!.id && s.status === "in_progress") ||
      t.creator_id === auth.user!.id
    );
  }
  if (showAvailable.value) {
    list = list.filter((t) => t.stages.some((s) => s.status === "pending" && t.status !== "completed"));
  }
  return list;
});

function statusType(s: string): any {
  const m: Record<string, any> = { pending: "default", translating: "info", proofreading: "warning", consensus: "warning", completed: "success" };
  return m[s] || "default";
}

function stepStatus(s: string): "process" | "finish" | "wait" {
  const m: Record<string, "process" | "finish" | "wait"> = { pending: "wait", in_progress: "process", completed: "finish", skipped: "wait" };
  return m[s] || "wait";
}

async function fetchTasks() {
  loading.value = true;
  try {
    tasks.value = await tasksApi.list(statusFilter.value || undefined);
  } catch (e) { console.error(e); }
  finally { loading.value = false; }
}

onMounted(fetchTasks);
</script>
