<template>
  <NSpin :show="!task">
    <div v-if="task">
      <div class="flex justify-between items-center mb-4">
        <h1 class="text-[22px] font-bold">{{ task.title }}</h1>
        <div class="flex items-center gap-3">
          <NButton v-if="task.status !== 'completed'" size="small" type="primary" @click="goToWork">
            <template #icon><NIcon size="18"><OpenOutline /></NIcon></template>进入工作
          </NButton>
          <NPopconfirm v-if="canDelete" @positive-click="handleDelete">
            <template #trigger>
              <NButton type="error" size="small">
                <template #icon><NIcon size="18"><TrashOutline /></NIcon></template>删除任务
              </NButton>
            </template>
            确定删除此任务？
          </NPopconfirm>
          <NTag :type="statusType(task.status)" size="medium" :bordered="false">
            {{ STATUS_LABELS[task.status] || task.status }}
          </NTag>
        </div>
      </div>

      <NCard :bordered="false" class="mb-4">
        <div class="text-xs text-gray-400 flex gap-4 mb-2">
          <span>创建者：{{ task.creator?.username }}</span>
          <span>创建时间：{{ new Date(task.created_at).toLocaleString("zh-CN") }}</span>
          <span>段数：{{ task.segments.length }}</span>
        </div>
        <div v-if="task.description" class="text-sm text-gray-600 whitespace-pre-wrap">{{ task.description }}</div>
      </NCard>

      <div class="flex gap-6 mb-4">
        <!-- Left: Workflow -->
        <NCard title="工作流程" :bordered="false" class="flex-1">
          <NSteps v-if="task.stages.length" vertical>
            <NStep
              v-for="stage in task.stages"
              :key="stage.id"
              :title="STAGE_LABELS[stage.stage_type]"
              :status="stepStatus(stage.status)"
            >
              <div class="flex items-center gap-2 mt-1">
                <NTag :type="stageStatusType(stage.status)" size="small" :bordered="false">
                  {{ STAGE_STATUS_LABELS[stage.status] }}
                </NTag>
                <span v-if="stage.assignee" class="text-xs text-gray-500">{{ stage.assignee.nickname || stage.assignee.username }}</span>
                <span v-else class="text-xs text-gray-300">未分配</span>
                <span v-if="stage.status === 'completed'" class="text-xs text-gray-400">
                  {{ new Date(stage.updated_at).toLocaleString("zh-CN") }}
                </span>
              </div>
            </NStep>
          </NSteps>
        </NCard>

        <!-- Right: Assignee panel -->
        <NCard title="负责人" :bordered="false" class="w-[320px] flex-shrink-0">
          <!-- 翻译 -->
          <div class="mb-4">
            <div class="text-xs text-gray-400 mb-1.5">翻译</div>
            <div v-if="transStage.assignee" class="flex items-center justify-between">
              <span class="text-sm font-medium">{{ transStage.assignee.nickname || transStage.assignee.username }}</span>
              <div class="flex gap-1">
                <NButton
                  v-if="isAssignee(transStage)"
                  size="tiny"
                  quaternary
                  @click="unclaimStage('translation')"
                >放弃</NButton>
                <NButton
                  v-if="isAssignee(transStage) || canManageStage(transStage)"
                  size="tiny"
                  quaternary
                  type="primary"
                  @click="openTransfer('translation')"
                >转交</NButton>
              </div>
            </div>
            <div v-else class="flex items-center justify-between">
              <span class="text-sm text-gray-300">待认领</span>
              <div class="flex gap-1">
                <NButton
                  v-if="canClaimTrans"
                  size="tiny"
                  type="primary"
                  @click="claimStage('translation')"
                >接活</NButton>
                <NButton
                  v-if="canManageStage(transStage)"
                  size="tiny"
                  quaternary
                  @click="openTransfer('translation')"
                >指派</NButton>
              </div>
            </div>
          </div>

          <!-- 校对 -->
          <div v-if="task.enable_proofreading" class="mb-4">
            <div class="text-xs text-gray-400 mb-1.5">校对</div>
            <div v-if="proofStage?.assignee" class="flex items-center justify-between">
              <span class="text-sm font-medium">
                {{ proofStage.assignee.nickname || proofStage.assignee.username }}
                <span v-if="proofStage.status === 'pending'" class="text-[11px] text-orange-400 ml-1">· 等待前序完成</span>
              </span>
              <div class="flex gap-1">
                <NButton
                  v-if="isAssignee(proofStage)"
                  size="tiny"
                  quaternary
                  @click="unclaimStage('proofreading')"
                >放弃</NButton>
                <NButton
                  v-if="isAssignee(proofStage) || canManageStage(proofStage)"
                  size="tiny"
                  quaternary
                  type="primary"
                  @click="openTransfer('proofreading')"
                >转交</NButton>
              </div>
            </div>
            <div v-else class="flex items-center justify-between">
              <span class="text-sm text-gray-300">待认领</span>
              <div class="flex gap-1">
                <NButton
                  v-if="canClaimProof"
                  size="tiny"
                  type="primary"
                  @click="claimStage('proofreading')"
                >接活</NButton>
                <NButton
                  v-if="canManageStage(proofStage)"
                  size="tiny"
                  quaternary
                  @click="openTransfer('proofreading')"
                >指派</NButton>
              </div>
            </div>
          </div>

          <!-- 时轴 -->
          <div v-if="task.enable_timing" class="mb-4">
            <div class="text-xs text-gray-400 mb-1.5">时轴</div>
            <div v-if="timingStage?.assignee" class="flex items-center justify-between">
              <span class="text-sm font-medium">
                {{ timingStage.assignee.nickname || timingStage.assignee.username }}
                <span v-if="timingStage.status === 'pending'" class="text-[11px] text-orange-400 ml-1">· 等待前序完成</span>
              </span>
              <div class="flex gap-1">
                <NButton
                  v-if="isAssignee(timingStage)"
                  size="tiny"
                  quaternary
                  @click="unclaimStage('timing')"
                >放弃</NButton>
                <NButton
                  v-if="isAssignee(timingStage) || canManageStage(timingStage)"
                  size="tiny"
                  quaternary
                  type="primary"
                  @click="openTransfer('timing')"
                >转交</NButton>
              </div>
            </div>
            <div v-else class="flex items-center justify-between">
              <span class="text-sm text-gray-300">待认领</span>
              <div class="flex gap-1">
                <NButton
                  v-if="canClaimTiming"
                  size="tiny"
                  type="primary"
                  @click="claimStage('timing')"
                >接活</NButton>
                <NButton
                  v-if="canManageStage(timingStage)"
                  size="tiny"
                  quaternary
                  @click="openTransfer('timing')"
                >指派</NButton>
              </div>
            </div>
          </div>

          <!-- 轴校 -->
          <div v-if="task.enable_timing_proofreading">
            <div class="text-xs text-gray-400 mb-1.5">轴校</div>
            <div v-if="timingProofStage?.assignee" class="flex items-center justify-between">
              <span class="text-sm font-medium">
                {{ timingProofStage.assignee.nickname || timingProofStage.assignee.username }}
                <span v-if="timingProofStage.status === 'pending'" class="text-[11px] text-orange-400 ml-1">· 等待前序完成</span>
              </span>
              <div class="flex gap-1">
                <NButton
                  v-if="isAssignee(timingProofStage)"
                  size="tiny"
                  quaternary
                  @click="unclaimStage('timing_proofreading')"
                >放弃</NButton>
                <NButton
                  v-if="isAssignee(timingProofStage) || canManageStage(timingProofStage)"
                  size="tiny"
                  quaternary
                  type="primary"
                  @click="openTransfer('timing_proofreading')"
                >转交</NButton>
              </div>
            </div>
            <div v-else class="flex items-center justify-between">
              <span class="text-sm text-gray-300">待认领</span>
              <div class="flex gap-1">
                <NButton
                  v-if="canClaimTimingProof"
                  size="tiny"
                  type="primary"
                  @click="claimStage('timing_proofreading')"
                >接活</NButton>
                <NButton
                  v-if="canManageStage(timingProofStage)"
                  size="tiny"
                  quaternary
                  @click="openTransfer('timing_proofreading')"
                >指派</NButton>
              </div>
            </div>
          </div>

          <!-- 发布 -->
          <div v-if="task.enable_publishing">
            <div class="text-xs text-gray-400 mb-1.5">发布</div>
            <div v-if="publishStage?.status === 'completed'" class="flex items-center justify-between">
              <NTag size="small" type="success" :bordered="false">已完成</NTag>
              <span class="text-xs text-gray-300">—</span>
            </div>
            <div v-else class="flex items-center justify-between">
              <NTag size="small" type="default" :bordered="false">待确认</NTag>
              <NButton
                v-if="canPublish"
                size="tiny"
                type="primary"
                @click="handlePublish"
              >确认发布</NButton>
            </div>
          </div>
        </NCard>
      </div>

      <!-- Segment preview -->
      <NCard title="翻译内容预览" :bordered="false">
        <div class="max-h-[260px] overflow-y-auto">
          <div v-for="seg in task.segments.slice(0, 10)" :key="seg.id" class="flex items-center py-1.5 border-b last:border-0 border-gray-50 text-sm">
            <span class="min-w-[28px] text-gray-300 font-semibold">{{ seg.segment_index + 1 }}</span>
            <span class="flex-1 truncate">{{ seg.source_text }}</span>
            <NTag v-if="seg.translated_text" size="tiny" type="success" :bordered="false" class="ml-1">译</NTag>
            <NTag v-if="seg.proofread_text" size="tiny" type="info" :bordered="false" class="ml-1">校</NTag>
            <NTag v-if="seg.consensus_text" size="tiny" type="warning" :bordered="false" class="ml-1">合</NTag>
          </div>
          <div v-if="task.segments.length > 10" class="text-center text-xs text-gray-400 py-2">
            还有 {{ task.segments.length - 10 }} 行...
          </div>
        </div>
      </NCard>

      <!-- Transfer modal -->
      <NModal v-model:show="showTransfer" :title="transferTitle" preset="card" style="width:460px">
        <NInput v-model:value="searchQuery" placeholder="搜索用户名 / 昵称 / 角色…" clearable class="mb-3" />
        <div v-if="filteredTransferUsers.length" class="max-h-[50vh] overflow-y-auto">
          <div
            v-for="u in filteredTransferUsers"
            :key="u.id"
            class="flex items-center justify-between py-2 px-3 rounded cursor-pointer"
            :class="transferableIds.has(u.id) ? 'hover:bg-gray-50' : 'opacity-40 cursor-not-allowed'"
            @click="transferableIds.has(u.id) && doAssign(u.id)"
          >
            <div>
              <span class="text-sm font-medium">{{ u.nickname || u.username }}</span>
              <span class="text-xs text-gray-400 ml-1.5">@{{ u.username }}</span>
              <span v-if="!transferableIds.has(u.id)" class="text-[11px] text-orange-400 ml-1">— {{ userDisableReason(u) }}</span>
            </div>
            <div class="flex gap-1">
              <NTag v-if="u.is_admin" size="tiny" type="error" :bordered="false">管理</NTag>
              <NTag v-if="u.is_translator" size="tiny" type="info" :bordered="false">翻译</NTag>
              <NTag v-if="u.is_proofreader" size="tiny" type="success" :bordered="false">校对</NTag>
              <NTag v-if="u.is_timeliner" size="tiny" type="warning" :bordered="false">时轴</NTag>
              <NTag v-if="u.is_timeline_proofreader" size="tiny" type="error" :bordered="false">轴校</NTag>
            </div>
          </div>
        </div>
        <div v-else class="text-center text-sm text-gray-400 py-4">无匹配用户</div>
      </NModal>
    </div>
  </NSpin>
</template>

<script setup lang="ts">
import { ref, onMounted, computed } from "vue";
import { useRoute, useRouter } from "vue-router";
import { useAuthStore } from "@/stores/auth";
import { tasksApi } from "@/api/tasks";
import { usersApi } from "@/api/users";
import type { Task, TaskStage, User } from "@/types";
import { STATUS_LABELS, STAGE_LABELS, STAGE_STATUS_LABELS } from "@/types";
import { OpenOutline, TrashOutline } from "@vicons/ionicons5";
import { useTaskSocket } from "@/composables/useTaskSocket";

const route = useRoute();
const router = useRouter();
const auth = useAuthStore();
const message = useMessage();
const task = ref<Task | null>(null);
const users = ref<User[]>([]);
const showTransfer = ref(false);
const transferStageType = ref<string>("");
const searchQuery = ref("");

const canDelete = computed(() => task.value && auth.user && (task.value.creator_id === auth.user.id || auth.isAdmin));

const transStage = computed(() => task.value?.stages.find(s => s.stage_type === "translation")!);
const proofStage = computed(() => task.value?.stages.find(s => s.stage_type === "proofreading"));
const timingStage = computed(() => task.value?.stages.find(s => s.stage_type === "timing"));
const timingProofStage = computed(() => task.value?.stages.find(s => s.stage_type === "timing_proofreading"));
const publishStage = computed(() => task.value?.stages.find(s => s.stage_type === "publishing"));

function canManageStage(s: TaskStage | undefined): boolean {
  if (!task.value || !auth.user) return false;
  if (task.value.creator_id === auth.user.id) return true;
  if (!auth.isAdmin) return false;
  const roleMap: Record<string, boolean | undefined> = {
    translation: auth.isTranslator,
    proofreading: auth.isProofreader,
    timing: auth.isTimeliner,
    timing_proofreading: auth.isTimelineProofreader,
    consensus: auth.isTranslator,
  };
  return roleMap[s?.stage_type || ""] ?? false;
}

const canPublish = computed(() => task.value && auth.user && (task.value.creator_id === auth.user.id || auth.isAdmin));

const canClaimTrans = computed(() => {
  if (!transStage.value || transStage.value.status !== "pending") return false;
  if (!auth.isTranslator) return false;
  return true;
});

const canClaimProof = computed(() => {
  if (!proofStage.value || proofStage.value.status !== "pending") return false;
  if (proofStage.value.assignee_id) return false;
  if (!auth.isProofreader) return false;
  if (transStage.value?.assignee_id === auth.user?.id) return false;
  return true;
});

const canClaimTiming = computed(() => {
  if (!timingStage.value || timingStage.value.status !== "pending") return false;
  if (timingStage.value.assignee_id) return false;
  if (!auth.isTimeliner) return false;
  return true;
});

const canClaimTimingProof = computed(() => {
  if (!timingProofStage.value || timingProofStage.value.status !== "pending") return false;
  if (timingProofStage.value.assignee_id) return false;
  if (!auth.isTimelineProofreader) return false;
  if (timingStage.value?.assignee_id === auth.user?.id) return false;
  return true;
});

function isAssignee(s: TaskStage): boolean {
  return s?.assignee_id === auth.user?.id;
}

const transferTitle = computed(() => {
  const st = task.value?.stages.find(s => s.stage_type === transferStageType.value);
  return canManageStage(st) ? `指派 - ${STAGE_LABELS[transferStageType.value] || ""}` : `转交 - ${STAGE_LABELS[transferStageType.value] || ""}`;
});

const transferableIds = computed(() => {
  const ids = new Set<string>();
  const st = transferStageType.value;
  if (!users.value.length) return ids;
  if (st === "translation") {
    users.value.filter(u => u.is_translator).forEach(u => ids.add(u.id));
  } else if (st === "proofreading") {
    users.value.filter(u => u.is_proofreader).forEach(u => ids.add(u.id));
    const ts = transStage.value;
    if (ts?.assignee_id) ids.delete(ts.assignee_id);
  } else if (st === "timing") {
    users.value.filter(u => u.is_timeliner).forEach(u => ids.add(u.id));
  } else if (st === "timing_proofreading") {
    users.value.filter(u => u.is_timeline_proofreader).forEach(u => ids.add(u.id));
    const ts = timingStage.value;
    if (ts?.assignee_id) ids.delete(ts.assignee_id);
  }
  return ids;
});

function userDisableReason(u: User): string {
  const st = transferStageType.value;
  if (st === "translation") return "非翻译者";
  if (st === "proofreading") {
    if (!u.is_proofreader) return "非校对者";
    if (transStage.value?.assignee_id === u.id) return "翻译与校对不可为同一人";
  }
  if (st === "timing") return "非时轴者";
  if (st === "timing_proofreading") {
    if (!u.is_timeline_proofreader) return "非轴校者";
    if (timingStage.value?.assignee_id === u.id) return "时轴与轴校不可为同一人";
  }
  return "不可指派";
}

const ROLE_KEYWORDS: Record<string, string[]> = {
  "管理": ["管理", "admin"],
  "翻译": ["翻译", "translator"],
  "校对": ["校对", "proofreader"],
  "时轴": ["时轴", "timeliner"],
  "轴校": ["轴校", "timeline"],
};

const filteredTransferUsers = computed(() => {
  if (!users.value.length) return [];
  const q = searchQuery.value.trim().toLowerCase();
  let list = users.value;
  if (q) {
    const roleFilters = Object.entries(ROLE_KEYWORDS).filter(([, kw]) => kw.some(k => q.includes(k)));
    if (roleFilters.length) {
      list = list.filter(u =>
        roleFilters.some(([label]) => {
          if (label === "管理") return u.is_admin;
          if (label === "翻译") return u.is_translator;
          if (label === "校对") return u.is_proofreader;
          if (label === "时轴") return u.is_timeliner;
          if (label === "轴校") return u.is_timeline_proofreader;
          return false;
        })
      );
    } else {
      list = list.filter(u =>
        u.username.toLowerCase().includes(q) ||
        (u.nickname && u.nickname.toLowerCase().includes(q)) ||
        u.id.toLowerCase().includes(q)
      );
    }
  }
  return list;
});

function statusType(s: string): any {
  const m: Record<string, any> = { pending: "default", translating: "info", proofreading: "warning", consensus: "warning", timing: "info", timing_proofreading: "warning", completed: "success" };
  return m[s] || "default";
}

function stageStatusType(s: string): any {
  const m: Record<string, any> = { pending: "default", in_progress: "info", completed: "success", skipped: "default" };
  return m[s] || "default";
}

function stepStatus(s: string): "process" | "finish" | "wait" {
  const m: Record<string, "process" | "finish" | "wait"> = { pending: "wait", in_progress: "process", completed: "finish", skipped: "wait" };
  return m[s] || "wait";
}

function goToWork() {
  router.push(`/tasks/${task.value!.id}/work`);
}

async function claimStage(st: string) {
  try {
    await tasksApi.claimStage(task.value!.id, st);
    await fetchTask();
  }
  catch (e: any) { message.error(e.response?.data?.detail || "认领失败"); }
}

async function unclaimStage(st: string) {
  try {
    await tasksApi.unclaimStage(task.value!.id, st);
    await fetchTask();
  }
  catch (e: any) { message.error(e.response?.data?.detail || "放弃失败"); }
}

async function handlePublish() {
  try {
    await tasksApi.submitStage(task.value!.id, "publishing");
    await fetchTask();
    message.success("发布成功");
  }
  catch (e: any) { message.error(e.response?.data?.detail || "发布失败"); }
}

async function handleDelete() {
  await tasksApi.delete(task.value!.id);
  router.push("/tasks");
}

async function openTransfer(st: string) {
  transferStageType.value = st;
  searchQuery.value = "";
  if (!users.value.length) {
    try { users.value = await usersApi.list(); }
    catch { message.error("获取用户列表失败"); return; }
  }
  showTransfer.value = true;
}

async function doAssign(userId: string) {
  const stage = task.value?.stages.find(s => s.stage_type === transferStageType.value);
  const apiCall = (!!stage && isAssignee(stage)) && !canManageStage(stage)
    ? tasksApi.transferStage(task.value!.id, transferStageType.value, userId)
    : tasksApi.assignStage(task.value!.id, transferStageType.value, userId);
  try {
    await apiCall;
    await fetchTask();
    showTransfer.value = false;
    message.success(canManageStage(stage!) ? "指派成功" : "转交成功");
  } catch (e: any) {
    message.error(e.response?.data?.detail || "操作失败");
  }
}

async function fetchTask() {
  try { task.value = await tasksApi.get(route.params.id as string); }
  catch (e) { console.error(e); }
}

onMounted(fetchTask);

const dialog = useDialog();
useTaskSocket(route.params.id as string, () => {
  dialog.warning({
    title: "任务已删除",
    content: "该任务已被创建者或管理员删除，即将返回首页。",
    positiveText: "确定",
    onPositiveClick: () => router.push("/"),
    onClose: () => router.push("/"),
    closable: false,
  });
});
</script>
