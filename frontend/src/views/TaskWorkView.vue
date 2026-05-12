<template>
  <NSpin :show="loading">
    <div v-if="task" class="relative" style="--w:99vw;width: var(--w); margin-left: calc(var(--w) / -2 + 50%)">
      <NScrollbar ref="scrollbarRef" @scroll="onScroll" class="w-full"
        style="height: calc(100vh - 48px - 56px - 40px)">
        <div class="max-w-[1400px] mx-auto px-4 space-y-3 py-[40vh]">
          <div v-for="(seg, idx) in segments" :key="seg.id" :ref="el => { if (el) segRefs[seg.id] = el as HTMLElement }"
            :class="[
              'flex gap-0 bg-white rounded-lg shadow-sm overflow-visible transition-all duration-300 origin-center',
              focusEnabled && focusedSegId === seg.id
                ? 'ring-2 ring-blue-400 shadow-xl scale-110 my-2 z-10'
                : '',
              focusEnabled && focusedSegId && focusedSegId !== seg.id
                ? 'opacity-20 blur-[0.5px]'
                : '',
            ]" @click.stop="onSegmentClick(seg.id)">
            <!-- Left: source + previous outputs -->
            <div class="flex-1 min-w-0 flex flex-col gap-2 p-3">
              <!-- Script mode: character panel for dialogs -->
              <template v-if="task.task_type === 'script' && seg.event_type === 'dialog'">
                <div>
                  <div class="text-[11px] font-semibold text-gray-400 uppercase mb-1">角色</div>
                  <div class="flex items-center gap-2">
                    <span class="text-sm font-medium text-gray-700 min-w-[60px]">{{ seg.character_original }}</span>
                    <span class="text-gray-300 text-xs">→</span>
                    <NInput
                      v-if="canEdit && stage === 'translation'"
                      v-model:value="characterValues[seg.id]"
                      size="small"
                      placeholder="译名"
                      class="flex-1"
                      @update:value="(v: string) => syncCharacterName(seg.id, v)"
                      @focus="onSegmentFocus(seg.id)"
                      @keydown.tab.prevent="focusNext(idx)"
                    />
                    <span v-else class="text-sm text-blue-600">{{ seg.character_translated || seg.character_original }}</span>
                  </div>
                </div>
              </template>
              <template v-if="task.task_type === 'script' && seg.event_type !== 'dialog'">
                <div>
                  <NTag :bordered="false" size="tiny" :type="seg.event_type === 'banner' ? 'warning' : 'default'">
                    {{ seg.event_type === 'banner' ? '场景' : '标记' }}
                  </NTag>
                </div>
              </template>
              <div>
                <div class="text-[11px] font-semibold text-gray-400 uppercase mb-1">#{{ idx + 1 }} 原文</div>
                <div
                  class="text-sm whitespace-pre-wrap break-all border border-gray-100 rounded p-2 bg-gray-50 min-h-[36px]">
                  {{ seg.source_text }}</div>
              </div>
              <template v-if="stage !== 'translation'">
                <div>
                  <div class="text-[11px] font-semibold text-gray-400 uppercase mb-1">翻译稿</div>
                  <div
                    class="text-sm whitespace-pre-wrap break-all border border-gray-100 rounded p-2 bg-gray-50 min-h-[36px]">
                    {{ seg.translated_text }}</div>
                </div>
              </template>
              <template v-if="stage === 'consensus'">
                <div>
                  <div class="text-[11px] font-semibold text-gray-400 uppercase mb-1">校对稿</div>
                  <div
                    class="text-sm whitespace-pre-wrap break-all border border-gray-100 rounded p-2 bg-gray-50 min-h-[36px]">
                    {{ seg.proofread_text }}</div>
                </div>
              </template>
            </div>

            <div class="w-px bg-gray-200 flex-shrink-0"></div>

            <!-- Center: input -->
            <div class="flex-1 min-w-0 flex flex-col p-3">
              <div class="text-[11px] font-semibold text-gray-400 uppercase mb-1">{{ stageLabel }}</div>
              <template v-if="stage === 'timing' || stage === 'timing_proofreading'">
                <div class="text-sm text-gray-500 border border-gray-100 rounded p-3 bg-gray-50 min-h-[80px] flex items-center justify-center">
                  时轴/轴校工作区 — 上传与编辑字幕文件
                </div>
              </template>
              <template v-else>
                <NInput v-model:value="values[seg.id]" type="textarea" :rows="stage === 'translation' ? 3 : 4"
                  :autosize="stage === 'translation' ? { minRows: 3 } : { minRows: 4 }" :disabled="!canEdit"
                  :placeholder="canEdit ? '输入内容...' : ''" @keydown.tab.prevent="focusNext(idx)"
                  @input="scheduleSave(seg.id)" @focus="onSegmentFocus(seg.id)" class="flex-1" />
                <span v-if="canEdit && savedStatus[seg.id]" class="text-xs text-green-500 mt-1">已保存</span>
                <span v-else-if="canEdit && savingStatus[seg.id]" class="text-xs text-orange-400 mt-1">保存中...</span>
              </template>
            </div>

            <div class="w-px bg-gray-200 flex-shrink-0"></div>

            <!-- Comments hidden when focus mode toggle is ON -->
            <template v-if="!focusEnabled">
              <div
                class="w-6 flex-shrink-0 cursor-pointer hover:bg-blue-50 transition-colors relative flex items-center justify-center"
                @click.stop="toggleAllComments" :title="allExpanded ? '收起全部评论' : '展开全部评论'">
                <span class="text-xs text-gray-400">{{ allExpanded ? '◀' : '▶' }}</span>
              </div>

              <!-- Right: comments -->
              <div v-if="expandedComments[seg.id]" class="w-[240px] flex-shrink-0 flex flex-col p-3 bg-gray-50/50"
                @click.stop>
                <div class="text-[11px] font-semibold text-gray-400 uppercase mb-2">
                  评论 ({{ seg.comments.length }})
                </div>
                <div class="flex-1 overflow-y-auto max-h-[220px] space-y-1 min-h-[60px]">
                  <div v-if="seg.comments.length === 0" class="text-xs text-gray-300 text-center py-4">暂无评论</div>
                  <div v-for="c in seg.comments" :key="c.id"
                    class="text-xs py-1.5 px-1 border-b border-gray-100 last:border-0">
                    <div class="flex justify-between items-start">
                      <strong class="text-gray-500">{{ c.user?.username }}</strong>
                      <NButton v-if="c.user_id === auth.user?.id" size="tiny" quaternary type="error"
                        class="!text-[10px] !p-0 !h-4" @click="deleteComment(seg.id, c.id)">×</NButton>
                    </div>
                    <div class="whitespace-pre-wrap break-all mt-0.5">{{ c.content }}</div>
                  </div>
                </div>
                <div class="flex gap-1 mt-2">
                  <NInput v-model:value="commentInputs[seg.id]" size="small" placeholder="评论..."
                    @keyup.enter="addComment(seg.id)" />
                  <NButton size="small" @click="addComment(seg.id)">
                    <template #icon><NIcon size="16"><SendOutline /></NIcon></template>发送
                  </NButton>
                </div>
              </div>

              <div v-else class="flex-shrink-0 flex items-center justify-center px-3 bg-gray-50/50 min-w-[50px]"
                @click.stop>
                <div class="text-[11px] text-gray-400 cursor-pointer hover:text-blue-500 text-center leading-tight"
                  @click="toggleAllComments">
                  评论<br>{{ seg.comments.length }}
                </div>
              </div>
            </template>
          </div>
        </div>
      </NScrollbar>

      <!-- Fixed bottom bar -->
      <div
        class="fixed bottom-0 left-0 right-0 h-12 bg-white border-t border-gray-200 flex items-center justify-between px-4 shadow z-50">
        <div class="flex items-center gap-3">
          <span class="text-sm font-semibold text-gray-700 max-w-[280px] truncate">{{ task.title }}</span>
          <NTag :type="stageTagType" size="small" :bordered="false">{{ stageLabel }}中</NTag>
        </div>
        <div class="flex gap-2 items-center">
          <NButton v-if="task.task_type === 'script' && canEdit" size="tiny" quaternary @click="handleExportTranslation">
            <template #icon><NIcon size="16"><DownloadOutline /></NIcon></template>导出
          </NButton>
          <NButton v-if="task.task_type === 'script' && canEdit" size="tiny" quaternary @click="handleImportTranslation">
            <template #icon><NIcon size="16"><CloudUploadOutline /></NIcon></template>导入
          </NButton>
          <NButton v-if="canEdit" size="tiny" :type="focusEnabled ? 'primary' : 'default'" @click="toggleFocusMode">
            <template #icon><NIcon size="16"><component :is="focusEnabled ? EyeOutline : EyeOffOutline" /></NIcon></template>
            {{ focusEnabled ? '聚焦 on' : '聚焦' }}
          </NButton>
          <NButton v-if="canEdit" size="tiny" type="success" :loading="submitting" @click="handleSubmit">
            <template #icon><NIcon size="16"><CheckmarkCircleOutline /></NIcon></template>提交{{ stageLabel }}
          </NButton>
          <NTag v-if="!canEdit && task.status !== 'completed'" size="small" type="default" :bordered="false">只读模式</NTag>
        </div>
      </div>
    </div>
  </NSpin>
</template>

<script setup lang="ts">
import { ref, reactive, computed, onMounted, onBeforeUnmount, nextTick } from "vue";
import { useRoute, useRouter } from "vue-router";
import { useAuthStore } from "@/stores/auth";
import { tasksApi } from "@/api/tasks";
import type { Task, TaskSegment } from "@/types";
import { STAGE_LABELS } from "@/types";
import { EyeOutline, EyeOffOutline, CheckmarkCircleOutline, SendOutline, DownloadOutline, CloudUploadOutline } from "@vicons/ionicons5";
import { useTaskSocket } from "@/composables/useTaskSocket";


type WorkStage = "translation" | "proofreading" | "consensus" | "timing" | "timing_proofreading";

const route = useRoute();
const router = useRouter();
const auth = useAuthStore();
const message = useMessage();

const task = ref<Task | null>(null);
const segments = ref<TaskSegment[]>([]);
const loading = ref(true);
const submitting = ref(false);

const values = reactive<Record<string, string>>({});
const characterValues = reactive<Record<string, string>>({});
const savedStatus = reactive<Record<string, boolean>>({});
const savingStatus = reactive<Record<string, boolean>>({});
const commentInputs = reactive<Record<string, string>>({});
const expandedComments = reactive<Record<string, boolean>>({});
const segRefs = reactive<Record<string, HTMLElement>>({});
const saveTimers: Record<string, number> = {};
const scrollbarRef = ref<any>(null);

// Focus mode
const focusedSegId = ref<string | null>(null);
const focusEnabled = ref(true);
let scrollTicking = false;
let programmaticScrolling = false;
let scrollEndTimer: number | null = null;
let lastScrollTop = 0;

const stage = computed<WorkStage>(() => {
  if (!task.value) return "translation";
  const s = task.value.status;
  if (s === "translating") return "translation";
  if (s === "proofreading") return "proofreading";
  if (s === "consensus") return "consensus";
  if (s === "timing") return "timing";
  if (s === "timing_proofreading") return "timing_proofreading";
  return "translation";
});

const stageLabel = computed(() => STAGE_LABELS[stage.value] || stage.value);
const stageTagType = computed<"info" | "warning">(() => {
  if (stage.value === "translation") return "info";
  if (stage.value === "timing" || stage.value === "timing_proofreading") return "info";
  return "warning";
});

const canEdit = computed(() => {
  if (!task.value || !auth.user) return false;
  const s = task.value.stages.find((s) => s.stage_type === stage.value);
  return s?.assignee_id === auth.user.id && s?.status === "in_progress";
});

const allExpanded = computed(() =>
  segments.value.length > 0 && segments.value.every((s) => expandedComments[s.id])
);

function toggleAllComments() {
  const expand = !allExpanded.value;
  segments.value.forEach((s) => { expandedComments[s.id] = expand; });
}

function handleKeydown(e: KeyboardEvent) {
  if (e.key === "Escape" && focusEnabled.value) {
    focusedSegId.value = null;
  }
}

function getScrollViewport(): HTMLElement | null {
  // const root = scrollbarRef.value?.$el as HTMLElement | undefined;
  // if (!root) return null;
  return document.querySelector(".n-scrollbar-container") as HTMLElement | null;
}

function findCenterSegment(): string | null {
  const container = getScrollViewport();
  if (!container) return null;
  const viewportRect = container.getBoundingClientRect();
  const viewportCenter = viewportRect.top + viewportRect.height / 2;

  let closestSegId: string | null = null;
  let closestDist = Infinity;

  for (const segId of Object.keys(segRefs)) {
    const el = segRefs[segId];
    if (!el) continue;
    const rect = el.getBoundingClientRect();
    const center = rect.top + rect.height / 2;
    const dist = Math.abs(center - viewportCenter);
    if (dist < closestDist) {
      closestDist = dist;
      closestSegId = segId;
    }
  }

  return closestSegId;
}

function onScroll() {
  if (scrollEndTimer) clearTimeout(scrollEndTimer);
  scrollEndTimer = window.setTimeout(() => {
    programmaticScrolling = false;
    scrollEndTimer = null;
  }, 300);

  if (!programmaticScrolling) {
    lastUserScrollTime = Date.now();
    const container = getScrollViewport();
    if (container) lastScrollTop = container.scrollTop;
  }

  if (!focusEnabled.value) return;
  if (programmaticScrolling) return;

  if (scrollTicking) return;
  scrollTicking = true;
  requestAnimationFrame(() => {
    const segId = findCenterSegment();
    if (segId && segId !== focusedSegId.value) {
      focusedSegId.value = segId;
    }
    scrollTicking = false;
  });
}

let scrollDefer: number | null = null;
let progResetTimer: number | null = null;

function scrollToSegment(segId: string) {
  if (scrollDefer) clearTimeout(scrollDefer);
  scrollDefer = window.setTimeout(() => {
    if (focusedSegId.value !== segId) return;
    programmaticScrolling = true;
    if (progResetTimer) clearTimeout(progResetTimer);
    progResetTimer = window.setTimeout(() => {
      programmaticScrolling = false;
      progResetTimer = null;
    }, 600);
    const el = segRefs[segId];
    if (el) {
      el.scrollIntoView({ behavior: "smooth", block: "center" });
    }
  }, 80);
}

function onSegmentFocus(segId: string) {
  if (!canEdit.value || !focusEnabled.value) return;
  focusedSegId.value = segId;
  scrollToSegment(segId);
}

function onSegmentClick(segId: string) {
  if (!canEdit.value || !focusEnabled.value) return;
  focusedSegId.value = segId;
  scrollToSegment(segId);
}

let savedFocusSegId: string | null = null;

function toggleFocusMode() {
  focusEnabled.value = !focusEnabled.value;
  if (focusEnabled.value) {
    // Restore previous focus, or find center segment
    if (savedFocusSegId) {
      const segId = findCenterSegment();
      if (segId) {
        requestAnimationFrame(() => {
          focusedSegId.value = segId;
          scrollToSegment(segId);
        })
      }
    } else {
      focusedSegId.value = null;
    }
    savedFocusSegId = null;
  } else {
    savedFocusSegId = focusedSegId.value;
    focusedSegId.value = null;
  }
}

function focusNext(_idx: number) {
  const el = document.activeElement as HTMLElement | null;
  if (!el) return;
  const focusables = Array.from(
    document.querySelectorAll<HTMLElement>(
      'textarea, input[type="text"]:not([readonly])'
    )
  );
  for (let i = 0; i < focusables.length; i++) {
    if (focusables[i] === el) {
      const next = focusables[i + 1];
      if (next) {
        next.focus();
        const segId = Object.keys(segRefs).find(
          (k) => segRefs[k].contains(next)
        );
        if (segId) onSegmentFocus(segId);
      }
      break;
    }
  }
}

function syncCharacterName(sourceSegId: string, newValue: string) {
  const sourceSeg = segments.value.find(s => s.id === sourceSegId);
  if (!sourceSeg?.character_original) return;
  const targetName = sourceSeg.character_original;
  const affectedIds: string[] = [];
  for (const seg of segments.value) {
    if (seg.event_type === "dialog" && seg.character_original === targetName) {
      characterValues[seg.id] = newValue;
      seg.character_translated = newValue || null;
      affectedIds.push(seg.id);
    }
  }
  for (const sid of affectedIds) {
    scheduleSave(sid);
  }
}

function scheduleSave(segId: string) {
  if (!canEdit.value) return;
  savedStatus[segId] = false;
  if (saveTimers[segId]) clearTimeout(saveTimers[segId]);
  saveTimers[segId] = window.setTimeout(() => doSave(segId), 600);
}

async function doSave(segId: string) {
  savingStatus[segId] = true;
  try {
    if (stage.value === "translation") {
      const seg = segments.value.find(s => s.id === segId);
      const isScriptDialog = task.value?.task_type === "script" && seg?.event_type === "dialog";
      const charTranslated = isScriptDialog ? (characterValues[segId] || undefined) : undefined;
      await tasksApi.saveTranslation(task.value!.id, segId, values[segId] || "", charTranslated);
    }
    else if (stage.value === "proofreading")
      await tasksApi.saveProofread(task.value!.id, segId, values[segId] || "");
    else if (stage.value === "consensus")
      await tasksApi.saveConsensus(task.value!.id, segId, values[segId] || "");
    // timing stages don't save per-segment text
    else
      return;
    savedStatus[segId] = true;
  } catch (e) { console.error(e); }
  finally { savingStatus[segId] = false; }
}

async function addComment(segId: string) {
  const content = commentInputs[segId]?.trim();
  if (!content) return;
  try {
    await tasksApi.addSegmentComment(task.value!.id, segId, content);
    commentInputs[segId] = "";
    segments.value = await tasksApi.getSegments(route.params.id as string);
  } catch (e) { console.error(e); }
}

async function deleteComment(segId: string, commentId: string) {
  try {
    await tasksApi.deleteSegmentComment(task.value!.id, segId, commentId);
    segments.value = await tasksApi.getSegments(route.params.id as string);
  } catch (e) { console.error(e); }
}

async function handleSubmit() {
  // For timing stages, skip segment saving (no per-segment text)
  if (stage.value === "timing" || stage.value === "timing_proofreading") {
    submitting.value = true;
    try {
      await tasksApi.submitStage(task.value!.id, stage.value);
      router.push(`/tasks/${task.value!.id}`);
    } catch (e: any) { message.error(e.response?.data?.detail || "提交失败"); }
    finally { submitting.value = false; }
    return;
  }

  const promises = segments.value.map((s) => {
    if (values[s.id] !== undefined && !savedStatus[s.id]) return doSave(s.id);
    return Promise.resolve();
  });
  await Promise.all(promises);
  submitting.value = true;
  try {
    await tasksApi.submitStage(task.value!.id, stage.value);
    router.push(`/tasks/${task.value!.id}`);
  } catch (e: any) { message.error(e.response?.data?.detail || "提交失败"); }
  finally { submitting.value = false; }
}

function pickInitial(seg: TaskSegment): string {
  if (stage.value === "translation") {
    if (task.value?.task_type === "script" && seg.event_type === "dialog") {
      characterValues[seg.id] = seg.character_translated || "";
    }
    return seg.translated_text || "";
  }
  if (stage.value === "proofreading") return seg.proofread_text || seg.translated_text || "";
  if (stage.value === "consensus") return seg.consensus_text || seg.proofread_text || "";
  return "";
}

async function handleExportTranslation() {
  try {
    const { text } = await tasksApi.exportTranslation(task.value!.id);
    const blob = new Blob([text], { type: "text/plain;charset=utf-8" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = `${task.value!.title}_translation.txt`;
    a.click();
    URL.revokeObjectURL(a.href);
    message.success("导出成功");
  } catch (e: any) { message.error(e.response?.data?.detail || "导出失败"); }
}

function handleImportTranslation() {
  const input = document.createElement("input");
  input.type = "file";
  input.accept = ".txt";
  input.onchange = async () => {
    const file = input.files?.[0];
    if (!file) return;
    const text = await file.text();
    try {
      const res = await tasksApi.importTranslation(task.value!.id, text);
      message.success(`导入成功，更新 ${res.imported} 条`);
      await fetchTask();
    } catch (e: any) { message.error(e.response?.data?.detail || "导入失败"); }
  };
  input.click();
}

async function fetchTask() {
  loading.value = true;
  try {
    task.value = await tasksApi.get(route.params.id as string);
    if (task.value.status === "pending") {
      router.replace(`/tasks/${task.value.id}`);
      return;
    }
    // completed — only redirect if NO timing-related stage is in progress
    if (task.value.status === "completed") {
      const activeTimingStage = task.value.stages.find(
        (s) => (s.stage_type === "timing" || s.stage_type === "timing_proofreading") && s.status === "in_progress"
      );
      if (!activeTimingStage) {
        router.replace(`/tasks/${task.value.id}`);
        return;
      }
    }
    segments.value = task.value.segments;
    for (const seg of segments.value) {
      values[seg.id] = pickInitial(seg);
      savedStatus[seg.id] = !!values[seg.id];
      commentInputs[seg.id] = "";
      if (!(seg.id in expandedComments)) expandedComments[seg.id] = true;
    }
    focusEnabled.value = canEdit.value;
    nextTick(() => {
      setupScrollListener();
      if (focusEnabled.value) {
        focusedSegId.value = findCenterSegment();
      }
    });
  } catch (e) { console.error(e); }
  finally { loading.value = false; }
}

onMounted(() => {
  document.addEventListener("keydown", handleKeydown);
  fetchTask();
});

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
}, async () => {
  try {
    segments.value = await tasksApi.getSegments(route.params.id as string);
  } catch { /* ignore */ }
});

onBeforeUnmount(() => {
  document.removeEventListener("keydown", handleKeydown);
  document.removeEventListener("click", onDocumentClick);
});


let lastUserScrollTime = 0;

function onDocumentClick(e: MouseEvent) {
  if (!canEdit.value || !focusEnabled.value || !focusedSegId.value) return;
  if (Date.now() - lastUserScrollTime < 200) return;
  const target = e.target as Node;
  for (const segId of Object.keys(segRefs)) {
    if (segRefs[segId]?.contains(target)) return;
  }
  focusedSegId.value = null;
}

function setupScrollListener() {
  document.addEventListener("click", onDocumentClick);
}
</script>
