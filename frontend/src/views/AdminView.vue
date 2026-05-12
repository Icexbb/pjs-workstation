<template>
  <div>
    <div class="flex justify-between items-center mb-5">
      <h1 class="text-[22px] font-bold">管理后台</h1>
      <router-link to="/profile" class="text-sm text-blue-500">← 返回账户信息</router-link>
    </div>

    <NCard :bordered="false" title="用户权限管理" class="mb-6">
      <NSpin :show="usersLoading">
        <NDataTable :columns="userColumns" :data="users" :bordered="false" size="small" :pagination="{ pageSize: 20 }" />
      </NSpin>
    </NCard>

    <NCard :bordered="false" title="所有任务">
      <div class="flex gap-3 mb-4">
        <NInput v-model:value="taskSearch" placeholder="搜索任务标题 / 创建者..." clearable class="flex-1" />
        <NSelect
          v-model:value="taskStatusFilter"
          :options="statusFilterOptions"
          placeholder="按状态筛选"
          clearable
          style="width: 160px"
        />
      </div>
      <NSpin :show="tasksLoading">
        <div v-if="filteredTasks.length === 0" class="text-gray-400 text-sm py-4 text-center">暂无任务</div>
        <NDataTable
          v-else
          :columns="taskColumns"
          :data="filteredTasks"
          :bordered="false"
          size="small"
          :pagination="{ pageSize: 20 }"
          :row-class-name="rowClassName"
        />
      </NSpin>
    </NCard>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, computed, h } from "vue";
import type { DataTableColumns } from "naive-ui";
import { NTag, NButton, NPopconfirm } from "naive-ui";
import { usersApi } from "@/api/users";
import { tasksApi } from "@/api/tasks";
import type { User, Task } from "@/types";
import { STATUS_LABELS } from "@/types";

const message = useMessage();

// ── Users ───────────────────────────────────────────────

const users = ref<User[]>([]);
const usersLoading = ref(true);

const userColumns: DataTableColumns<User> = [
  { title: "用户名", key: "username", width: 120 },
  { title: "昵称", key: "nickname", width: 120, render: (row) => row.nickname || "-" },
  { title: "邮箱", key: "email", width: 200 },
  {
    title: "管理", key: "is_admin", width: 80,
    render: (row) => h(NTag, { size: "small", type: row.is_admin ? "error" : "default", bordered: false }, { default: () => row.is_admin ? "管理员" : "普通" }),
  },
  {
    title: "翻译", key: "is_translator", width: 80,
    render: (row) => h(NTag, { size: "small", type: row.is_translator ? "success" : "default", bordered: false }, { default: () => row.is_translator ? "是" : "否" }),
  },
  {
    title: "校对", key: "is_proofreader", width: 80,
    render: (row) => h(NTag, { size: "small", type: row.is_proofreader ? "success" : "default", bordered: false }, { default: () => row.is_proofreader ? "是" : "否" }),
  },
  {
    title: "时轴", key: "is_timeliner", width: 80,
    render: (row) => h(NTag, { size: "small", type: row.is_timeliner ? "success" : "default", bordered: false }, { default: () => row.is_timeliner ? "是" : "否" }),
  },
  {
    title: "轴校", key: "is_timeline_proofreader", width: 80,
    render: (row) => h(NTag, { size: "small", type: row.is_timeline_proofreader ? "success" : "default", bordered: false }, { default: () => row.is_timeline_proofreader ? "是" : "否" }),
  },
  {
    title: "发布", key: "is_publisher", width: 80,
    render: (row) => h(NTag, { size: "small", type: row.is_publisher ? "success" : "default", bordered: false }, { default: () => row.is_publisher ? "是" : "否" }),
  },
  {
    title: "操作", key: "actions", width: 320,
    render: (row) => {
      const locked = row.username === "admin";
      return h("div", { class: "flex gap-1" }, [
        h(NButton, { size: "tiny", type: row.is_admin ? "warning" : "default", disabled: locked, onClick: () => toggleRole(row, "admin") }, { default: () => row.is_admin ? "取消管理员" : "设为管理员" }),
        h(NButton, { size: "tiny", type: row.is_translator ? "warning" : "default", disabled: locked, onClick: () => toggleRole(row, "translator") }, { default: () => row.is_translator ? "取消翻译" : "设为翻译" }),
        h(NButton, { size: "tiny", type: row.is_proofreader ? "warning" : "default", disabled: locked, onClick: () => toggleRole(row, "proofreader") }, { default: () => row.is_proofreader ? "取消校对" : "设为校对" }),
        h(NButton, { size: "tiny", type: row.is_timeliner ? "warning" : "default", disabled: locked, onClick: () => toggleRole(row, "timeliner") }, { default: () => row.is_timeliner ? "取消时轴" : "设为时轴" }),
        h(NButton, { size: "tiny", type: row.is_timeline_proofreader ? "warning" : "default", disabled: locked, onClick: () => toggleRole(row, "timeline_proofreader") }, { default: () => row.is_timeline_proofreader ? "取消轴校" : "设为轴校" }),
        h(NButton, { size: "tiny", type: row.is_publisher ? "warning" : "default", disabled: locked, onClick: () => toggleRole(row, "publisher") }, { default: () => row.is_publisher ? "取消发布" : "设为发布" }),
      ]);
    },
  },
];

async function toggleRole(user: User, role: string) {
  const body: Record<string, boolean> = {};
  if (role === "admin") {
    body.is_admin = !user.is_admin;
  }
  if (role === "translator") {
    body.is_translator = !user.is_translator;
    // removing translator also removes proofreader
    if (!body.is_translator) {
      body.is_proofreader = false;
    }
  }
  if (role === "proofreader") {
    body.is_proofreader = !user.is_proofreader;
    if (body.is_proofreader) {
      body.is_translator = true;
    }
  }
  if (role === "timeliner") {
    body.is_timeliner = !user.is_timeliner;
    if (!body.is_timeliner) {
      body.is_timeline_proofreader = false;
    }
  }
  if (role === "timeline_proofreader") {
    body.is_timeline_proofreader = !user.is_timeline_proofreader;
    // granting timeline_proofreader also grants timeliner
    if (body.is_timeline_proofreader) {
      body.is_timeliner = true;
    }
  }
  if (role === "publisher") {
    body.is_publisher = !user.is_publisher;
    // granting publisher also grants admin
    if (body.is_publisher) {
      body.is_admin = true;
    }
  }
  try {
    await usersApi.updateRoles(user.id, body);
    message.success("权限已更新");
    await fetchUsers();
  } catch { message.error("更新失败"); }
}

async function fetchUsers() {
  usersLoading.value = true;
  try { users.value = await usersApi.list(); }
  catch { /* ignore */ }
  finally { usersLoading.value = false; }
}

// ── Tasks ───────────────────────────────────────────────

const allTasks = ref<Task[]>([]);
const tasksLoading = ref(true);
const taskSearch = ref("");
const taskStatusFilter = ref<string | null>(null);

const statusFilterOptions = Object.entries(STATUS_LABELS).map(([value, label]) => ({
  label,
  value,
}));

const filteredTasks = computed(() => {
  let list = allTasks.value;
  const q = taskSearch.value.trim().toLowerCase();
  if (q) {
    list = list.filter((t) =>
      t.title.toLowerCase().includes(q) ||
      (t.creator?.username || "").toLowerCase().includes(q) ||
      (t.creator?.nickname || "").toLowerCase().includes(q)
    );
  }
  if (taskStatusFilter.value) {
    list = list.filter((t) => t.status === taskStatusFilter.value);
  }
  return list;
});

const taskColumns: DataTableColumns<Task> = [
  {
    title: "任务标题", key: "title", width: 220, ellipsis: { tooltip: true },
    sorter: (a, b) => a.title.localeCompare(b.title, "zh-CN"),
    render: (row) => row.title,
  },
  {
    title: "状态", key: "status", width: 100,
    sorter: (a, b) => a.status.localeCompare(b.status),
    render: (row) => h(NTag, { size: "small", bordered: false }, { default: () => STATUS_LABELS[row.status] || row.status }),
  },
  {
    title: "创建者", key: "creator", width: 120,
    sorter: (a, b) => {
      const na = (a.creator?.nickname || a.creator?.username || "");
      const nb = (b.creator?.nickname || b.creator?.username || "");
      return na.localeCompare(nb, "zh-CN");
    },
    render: (row) => row.creator?.nickname || row.creator?.username || "-",
  },
  {
    title: "是否删除", key: "is_deleted", width: 90,
    sorter: (a, b) => Number(a.is_deleted) - Number(b.is_deleted),
    render: (row) =>
      h(NTag, { size: "small", type: row.is_deleted ? "error" : "success", bordered: false }, { default: () => row.is_deleted ? "已删除" : "正常" }),
  },
  {
    title: "创建时间", key: "created_at", width: 150,
    sorter: (a, b) => new Date(a.created_at).getTime() - new Date(b.created_at).getTime(),
    render: (row) => new Date(row.created_at).toLocaleString("zh-CN"),
  },
  {
    title: "操作", key: "actions", width: 420,
    render: (row) =>
      h("div", { class: "flex gap-1" }, [
        row.is_deleted
          ? h("div", { class: "flex gap-1" }, [
              h(NButton, { size: "tiny", type: "primary", onClick: () => handleRestore(row.id) }, { default: () => "恢复" }),
              h(
                NPopconfirm,
                { onPositiveClick: () => handlePermanentDelete(row.id) },
                {
                  trigger: () => h(NButton, { size: "tiny", type: "error" }, { default: () => "彻底删除" }),
                  default: () => "此操作不可撤销，确定彻底删除该任务？",
                }
              ),
            ])
          : h(
              NPopconfirm,
              { onPositiveClick: () => handleSoftDelete(row.id) },
              {
                trigger: () => h(NButton, { size: "tiny", type: "warning" }, { default: () => "删除" }),
                default: () => "确定删除此任务？删除后可在此页面恢复。",
              }
            ),
      ]),
  },
];

function rowClassName(row: Task): string {
  return row.is_deleted ? "opacity-50" : "";
}

async function handleSoftDelete(id: string) {
  try {
    await tasksApi.delete(id);
    message.success("任务已逻辑删除");
    await fetchTasks();
  } catch (e: any) { message.error(e.response?.data?.detail || "删除失败"); }
}

async function handleRestore(id: string) {
  try {
    await tasksApi.restore(id);
    message.success("任务已恢复");
    await fetchTasks();
  } catch { message.error("恢复失败"); }
}

async function handlePermanentDelete(id: string) {
  try {
    await tasksApi.permanentDelete(id);
    message.success("任务已彻底删除");
    await fetchTasks();
  } catch { message.error("删除失败"); }
}

async function fetchTasks() {
  tasksLoading.value = true;
  try { allTasks.value = await tasksApi.list(undefined, true); }
  catch { /* ignore */ }
  finally { tasksLoading.value = false; }
}

onMounted(() => {
  fetchUsers();
  fetchTasks();
});
</script>
