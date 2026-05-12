<template>
  <div>
    <h1 class="text-[22px] font-bold mb-5">创建任务</h1>

    <NCard :bordered="false">
      <NForm ref="formRef" :model="form" label-placement="top">
        <NFormItem label="任务标题" required>
          <NInput v-model:value="form.title" placeholder="请输入任务标题" />
        </NFormItem>
        <NFormItem label="任务描述">
          <NInput v-model:value="form.description" type="textarea" :rows="3" placeholder="可选描述" />
        </NFormItem>

        <NFormItem label="任务类型">
          <NRadioGroup v-model:value="form.task_type" name="task_type">
            <NSpace>
              <NRadio value="generic">通用翻译</NRadio>
              <NRadio value="script">剧本翻译</NRadio>
            </NSpace>
          </NRadioGroup>
          <p class="text-xs text-gray-400 mt-1">
            {{ form.task_type === "script" ? "导入 Project Sekai GameScript JSON，支持角色名/正文分离翻译" : "通用逐行翻译，每行一个翻译单元" }}
          </p>
        </NFormItem>

        <template v-if="form.task_type === 'generic'">
          <NFormItem label="上传源文件 (.txt / .md)">
            <div class="flex items-center gap-3">
              <input type="file" accept=".txt,.md" class="text-sm" @change="handleFileUpload" />
              <span class="text-xs text-gray-400 flex items-center gap-1">
                <NIcon size="14"><CloudUploadOutline /></NIcon>
                也可直接拖放 .txt / .md 文件到此页面任意区域
              </span>
            </div>
          </NFormItem>
          <NFormItem v-if="rawText">
            <template #label>
              翻译内容预览编辑 <span class="text-gray-400 font-normal">— 行数: {{ lineCount }}</span>
            </template>
            <NInput v-model:value="rawText" type="textarea" :rows="14" placeholder="每行对应一个翻译单元&#10;可在此编辑调整内容" />
          </NFormItem>
        </template>

        <template v-else>
          <NFormItem label="上传剧本文件 (.json)">
            <div class="flex items-center gap-3">
              <input ref="scriptFileInput" type="file" accept=".json" class="text-sm" @change="handleScriptFileUpload" />
              <span class="text-xs text-gray-400 flex items-center gap-1">
                <NIcon size="14"><CloudUploadOutline /></NIcon>
                也可直接拖放 .json 文件到此页面任意区域
              </span>
            </div>
          </NFormItem>
          <NFormItem v-if="scriptFileName">
            <template #label>
              已加载剧本 <NTag size="small" type="success" :bordered="false">{{ scriptFileName }}</NTag>
              <span class="text-gray-400 font-normal ml-1">— 段数: {{ scriptSegmentCount }}</span>
            </template>
          </NFormItem>
        </template>

        <!-- Phase cards -->
        <NFormItem label="任务环节">
          <NFlex :wrap="true" style="width: 100%;" justify="space-between">
            <!-- 1. 翻译 (mandatory) -->
            <NCard class="flex-1 min-w-[140px] ring-2 ring-indigo-400 shadow-md" size="small">
              <div class="flex items-center gap-2 mb-1">
                <NCheckbox :checked="true" :disabled="true" />
                <span class="font-medium text-sm">翻译</span>
                <NTag size="tiny" :bordered="false" type="info">必选</NTag>
              </div>
              <p class="text-xs text-gray-400 mb-2">逐句翻译为译文</p>
              <div class="text-xs cursor-pointer flex items-center gap-1" @click="openAssignModal('translator')">
                <NIcon size="14">
                  <PersonOutline />
                </NIcon>
                <span :class="form.translator_id ? 'text-blue-500' : 'text-gray-400'">
                  {{ getUserLabel(form.translator_id) || "指派译者" }}
                </span>
              </div>
            </NCard>

            <!-- 2. 校对 -->
            <NCard
              :class="['transition-all flex-1 min-w-[140px]', form.enable_proofreading ? 'ring-2 ring-blue-400 shadow-md' : 'opacity-60']"
              size="small">
              <div class="flex items-center gap-2 mb-1">
                <NCheckbox :checked="form.enable_proofreading"
                  @click.stop="form.enable_proofreading = !form.enable_proofreading" />
                <span class="font-medium text-sm">校对</span>
              </div>
              <p class="text-xs text-gray-400 mb-2">审阅译文质量</p>
              <div v-if="form.enable_proofreading" class="text-xs cursor-pointer flex items-center gap-1"
                @click="openAssignModal('proofreader')">
                <NIcon size="14">
                  <PersonOutline />
                </NIcon>
                <span :class="form.proofreader_id ? 'text-blue-500' : 'text-gray-400'">
                  {{ getUserLabel(form.proofreader_id) || "指派校对者" }}
                </span>
              </div>
            </NCard>

            <!-- 3. 合意 -->
            <NCard
              :class="['transition-all flex-1 min-w-[140px]', form.enable_consensus ? 'ring-2 ring-green-400 shadow-md' : 'opacity-60']"
              size="small">
              <div class="flex items-center gap-2 mb-1">
                <NCheckbox :checked="form.enable_consensus" :disabled="!form.enable_proofreading"
                  @click.stop="form.enable_proofreading && (form.enable_consensus = !form.enable_consensus)" />
                <span class="font-medium text-sm">合意</span>
              </div>
              <p class="text-xs text-gray-400 mb-2">翻译者确认终稿</p>
              <div class="text-xs text-gray-300 italic">由翻译者承担</div>
            </NCard>

            <!-- 4. 时轴 -->
            <NCard
              :class="['transition-all flex-1 min-w-[140px]', form.enable_timing ? 'ring-2 ring-orange-400 shadow-md' : 'opacity-60']"
              size="small">
              <div class="flex items-center gap-2 mb-1">
                <NCheckbox :checked="form.enable_timing" @click.stop="form.enable_timing = !form.enable_timing" />
                <span class="font-medium text-sm">时轴</span>
              </div>
              <p class="text-xs text-gray-400 mb-2">添加字幕时轴</p>
              <div v-if="form.enable_timing" class="text-xs cursor-pointer flex items-center gap-1"
                @click="openAssignModal('timeliner')">
                <NIcon size="14">
                  <PersonOutline />
                </NIcon>
                <span :class="form.timeliner_id ? 'text-blue-500' : 'text-gray-400'">
                  {{ getUserLabel(form.timeliner_id) || "指派时轴者" }}
                </span>
              </div>
            </NCard>

            <!-- 5. 轴校 -->
            <NCard
              :class="['transition-all flex-1 min-w-[140px]', form.enable_timing_proofreading ? 'ring-2 ring-amber-400 shadow-md' : 'opacity-60']"
              size="small">
              <div class="flex items-center gap-2 mb-1">
                <NCheckbox :checked="form.enable_timing_proofreading" :disabled="!form.enable_timing"
                  @click.stop="form.enable_timing && (form.enable_timing_proofreading = !form.enable_timing_proofreading)" />
                <span class="font-medium text-sm">轴校</span>
              </div>
              <p class="text-xs text-gray-400 mb-2">校对时轴准确性</p>
              <div v-if="form.enable_timing_proofreading" class="text-xs cursor-pointer flex items-center gap-1"
                @click="openAssignModal('timeline_proofreader')">
                <NIcon size="14">
                  <PersonOutline />
                </NIcon>
                <span :class="form.timeline_proofreader_id ? 'text-blue-500' : 'text-gray-400'">
                  {{ getUserLabel(form.timeline_proofreader_id) || "指派轴校者" }}
                </span>
              </div>
            </NCard>

            <!-- 6. 发布 -->
            <NCard
              :class="['transition-all flex-1 min-w-[140px]', form.enable_publishing ? 'ring-2 ring-teal-400 shadow-md' : 'opacity-60']"
              size="small">
              <div class="flex items-center gap-2 mb-1">
                <NCheckbox :checked="form.enable_publishing"
                  @click.stop="form.enable_publishing = !form.enable_publishing" />
                <span class="font-medium text-sm">发布</span>
              </div>
              <p class="text-xs text-gray-400 mb-2">输出最终成品</p>
              <div class="text-xs text-gray-300 italic">由创建者确认</div>
            </NCard>
          </NFlex>
        </NFormItem>

        <NButton type="primary" :loading="loading"
          :disabled="form.task_type === 'script' ? !scriptJson : !rawText.trim()"
          @click="handleCreate">
          <template #icon>
            <NIcon size="18">
              <AddOutline />
            </NIcon>
          </template>
          {{ loading ? "创建中..." : "创建任务" }}
        </NButton>
      </NForm>
    </NCard>

    <!-- Assignee select modal -->
    <NModal v-model:show="showAssignModal" title="选择负责人">
      <NCard style="width: 400px" :bordered="false" role="dialog" title="选择负责人">
        <template #header-extra>
          <NButton text @click="clearAssignee" type="warning" size="small" v-if="getAssigneeValue()">
            清除选择
          </NButton>
        </template>
        <NInput v-model:value="assignModalSearch" placeholder="搜索用户名或昵称..." clearable class="mb-3" />
        <div class="max-h-80 overflow-y-auto">
          <div v-for="user in filteredAssignCandidates" :key="user.id"
            class="flex items-center gap-2 px-3 py-2 rounded cursor-pointer hover:bg-gray-100 transition-colors"
            :class="{ 'bg-blue-50 ring-1 ring-blue-200': isSelected(user.id) }" @click="selectAssignee(user.id)">
            <NIcon size="16" :color="isSelected(user.id) ? '#3b82f6' : '#9ca3af'">
              <PersonOutline />
            </NIcon>
            <div>
              <div class="text-sm font-medium">{{ user.nickname || user.username }}</div>
              <div class="text-xs text-gray-400">@{{ user.username }}</div>
            </div>
            <div class="ml-auto flex gap-1">
              <NTag v-if="user.is_translator" size="tiny" :bordered="false" type="success">翻译</NTag>
              <NTag v-if="user.is_proofreader" size="tiny" :bordered="false" type="info">校对</NTag>
              <NTag v-if="user.is_timeliner" size="tiny" :bordered="false" type="warning">时轴</NTag>
              <NTag v-if="user.is_timeline_proofreader" size="tiny" :bordered="false" type="error">轴校</NTag>
            </div>
          </div>
          <div v-if="filteredAssignCandidates.length === 0" class="text-center text-gray-400 py-6 text-sm">
            没有符合条件的用户
          </div>
        </div>
      </NCard>
    </NModal>

    <!-- Drag overlay -->
    <div v-if="isDragging" class="fixed inset-0 z-[9999] flex items-center justify-center pointer-events-none">
      <div class="absolute inset-0 bg-black/60 backdrop-blur-sm" />
      <div class="relative z-10 bg-white rounded-2xl shadow-2xl px-16 py-14 text-center">
        <div class="text-6xl mb-4">📄</div>
        <div class="text-2xl font-bold text-gray-800">放下文件来创建任务</div>
        <div class="text-sm text-gray-400 mt-2">支持 .txt / .md 格式</div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, watch, onMounted, onUnmounted } from "vue";
import { useRouter, onBeforeRouteLeave } from "vue-router";
import { tasksApi } from "@/api/tasks";
import { usersApi } from "@/api/users";
import type { User } from "@/types";
import { AddOutline, CloudUploadOutline, PersonOutline } from "@vicons/ionicons5";

const router = useRouter();
const message = useMessage();
const dialog = useDialog();
const formRef = ref();
const loading = ref(false);
const rawText = ref("");

interface CreateForm {
  title: string;
  description: string;
  task_type: "generic" | "script";
  enable_proofreading: boolean;
  enable_consensus: boolean;
  enable_timing: boolean;
  enable_timing_proofreading: boolean;
  enable_publishing: boolean;
  translator_id: string | null;
  proofreader_id: string | null;
  timeliner_id: string | null;
  timeline_proofreader_id: string | null;
}

const form = ref<CreateForm>({
  title: "",
  description: "",
  task_type: "generic",
  enable_proofreading: true,
  enable_consensus: true,
  enable_timing: false,
  enable_timing_proofreading: false,
  enable_publishing: false,
  translator_id: null,
  proofreader_id: null,
  timeliner_id: null,
  timeline_proofreader_id: null,
});

const scriptJson = ref<string>("");
const scriptFileName = ref<string>("");
const scriptSegmentCount = computed(() => {
  if (!scriptJson.value) return 0;
  try {
    const obj = JSON.parse(scriptJson.value);
    const talkCount = (obj.talkData || []).length;
    const effectCount = ((obj.specialEffectData || []) as any[]).filter((e: any) => e.effectType === 8 || e.effectType === 18).length;
    return talkCount + effectCount;
  } catch { return 0; }
});

const lineCount = computed(() =>
  rawText.value
    .split("\n")
    .filter((l) => l.trim()).length,
);

const allUsers = ref<User[]>([]);

const translatorOptions = computed(() =>
  allUsers.value
    .filter((u) => u.is_translator)
    .map((u) => ({ label: `${u.nickname || u.username} (@${u.username})`, value: u.id })),
);

const proofreaderOptions = computed(() =>
  allUsers.value
    .filter((u) => u.is_proofreader)
    .map((u) => ({ label: `${u.nickname || u.username} (@${u.username})`, value: u.id })),
);

const timelinerOptions = computed(() =>
  allUsers.value
    .filter((u) => u.is_timeliner)
    .map((u) => ({ label: `${u.nickname || u.username} (@${u.username})`, value: u.id })),
);

const timelineProofreaderOptions = computed(() =>
  allUsers.value
    .filter((u) => u.is_timeline_proofreader)
    .map((u) => ({ label: `${u.nickname || u.username} (@${u.username})`, value: u.id })),
);

// ── Assignee modal ──────────────────────────────────────

type AssignRole = "translator" | "proofreader" | "timeliner" | "timeline_proofreader";

const showAssignModal = ref(false);
const assignModalRole = ref<AssignRole>("translator");
const assignModalSearch = ref("");

const ROLE_MAP: Record<AssignRole, { field: keyof CreateForm; roleFilter: (u: User) => boolean }> = {
  translator: { field: "translator_id", roleFilter: (u) => u.is_translator },
  proofreader: { field: "proofreader_id", roleFilter: (u) => u.is_proofreader },
  timeliner: { field: "timeliner_id", roleFilter: (u) => u.is_timeliner },
  timeline_proofreader: { field: "timeline_proofreader_id", roleFilter: (u) => u.is_timeline_proofreader },
};

function openAssignModal(role: AssignRole) {
  assignModalRole.value = role;
  assignModalSearch.value = "";
  showAssignModal.value = true;
}

const filteredAssignCandidates = computed(() => {
  const role = assignModalRole.value;
  const roleFilter = ROLE_MAP[role].roleFilter;
  const q = assignModalSearch.value.trim().toLowerCase();
  return allUsers.value.filter((u) => {
    if (!roleFilter(u)) return false;
    if (q) {
      return (u.username || "").toLowerCase().includes(q) ||
        (u.nickname || "").toLowerCase().includes(q);
    }
    return true;
  });
});

function selectAssignee(userId: string) {
  const field = ROLE_MAP[assignModalRole.value].field;
  (form.value as any)[field] = userId;
  showAssignModal.value = false;
}

function clearAssignee() {
  const currentId = getAssigneeValue();
  if (currentId) {
    const field = ROLE_MAP[assignModalRole.value].field;
    (form.value as any)[field] = null;
  }
}

function getAssigneeValue(): string | null {
  const field = ROLE_MAP[assignModalRole.value].field;
  return (form.value as any)[field] as string | null;
}

function isSelected(userId: string): boolean {
  return getAssigneeValue() === userId;
}

function getUserLabel(id: string | null): string {
  if (!id) return "";
  const u = allUsers.value.find((x) => x.id === id);
  return u ? (u.nickname || u.username) : "";
}

onMounted(async () => {
  try {
    allUsers.value = await usersApi.list();
  } catch {
    // silently fail — assignee pre-select is optional
  }
});

watch(() => form.value.enable_proofreading, (val) => {
  if (!val) {
    form.value.enable_consensus = false;
    form.value.proofreader_id = null;
  }
});

watch(() => form.value.enable_timing, (val) => {
  if (!val) {
    form.value.enable_timing_proofreading = false;
    form.value.timeliner_id = null;
    form.value.timeline_proofreader_id = null;
  }
});

watch(() => form.value.enable_timing_proofreading, (val) => {
  if (!val) {
    form.value.timeline_proofreader_id = null;
  }
});

// ── Drag & Drop ─────────────────────────────────────────

const isDragging = ref(false);
let dragCounter = 0;

function onDragEnter(e: DragEvent) {
  e.preventDefault();
  dragCounter++;
  isDragging.value = true;
}
function onDragOver(e: DragEvent) {
  e.preventDefault();
  isDragging.value = true;
}
function onDragLeave(_e: DragEvent) {
  dragCounter--;
  if (dragCounter <= 0) {
    dragCounter = 0;
    isDragging.value = false;
  }
}
function onDrop(e: DragEvent) {
  e.preventDefault();
  dragCounter = 0;
  isDragging.value = false;
  const file = e.dataTransfer?.files?.[0];
  if (!file) return;
  const name = file.name;
  const isJson = name.match(/\.json$/i);
  const isText = name.match(/\.(txt|md)$/i);
  if (!isJson && !isText) return;
  if (!form.value.title.trim()) {
    form.value.title = name.replace(/\.[^.]+$/, "");
  }
  const reader = new FileReader();
  reader.onload = () => {
    if (isJson) {
      form.value.task_type = "script";
      scriptFileName.value = name;
      scriptJson.value = reader.result as string;
    } else {
      form.value.task_type = "generic";
      rawText.value = reader.result as string;
    }
  };
  reader.readAsText(file, "UTF-8");
}

onMounted(() => {
  document.addEventListener("dragenter", onDragEnter);
  document.addEventListener("dragover", onDragOver);
  document.addEventListener("dragleave", onDragLeave);
  document.addEventListener("drop", onDrop);
});

onUnmounted(() => {
  document.removeEventListener("dragenter", onDragEnter);
  document.removeEventListener("dragover", onDragOver);
  document.removeEventListener("dragleave", onDragLeave);
  document.removeEventListener("drop", onDrop);
});

// ── Route leave guard ───────────────────────────────────

const isDirty = computed(
  () =>
    form.value.title.trim() ||
    form.value.description.trim() ||
    rawText.value.trim() ||
    scriptJson.value.trim(),
);

const skipGuard = ref(false);

onBeforeRouteLeave((_to, _from, next) => {
  if (skipGuard.value) return next();
  if (isDirty.value) {
    dialog.warning({
      title: "放弃编辑？",
      content: "当前填写的内容将被丢弃，确定离开此页面？",
      positiveText: "离开",
      negativeText: "继续编辑",
      onPositiveClick: () => next(),
      onNegativeClick: () => next(false),
      onClose: () => next(false),
    });
  } else {
    next();
  }
});

// ── Files ───────────────────────────────────────────────

function handleFileUpload(e: Event) {
  const file = (e.target as HTMLInputElement).files?.[0];
  if (!file) return;
  if (!form.value.title.trim()) {
    form.value.title = file.name.replace(/\.[^.]+$/, "");
  }
  const reader = new FileReader();
  reader.onload = () => {
    rawText.value = reader.result as string;
  };
  reader.readAsText(file, "UTF-8");
}

const scriptFileInput = ref<HTMLInputElement | null>(null);

function handleScriptFileUpload(e: Event) {
  const file = (e.target as HTMLInputElement).files?.[0];
  if (!file) return;
  if (!form.value.title.trim()) {
    form.value.title = file.name.replace(/\.[^.]+$/, "");
  }
  scriptFileName.value = file.name;
  const reader = new FileReader();
  reader.onload = () => {
    scriptJson.value = reader.result as string;
  };
  reader.readAsText(file, "UTF-8");
}

// ── Create ──────────────────────────────────────────────

async function handleCreate() {
  loading.value = true;
  try {
    const payload: any = {
      title: form.value.title,
      description: form.value.description || undefined,
      task_type: form.value.task_type,
      enable_proofreading: form.value.enable_proofreading,
      enable_consensus: form.value.enable_consensus,
      enable_timing: form.value.enable_timing,
      enable_timing_proofreading: form.value.enable_timing_proofreading,
      enable_publishing: form.value.enable_publishing,
      translator_id: form.value.translator_id || undefined,
      proofreader_id: form.value.proofreader_id || undefined,
      timeliner_id: form.value.timeliner_id || undefined,
      timeline_proofreader_id: form.value.timeline_proofreader_id || undefined,
    };
    if (form.value.task_type === "script") {
      payload.script_json = scriptJson.value;
    } else {
      payload.segments_text = rawText.value;
    }
    const task = await tasksApi.create(payload);
    skipGuard.value = true;
    router.push(`/tasks/${task.id}`);
  } catch (e: any) {
    message.error(e.response?.data?.detail || "创建失败");
  } finally {
    loading.value = false;
  }
}
</script>
