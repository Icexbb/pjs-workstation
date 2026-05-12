<template>
  <div class="max-w-[500px] mx-auto">
    <h1 class="text-[22px] font-bold mb-5">账户信息</h1>

    <NCard :bordered="false" class="mb-4">
      <NForm label-placement="left" label-width="80">
        <NFormItem label="用户名">
          <div class="text-sm">{{ auth.user?.username }}</div>
        </NFormItem>
        <NFormItem label="昵称">
          <div v-if="!editingNickname" class="flex items-center gap-3">
            <span class="text-sm">{{ auth.user?.nickname || "未设置" }}</span>
            <NButton size="tiny" @click="startEditNickname">
              <template #icon><NIcon size="14"><CreateOutline /></NIcon></template>修改
            </NButton>
          </div>
          <div v-else class="flex gap-2">
            <NInput v-model:value="newNickname" size="small" placeholder="输入新昵称" style="width:160px" />
            <NButton size="tiny" type="primary" :loading="saving" @click="saveNickname">
              <template #icon><NIcon size="14"><SaveOutline /></NIcon></template>保存
            </NButton>
            <NButton size="tiny" @click="editingNickname = false">取消</NButton>
          </div>
        </NFormItem>
        <NFormItem label="邮箱">
          <div class="text-sm">{{ auth.user?.email }}</div>
        </NFormItem>
      </NForm>
    </NCard>

    <NCard title="权限信息" :bordered="false" class="mb-4">
      <div class="flex flex-col gap-3">
        <div class="flex items-center justify-between py-2 border-b border-gray-100">
          <span class="text-sm">管理权限</span>
          <NTag :type="auth.user?.is_admin ? 'error' : 'default'" :bordered="false">
            {{ auth.user?.is_admin ? '管理员' : '普通用户' }}
          </NTag>
        </div>
        <div class="flex items-center justify-between py-2 border-b border-gray-100">
          <span class="text-sm">翻译权限</span>
          <NTag :type="auth.user?.is_translator ? 'success' : 'default'" :bordered="false">
            {{ auth.user?.is_translator ? '有权限' : '无权限' }}
          </NTag>
        </div>
        <div class="flex items-center justify-between py-2 border-b border-gray-100">
          <span class="text-sm">校对权限</span>
          <NTag :type="auth.user?.is_proofreader ? 'success' : 'default'" :bordered="false">
            {{ auth.user?.is_proofreader ? '有权限' : '无权限' }}
          </NTag>
        </div>
        <div class="flex items-center justify-between py-2">
          <span class="text-sm">注册时间</span>
          <span class="text-sm text-gray-500">{{ auth.user?.created_at ? new Date(auth.user.created_at).toLocaleString("zh-CN") : "-" }}</span>
        </div>
      </div>
    </NCard>

    <NButton v-if="auth.isAdmin" type="primary" block @click="router.push('/admin')">
      <template #icon><NIcon size="18"><SettingsOutline /></NIcon></template>进入管理后台
    </NButton>
  </div>
</template>

<script setup lang="ts">
import { ref } from "vue";
import { useRouter } from "vue-router";
import { useAuthStore } from "@/stores/auth";
import { usersApi } from "@/api/users";
import { CreateOutline, SaveOutline, SettingsOutline } from "@vicons/ionicons5";

const router = useRouter();
const auth = useAuthStore();
const message = useMessage();
const editingNickname = ref(false);
const newNickname = ref("");
const saving = ref(false);

function startEditNickname() {
  newNickname.value = auth.user?.nickname || "";
  editingNickname.value = true;
}

async function saveNickname() {
  saving.value = true;
  try {
    const u = await usersApi.updateProfile({ nickname: newNickname.value || "" });
    auth.user = u;
    editingNickname.value = false;
    message.success("昵称已更新");
  } catch (e: any) {
    message.error(e.response?.data?.detail || "更新失败");
  } finally {
    saving.value = false;
  }
}
</script>
